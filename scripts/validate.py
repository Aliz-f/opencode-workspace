#!/usr/bin/env python3
"""Validate tracked V2 configuration, Markdown definitions, profiles and file links."""
import argparse
import copy
import json
from pathlib import Path
import re
import sys
import urllib.request

import jsonschema
import yaml
import workspace

ROOT = workspace.ROOT


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    chunks = text.split("---\n", 2)
    if len(chunks) != 3 or chunks[0] != "":
        raise ValueError(f"Missing frontmatter: {path}")
    data = yaml.safe_load(chunks[1])
    if not isinstance(data, dict):
        raise ValueError(f"Invalid frontmatter: {path}")
    return data, chunks[2].strip()


def validate(schema):
    validator = jsonschema.Draft202012Validator(schema)
    errors = []
    count = 0

    def check(label, instance):
        nonlocal count
        count += 1
        for err in validator.iter_errors(instance):
            at = "/".join(map(str, err.absolute_path)) or "root"
            errors.append(f"{label}: {at}: {err.message}")

    global_config = workspace.read_json(ROOT / "global/opencode.json")
    if not workspace.routing_is_open(global_config):
        errors.append("Global template must allow all three provider/account policy actions")
    for path in [ROOT / "global/opencode.json", ROOT / "project/opencode.json", *sorted((ROOT / "examples/mcp").glob("*.json"))]:
        check(str(path.relative_to(ROOT)), workspace.read_json(path))
    for demo in (ROOT / "examples/mcp").glob("*.json"):
        if any(s.get("disabled") is not True for s in workspace.read_json(demo)["mcp"]["servers"].values()):
            errors.append(f"Demo MCP must be disabled: {demo}")

    # Markdown body supplies system/template; IDs derive from paths.
    agents = {}
    for path in sorted((ROOT / "global/agents").glob("*.md")):
        if path.name == "README.md":
            continue
        meta, body = frontmatter(path)
        id_ = meta.pop("name", path.stem)
        if id_ in agents or not meta.get("description") or not body:
            errors.append(f"Missing/duplicate agent ID, description or body: {path}")
        agents[id_] = dict(meta, system=body)
        check(str(path.relative_to(ROOT)), {"agents": {id_: agents[id_]}})
    if set(agents) != set(workspace.ROLES):
        errors.append("Global Markdown agent IDs must equal helper's managed ROLES")
    if agents.get("supervisor", {}).get("mode") != "primary" or any(agents[r].get("mode") != "subagent" for r in workspace.ROLES if r != "supervisor"):
        errors.append("Supervisor must be primary; all other roles subagents")
    for role in (*workspace.ROLES, *workspace.BUILTINS):
        model = global_config.get("agents", {}).get(role, {}).get("model")
        if not isinstance(model, str) or not model.startswith("opencode/"):
            errors.append(f"Default source role {role} must have an explicit OpenCode free-default model; restore free defaults before committing")
    for p in (ROOT / "global/commands", ROOT / "project/.opencode/commands"):
        for path in sorted(p.glob("*.md")):
            if path.name == "README.md":
                continue
            meta, body = frontmatter(path)
            if meta.get("agent") not in agents or not body or not meta.get("description"):
                errors.append(f"Unknown command agent or missing prompt: {path}")
            check(str(path.relative_to(ROOT)), {"commands": {path.stem: dict(meta, template=body)}})
    for base in (ROOT / "global/skills", ROOT / "project/.opencode/skills"):
        for path in base.rglob("SKILL.md"):
            meta, body = frontmatter(path)
            if meta.get("name") != path.parent.name or not meta.get("description") or not body:
                errors.append(f"Invalid skill metadata: {path}")
    for name, kwargs in {
        "free-opencode": {}, "local-ollama": {},
        "hybrid-plus": {"supervisor": "openai/gpt-6.1-sol", "acknowledge": True},
        "verified-cloud": {"model": "openrouter/openrouter/free", "acknowledge": True},
    }.items():
        result = workspace.profile_config(copy.deepcopy(global_config), name, **kwargs)
        check(f"generated profile {name}", result)
        if not workspace.routing_is_open(result):
            errors.append(f"Profile {name} must preserve open provider/account routing")
    check("generated hybrid-plus free-default profile", workspace.profile_config(copy.deepcopy(global_config), "hybrid-plus", acknowledge=True, free_default=True))
    # Audit repo-local markdown links, ignoring code examples, HTTP, anchor-only targets.
    for path in ROOT.rglob("*.md"):
        if ".workspace-backups" in path.parts or ".git" in path.parts or ".venv" in path.parts:
            continue
        body = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        for link in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)", body):
            if "://" in link or link.startswith("#") or link.startswith("mailto:"):
                continue
            target = link.split("#", 1)[0]
            if target and not (path.parent / target).exists():
                errors.append(f"Broken relative link in {path.relative_to(ROOT)}: {link}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Validated {count} V2 config/agent/command/profile instances, skill metadata, route contracts and relative Markdown links.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--schema", type=Path, help="Use a local official V2 schema")
    source.add_argument("--fetch-schema", action="store_true", help="Download the current public schema (no inference)")
    args = parser.parse_args(argv)
    try:
        if args.fetch_schema:
            with urllib.request.urlopen(workspace.SCHEMA, timeout=30) as response:
                schema = json.load(response)
        else:
            schema = workspace.read_json(args.schema)
        jsonschema.Draft202012Validator.check_schema(schema)
        return validate(schema)
    except (OSError, ValueError, KeyError, yaml.YAMLError, jsonschema.SchemaError) as error:
        print(f"Validation blocked: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
