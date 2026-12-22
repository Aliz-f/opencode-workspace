#!/usr/bin/env python3
"""Install the templates and change OpenCode V2 model routes without inference calls."""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "opencode"
SCHEMA = "https://opencode.ai/config.json"
ROLES = ("supervisor", "architect", "developer", "debugger", "tester", "reviewer", "security", "documenter")
BUILTINS = ("build", "plan", "general", "explore", "title", "summary", "compaction")
ROUTING_ACTIONS = {"provider.use", "integration.use", "integration.connect"}
MODEL = re.compile(r"^[^/#\s]+/[^#\s]+(?:#[^#\s]+)?$")


def read_json(path):
    with Path(path).open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return data


def checked_model(value, provider=None, variant=True):
    if not isinstance(value, str) or not MODEL.fullmatch(value) or (not variant and "#" in value):
        raise ValueError("Use a catalog ID in provider/model form (no #variant for the default).")
    if provider is not None and value.split("/", 1)[0] != provider:
        raise ValueError(f"Expected a model from {provider}, got {value}")
    return value


def policy(action, resource, effect):
    return {"action": action, "resource": resource, "effect": effect}


def route(config, worker, supervisor=None, *, mode="free-opencode", cloud_provider=None):
    """Change model routes and the three routing policy actions; preserve unrelated settings."""
    worker = checked_model(worker, variant=False)
    supervisor = checked_model(supervisor or worker, variant=False)
    if mode == "free-opencode":
        checked_model(worker, "opencode"); checked_model(supervisor, "opencode")
        providers, integrations, connect = ["opencode"], ["opencode"], []
    elif mode == "local-ollama":
        checked_model(worker, "ollama"); checked_model(supervisor, "ollama")
        providers, integrations, connect = ["ollama"], ["ollama"], []
        # Enforce the local endpoint for new requests. This does not prevent Ollama cloud tags.
        config.setdefault("providers", {}).setdefault("ollama", {}).setdefault("settings", {})["baseURL"] = "http://127.0.0.1:11434/v1"
    elif mode == "hybrid-plus":
        checked_model(worker, "opencode"); checked_model(supervisor, "openai")
        providers, integrations, connect = ["opencode", "openai"], ["opencode", "openai#*"], ["openai"]
    elif mode == "verified-cloud":
        if cloud_provider not in {"google", "groq", "openrouter"}:
            raise ValueError("verified-cloud accepts google, groq or openrouter only")
        checked_model(worker, cloud_provider); checked_model(supervisor, cloud_provider)
        providers, integrations, connect = [cloud_provider], [cloud_provider, cloud_provider + "#*"], [cloud_provider]
    else:
        raise ValueError(f"Unknown profile: {mode}")
    config["model"] = supervisor
    config["default_agent"] = "supervisor"
    agents = config.setdefault("agents", {})
    # Explicit model assignments prevent a worker inheriting the supervisor's paid/session model.
    for role in (*ROLES, *BUILTINS):
        agents.setdefault(role, {})["model"] = supervisor if role == "supervisor" else worker
    # Preserve non-routing rules, including all tool safety rules.
    rules = [r for r in config.get("policies", []) if r.get("action") not in ROUTING_ACTIONS]
    for action, allowed in (("provider.use", providers), ("integration.use", integrations), ("integration.connect", connect)):
        rules.append(policy(action, "*", "deny"))
        rules.extend(policy(action, identifier, "allow") for identifier in allowed)
    config["policies"] = rules
    return config


def profile_config(config, name, model=None, supervisor=None, acknowledge=False):
    p = read_json(ROOT / "profiles" / (name + ".json"))
    if p.get("requires_acknowledgement") and not acknowledge:
        raise ValueError("This profile can consume a subscription or incur charges. Verify account/billing and pass --acknowledge-billing.")
    worker = model or p.get("worker_model")
    boss = supervisor or (None if p.get("requires_supervisor_model") else worker)
    if not worker or not boss:
        raise ValueError("Provide --model and/or --supervisor-model with IDs from /models as required by the profile.")
    return route(config, worker, boss, mode=name, cloud_provider=worker.split("/", 1)[0])


def atomic_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    fd, temp = tempfile.mkstemp(prefix=".workspace-", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def assert_safe_destination(root, dest):
    # Do not silently overwrite symlinked dotfiles or a symlinked destination directory.
    if dest != root and root not in dest.parents:
        raise ValueError(f"Destination escapes target: {dest}")
    for part in (dest, *dest.parents):
        if part.is_symlink():
            raise ValueError(f"Refusing symbolic-link destination {part}; merge manually.")


def sibling_check(path):
    if path.name in {"opencode.json", "opencode.jsonc"}:
        other = path.with_suffix(".jsonc" if path.suffix == ".json" else ".json")
        if other.exists() or other.is_symlink():
            raise ValueError(f"Conflicting config {other}; merge manually rather than loading two configs.")


def install_files(source, dest, replace=False, dry_run=False):
    """Copy only deployable templates; preflight all conflicts before modifying any file."""
    files = sorted(p for p in source.rglob("*") if p.is_file() and p.name != "README.md" and not {"examples", ".workspace-backups", "__pycache__"}.intersection(p.relative_to(source).parts))
    plan, conflicts = [], []
    for file in files:
        target = dest / file.relative_to(source)
        assert_safe_destination(dest, target)
        sibling_check(target)
        if target.exists() and (not target.is_file() or target.read_bytes() != file.read_bytes()):
            if not replace or not target.is_file():
                conflicts.append(str(target))
            else:
                plan.append((file, target, "replace"))
        elif not target.exists():
            plan.append((file, target, "create"))
    if conflicts:
        raise ValueError("Existing files differ; no files changed:\n  " + "\n  ".join(conflicts) + "\nMerge manually or use --replace (backs up changed files).")
    for _, target, action in plan:
        print(f"{action}: {target}")
    if dry_run:
        print("Dry run; nothing changed.")
        return
    backup_root = dest / ".workspace-backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    # Copy backups before writes; backup paths are outside OpenCode's discovery folders.
    for _, target, action in plan:
        if action == "replace":
            backup = backup_root / target.relative_to(dest)
            assert_safe_destination(dest, backup)
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup)
    for file, target, _ in plan:
        atomic_text(target, file.read_text(encoding="utf-8"))
    print(f"Installed {len(plan)} changed files; identical files untouched.")
    if any(a == "replace" for _, _, a in plan):
        print(f"Backups: {backup_root}")


def active_file(args):
    if args.source:
        return ROOT / "global" / "opencode.json"
    return (args.config_dir or GLOBAL) / "opencode.json"


def save_config(path, config):
    assert_safe_destination(path.parent, path)
    sibling_check(path)
    backup = path.parent / ".workspace-backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") / path.name
    if path.exists():
        assert_safe_destination(path.parent, backup)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        print(f"Backup: {backup}")
    atomic_text(path, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    print(f"Updated {path}. Verify /models and start a fresh session; restart shared service if needed.")


def show_models(config):
    print("Default:", config.get("model"))
    for role in (*ROLES, *BUILTINS):
        print(f"{role:14} {config.get('agents', {}).get(role, {}).get('model', '(inherits)')}")
    print("Routing policies:")
    for rule in config.get("policies", []):
        if rule.get("action") in ROUTING_ACTIONS:
            print(" ", rule["action"], rule["effect"], rule["resource"])


def change_model(config, role, model, acknowledge=False):
    # Model helper is intentionally not an automatic provider allow-list editor.
    model = checked_model(model, variant=role not in {"all", "supervisor", "default"})
    provider = model.split("/", 1)[0]
    explicit_allow = any(r.get("action") == "provider.use" and r.get("resource") == provider and r.get("effect") == "allow" for r in config.get("policies", []))
    if not explicit_allow:
        raise ValueError(f"Provider {provider} is not explicitly enabled by this workspace. Apply the right profile first.")
    if provider not in {"opencode", "ollama"} and not acknowledge:
        raise ValueError("Verify pricing/entitlement, then pass --acknowledge-billing.")
    if role == "all":
        config["model"] = model
        for name in (*ROLES, *BUILTINS):
            config.setdefault("agents", {}).setdefault(name, {})["model"] = model
    elif role == "default":
        config["model"] = model
    else:
        config.setdefault("agents", {}).setdefault(role, {})["model"] = model
        if role == "supervisor":
            config["model"] = model
    return config


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, help="Override installed global directory (normally ~/.config/opencode)")
    parser.add_argument("--source", action="store_true", help="Edit the checked-out global/opencode.json instead of installed config")
    commands = parser.add_subparsers(dest="command", required=True)
    g = commands.add_parser("install-global", help="Copy safe global templates")
    p = commands.add_parser("init-project", help="Copy the technology-neutral project scaffold")
    p.add_argument("directory", type=Path)
    for sub in (g, p):
        sub.add_argument("--replace", action="store_true", help="Back up and replace differing files")
        sub.add_argument("--dry-run", action="store_true")
    commands.add_parser("models", help="Display configured routes (not live provider catalog)")
    model = commands.add_parser("set-model", help="Change one role or all routes in strict JSON")
    model.add_argument("role", choices=("all", "default", *ROLES, *BUILTINS))
    model.add_argument("model")
    model.add_argument("--acknowledge-billing", action="store_true")
    prof = commands.add_parser("profile", help="Apply a documented routing profile")
    prof.add_argument("name", choices=("free-opencode", "local-ollama", "hybrid-plus", "verified-cloud"))
    prof.add_argument("--model", help="Worker model ID; mandatory for verified-cloud")
    prof.add_argument("--supervisor-model", help="Required for hybrid-plus")
    prof.add_argument("--acknowledge-billing", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "install-global":
            install_files(ROOT / "global", (args.config_dir or GLOBAL).expanduser().absolute(), args.replace, args.dry_run)
        elif args.command == "init-project":
            dest = args.directory.expanduser().absolute()
            if not dest.is_dir():
                raise ValueError("Create or clone the target project directory first.")
            # Never silently introduce a root config that competes with an existing .opencode config.
            if any((dest / ".opencode" / f).exists() for f in ("opencode.json", "opencode.jsonc")):
                raise ValueError("Existing .opencode config; merge the template manually.")
            install_files(ROOT / "project", dest, args.replace, args.dry_run)
        else:
            path = active_file(args).expanduser().absolute()
            assert_safe_destination(path.parent, path)
            sibling_check(path)
            config = read_json(path)
            if args.command == "models":
                show_models(config)
            elif args.command == "set-model":
                save_config(path, change_model(config, args.role, args.model, args.acknowledge_billing))
            elif args.command == "profile":
                save_config(path, profile_config(config, args.name, args.model, args.supervisor_model, args.acknowledge_billing))
    except (OSError, ValueError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
