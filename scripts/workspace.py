#!/usr/bin/env python3
"""Manage scoped OpenCode V2 configuration and model routes without inference calls."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "opencode"
SCHEMA = "https://opencode.ai/config.json"
ROLES = ("supervisor", "architect", "developer", "debugger", "tester", "reviewer", "security", "documenter")
BUILTINS = ("build", "plan", "general", "explore", "title", "summary", "compaction")
ROUTING_ACTIONS = ("provider.use", "integration.use", "integration.connect")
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


def open_providers(config):
    """Replace only provider/account policy actions, retaining all other rule order."""
    rules = [r for r in config.get("policies", []) if r.get("action") not in ROUTING_ACTIONS]
    rules.extend(policy(action, "*", "allow") for action in ROUTING_ACTIONS)
    config["policies"] = rules
    return config


def routing_is_open(config):
    """True only when each action's final statement is an unconditional allow."""
    for action in ROUTING_ACTIONS:
        rules = [r for r in config.get("policies", []) if r.get("action") == action]
        if not rules or rules[-1] != policy(action, "*", "allow"):
            return False
    return True


def routing_notice(config):
    if routing_is_open(config):
        print("Global JSON routing: OPEN (all providers/accounts; model defaults are not spending limits).")
    else:
        print("Global JSON routing: custom/legacy policy; inspect it or run open-providers to enable every provider.")
    print("System/Console policy, auth, catalog and billing still require verification.")


def route(config, worker, supervisor=None, *, mode="free-opencode", cloud_provider=None, free_default=False):
    """Change managed model routes; keep every provider and integration open."""
    worker = checked_model(worker, variant=False)
    supervisor = checked_model(supervisor or worker, variant=False)
    if mode == "free-opencode":
        checked_model(worker, "opencode"); checked_model(supervisor, "opencode")
    elif mode == "local-ollama":
        checked_model(worker, "ollama"); checked_model(supervisor, "ollama")
        # Enforce the local endpoint for new requests. This does not prevent Ollama cloud tags.
        config.setdefault("providers", {}).setdefault("ollama", {}).setdefault("settings", {})["baseURL"] = "http://127.0.0.1:11434/v1"
    elif mode == "hybrid-plus":
        checked_model(worker, "opencode"); checked_model(supervisor, "opencode" if free_default else "openai")
    elif mode == "verified-cloud":
        cloud_provider = cloud_provider or worker.split("/", 1)[0]
        checked_model(worker, cloud_provider); checked_model(supervisor, cloud_provider)
    else:
        raise ValueError(f"Unknown profile: {mode}")
    config["model"] = supervisor
    config["default_agent"] = "supervisor"
    agents = config.setdefault("agents", {})
    # Explicit model assignments prevent a worker inheriting the supervisor's paid/session model.
    for role in (*ROLES, *BUILTINS):
        agents.setdefault(role, {})["model"] = supervisor if role == "supervisor" else worker
    return open_providers(config)


def profile_config(config, name, model=None, supervisor=None, acknowledge=False, free_default=False):
    p = read_json(ROOT / "profiles" / (name + ".json"))
    if p.get("requires_acknowledgement") and not acknowledge:
        raise ValueError("This profile can consume a subscription or incur charges. Verify account/billing and pass --acknowledge-billing.")
    worker = model or p.get("worker_model")
    if free_default and (name != "hybrid-plus" or supervisor is not None):
        raise ValueError("--free-default is for hybrid-plus only, without --supervisor-model; choose a project supervisor later.")
    boss = worker if free_default else supervisor or (None if p.get("requires_supervisor_model") else worker)
    if not worker or not boss:
        raise ValueError("Provide --model and/or --supervisor-model with IDs from /models as required by the profile.")
    return route(config, worker, boss, mode=name, cloud_provider=worker.split("/", 1)[0], free_default=free_default)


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


def install_files(source, dest, replace=False, dry_run=False, keep_config=False, keep_project_files=False, layout_only=False):
    """Copy only deployable templates; preflight all conflicts before modifying any file."""
    files = sorted(p for p in source.rglob("*") if p.is_file() and p.name not in {"README.md", ".workspace-projects.json"} and not {"examples", ".workspace-backups", "__pycache__"}.intersection(p.relative_to(source).parts))
    if layout_only:
        # Add inert scaffold markers/guides only; never refresh prompts or configs.
        files = [file for file in files if (file.name == "GUIDE.md" and file.relative_to(source).is_relative_to(Path(".opencode/workspace"))) or (file.name == ".gitkeep" and file.relative_to(source).parent in {Path(".opencode") / name for name in ("agents", "commands", "skills", "plugins", "themes")})]
        print("Adding missing layout files only; existing files are preserved.")
    if keep_config:
        if not any((dest / name).is_file() for name in ("opencode.json", "opencode.jsonc")):
            raise ValueError("--keep-config requires an existing installed config; install normally first.")
        files = [file for file in files if file.relative_to(source) != Path("opencode.json")]
        print("Keeping installed global configuration; opencode.json will not be installed or replaced.")
    if keep_project_files:
        files = [file for file in files if file.relative_to(source) not in {Path("opencode.json"), Path("AGENTS.md")}]
        print("Keeping project AGENTS.md and main config; only project extension templates are considered.")
    plan, conflicts = [], []
    for file in files:
        target = dest / file.relative_to(source)
        assert_safe_destination(dest, target)
        sibling_check(target)
        if layout_only and target.exists() and target.is_file():
            continue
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


def save_config(path, config, dry_run=False, backup_dir=None):
    assert_safe_destination(path.parent, path)
    sibling_check(path)
    if dry_run:
        print(f"Dry run: would update {path}; nothing written.")
        return
    if path.exists() and read_json(path) == config:
        print(f"Unchanged: {path}")
        return
    backup_dir = backup_dir or path.parent / ".workspace-backups"
    backup = backup_dir / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") / path.name
    if path.exists():
        assert_safe_destination(backup_dir, backup)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        print(f"Backup: {backup}")
    atomic_text(path, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    print(f"Updated {path}. Verify /models and start a fresh session; restart shared service if needed.")


def show_models(config):
    print("Default:", config.get("model"))
    for role in (*ROLES, *BUILTINS):
        print(f"{role:14} {config.get('agents', {}).get(role, {}).get('model', '(inherits)')}")
    routing_notice(config)
    print("Routing policies:")
    for rule in config.get("policies", []):
        if rule.get("action") in ROUTING_ACTIONS:
            print(" ", rule["action"], rule["effect"], rule["resource"])


def provider_decision(config, provider):
    """Last matching provider rule in a single JSON file (V2 whole-value wildcards)."""
    decision = None
    for rule in config.get("policies", []):
        if rule.get("action") != "provider.use":
            continue
        pattern = re.escape(rule["resource"]).replace(r"\*", ".*").replace(r"\?", ".")
        if re.fullmatch(pattern, provider):
            decision = rule["effect"]
    return decision


def change_model(config, role, model, acknowledge=False, provider_config=None):
    # Model helper is intentionally not an automatic provider allow-list editor.
    model = checked_model(model, variant=role not in {"all", "supervisor", "default"})
    provider = model.split("/", 1)[0]
    policy_config = provider_config if provider_config is not None else config
    if provider_decision(policy_config, provider) == "deny":
        raise ValueError(f"Provider {provider} is denied by JSON policy. Inspect policy or deliberately run open-providers.")
    if provider not in {"opencode", "ollama"} and not acknowledge:
        raise ValueError("Verify pricing/entitlement, then pass --acknowledge-billing.")
    print("Verify the actual account and model price before running; selecting a model does not cap billing.")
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


def validate_role(role, *configs):
    if role in ("all", "default", *ROLES, *BUILTINS):
        return
    if not any(role in config.get("agents", {}) for config in configs):
        raise ValueError(f"Unknown role {role!r}; use a managed role or declare the custom agent in JSON first.")


def project_root(directory):
    root = directory.expanduser().absolute()
    assert_safe_destination(root, root)
    if not root.is_dir():
        raise ValueError(f"Project directory does not exist: {root}")
    root = root.resolve()
    if root == Path(root.anchor) or root == Path.home().resolve():
        raise ValueError("Refusing filesystem root or Home as a project; choose the specific repository.")
    return root


def json_at(directory):
    """Only strict JSON is edited/read. Refuse mixed JSON/JSONC instead of guessing."""
    path = directory / "opencode.json"
    sibling_check(path)
    if path.exists() or path.is_symlink():
        assert_safe_destination(directory, path)
        return path
    return None


def project_layers(root, global_path):
    """JSON-only discovery in documented V2 ordinary configuration order."""
    assert_safe_destination(global_path.parent, global_path)
    sibling_check(global_path)
    global_config = read_json(global_path)
    locations = [*reversed(root.parents), root]
    paths = [p for d in locations if (p := json_at(d))]
    paths += [p for d in locations if (p := json_at(d / ".opencode"))]
    if global_path in paths:
        raise ValueError("Project paths include the selected global file; choose a different project.")
    return [(global_path, global_config), *((p, read_json(p)) for p in paths)]


def project_target(root, layers):
    direct = root / "opencode.json"
    nested = root / ".opencode/opencode.json"
    paths = {path for path, _ in layers[1:]}
    if direct in paths and nested in paths:
        raise ValueError("Both project config locations exist; merge manually before editing.")
    if nested in paths:
        return nested
    if direct in paths:
        if any(path.parent.name == ".opencode" for path in paths):
            raise ValueError("An ancestor .opencode config may override this direct config; merge manually.")
        return direct
    # Prefer a direct file unless an ancestor .opencode file has higher precedence.
    return nested if any(path.parent.name == ".opencode" for path in paths) else direct


def model_label(value):
    if isinstance(value, dict):
        provider = value.get("providerID")
        model = value.get("model")
        variant = value.get("variant")
        return f"{provider}/{model}" + (f"#{variant}" if variant else "")
    return value


def project_policy_preview(layers):
    # Broader scopes win. Within each scope the final matching rule wins.
    return {"policies": [r for _, config in reversed(layers) for r in config.get("policies", [])]}


def print_project_routes(layers):
    print("JSON route preview (not effective runtime/session metadata).")
    global_path = layers[0][0]
    routing_notice(layers[0][1])
    policy_preview = project_policy_preview(layers)
    routes = {}
    agents = dict.fromkeys((*ROLES, *BUILTINS))
    for path, config in layers:
        if "model" in config:
            routes["default"] = (config["model"], path)
        for role, definition in config.get("agents", {}).items():
            agents[role] = None
            if "model" in definition:
                routes[role] = (definition["model"], path)
    for role in ("default", *agents):
        if role not in routes:
            print(f"{role:20} (not explicit in JSON; inspect inheritance/Markdown)")
            continue
        model, path = routes[role]
        source = "Global" if path == global_path else "Project"
        label = model_label(model)
        provider = label.split("/", 1)[0] if isinstance(label, str) else ""
        decision = provider_decision(policy_preview, provider)
        warning = " [DENIED by JSON provider policy]" if decision == "deny" else ""
        print(f"{role:20} {label}  [{source}: {path}]{warning}")
    print("Not inspected: Markdown agent models, system/Console settings, auth, live catalog, provider fallback or existing sessions.")
    print("Verify /models and actual child session metadata before sending work.")


def project_routes(args):
    root = project_root(args.project)
    global_path = (args.config_dir or GLOBAL).expanduser().absolute() / "opencode.json"
    layers = project_layers(root, global_path)
    if args.command == "models":
        print_project_routes(layers)
        return 0
    target = project_target(root, layers)
    assert_safe_destination(root, target)
    config = dict(layers).get(target, {"$schema": SCHEMA})
    validate_role(args.role, *(c for _, c in layers))
    if args.command == "set-model":
        change_model(config, args.role, args.model, args.acknowledge_billing, provider_config=project_policy_preview(layers))
        print(f"Project override: {args.role} -> {args.model}")
    else:
        if args.role == "all":
            raise ValueError("Unset one override at a time; all is not supported.")
        if target not in dict(layers):
            print("No project config exists; nothing to unset.")
            return 0
        if args.role in {"default", "supervisor"}:
            config.pop("model", None)
        if args.role != "default":
            agents = config.get("agents", {})
            if args.role in agents:
                agents[args.role].pop("model", None)
                if not agents[args.role]:
                    del agents[args.role]
        print(f"Removed local {args.role} model override if present; verify the inherited route.")
    # Keep potentially sensitive config backups outside the project working tree.
    backup_dir = global_path.parent / ".workspace-backups/project-routes"
    if backup_dir.is_relative_to(root):
        raise ValueError("Selected global config is inside the project; choose an external --config-dir for safe backups.")
    save_config(target, config, args.dry_run, backup_dir=backup_dir)
    return 0


def git_read(root, *argv):
    return subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root), *argv],
        capture_output=True, text=True, timeout=15, check=False,
        env={**os.environ, "LC_ALL": "C"},
    )


def project_preflight(directory, allow_no_git=False, config_dir=None):
    """A read-only owner-side scope/baseline check, not an OpenCode sandbox."""
    root = project_root(directory)
    print(f"Project: {root}")
    try:
        result = git_read(root, "rev-parse", "--show-toplevel")
        if result.returncode:
            if "not a git repository" not in result.stderr or not allow_no_git:
                print("BLOCKED: No verified Git worktree. Initialize/clone Git or explicitly use --allow-no-git for a disposable project.")
                return 1
            print("WARNING: Non-Git project explicitly accepted; no commit/diff baseline.")
        else:
            git_root = Path(result.stdout.strip()).resolve()
            if git_root != root:
                print(f"BLOCKED: Git root is {git_root}; run preflight at the repository root.")
                return 1
            head = git_read(root, "rev-parse", "--verify", "HEAD")
            status = git_read(root, "status", "--porcelain", "--untracked-files=normal")
            if status.returncode:
                print("BLOCKED: Could not establish Git working tree status.")
                return 1
            print("Git HEAD:", head.stdout.strip() if head.returncode == 0 else "(no commit yet; establish a baseline before implementation)")
            print("Working tree:", "DIRTY — preserve existing changes; confirm task boundary" if status.stdout else "clean")
    except (OSError, subprocess.TimeoutExpired):
        print("BLOCKED: Git inspection unavailable or timed out.")
        return 1
    instructions = root / "AGENTS.md"
    if not instructions.is_file():
        print("WARNING: No project AGENTS.md; document project rules and approved checks before substantive work.")
    else:
        assert_safe_destination(root, instructions)
        todo = len(re.findall(r":\s*TODO\b", instructions.read_text(encoding="utf-8")))
        print(f"AGENTS.md: present; {todo} TODO field(s) detected. Confirm actual commands and acceptance criteria.")
    for scope in (root, root / ".opencode"):
        found = [name for name in ("opencode.json", "opencode.jsonc") if (scope / name).exists()]
        if found:
            print(f"Config at {scope}: {', '.join(found)}")
    global_path = (config_dir or GLOBAL).expanduser().absolute() / "opencode.json"
    try:
        assert_safe_destination(global_path.parent, global_path)
        sibling_check(global_path)
        routing_notice(read_json(global_path))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        print("WARNING: Global JSON routing not inspected; verify the installed config and actual session.")
    print("READY FOR PLANNING: scope checked. Review local changes, project instructions, model routes and actual verification commands before implementation.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, help="Override installed global directory (normally ~/.config/opencode)")
    parser.add_argument("--schema-file", type=Path, help="Local official V2 schema for manager validation")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--global", dest="global_scope", action="store_true", help="Explicitly select installed global scope (default)")
    scope.add_argument("--source", action="store_true", help="Edit the checked-out global/opencode.json instead of installed config")
    scope.add_argument("--project", type=Path, help="Use an explicit project directory for routes or preflight")
    scope.add_argument("--project-id", help="Select a path registered by project add")
    commands = parser.add_subparsers(dest="command", required=True)
    g = commands.add_parser("install-global", help="Copy safe global templates")
    g.add_argument("--keep-config", action="store_true", help="Upgrade prompts/skills/commands without touching the installed main config")
    p = commands.add_parser("init-project", help="Copy the technology-neutral project scaffold")
    p.add_argument("directory", type=Path)
    p.add_argument("--keep-project-files", action="store_true", help="Refresh project extensions only; preserve AGENTS.md and main config")
    p.add_argument("--layout-only", action="store_true", help="Add missing section directories/guides only; never replace any existing file")
    for sub in (g, p):
        sub.add_argument("--replace", action="store_true", help="Back up and replace differing files")
        sub.add_argument("--dry-run", action="store_true")
    commands.add_parser("models", help="Display configured routes (not live provider catalog)")
    opening = commands.add_parser("open-providers", help="Open all global provider/account policies without changing any models or other settings")
    opening.add_argument("--acknowledge-billing", action="store_true", help="Confirm paid accounts/models may be selectable")
    opening.add_argument("--dry-run", action="store_true")
    model = commands.add_parser("set-model", help="Change one role or all routes in strict JSON")
    model.add_argument("role", help="all, default, managed role, or explicitly configured custom JSON agent ID")
    model.add_argument("model")
    model.add_argument("--acknowledge-billing", action="store_true")
    model.add_argument("--dry-run", action="store_true")
    unset = commands.add_parser("unset-model", help="Remove an explicit project model override (inherit; project only)")
    unset.add_argument("role", help="default or explicit JSON agent ID; supervisor also removes root default")
    unset.add_argument("--dry-run", action="store_true")
    pre = commands.add_parser("preflight", help="Read-only project boundary and Git baseline check (project only)")
    pre.add_argument("--allow-no-git", action="store_true", help="Explicitly accept a non-Git project; no automatic git init")
    prof = commands.add_parser("profile", help="Apply a documented routing profile")
    prof.add_argument("name", choices=("list", "free-opencode", "local-ollama", "hybrid-plus", "verified-cloud"))
    prof.add_argument("--model", help="Worker model ID; mandatory for verified-cloud")
    prof.add_argument("--supervisor-model", help="Required for hybrid-plus unless --free-default is used")
    prof.add_argument("--free-default", action="store_true", help="Hybrid only: keep all managed global agents free; all providers remain open")
    prof.add_argument("--acknowledge-billing", action="store_true")
    prof.add_argument("--dry-run", action="store_true")
    import manager
    manager.register(commands)
    args = parser.parse_args(argv)
    try:
        if args.project_id:
            registry = (args.config_dir or GLOBAL).expanduser().absolute() / ".workspace-projects.json"
            assert_safe_destination(registry.parent, registry)
            entries = read_json(registry)
            if args.project_id not in entries:
                raise ValueError("Unknown project ID; see project list.")
            args.project = Path(entries[args.project_id])
        if args.command in manager.GROUPS and args.command != "profile":
            return manager.run(args)
        if args.command == "profile" and args.name == "list":
            for profile in sorted((ROOT / "profiles").glob("*.json")):
                print(profile.stem, read_json(profile).get("description", ""))
            return 0
        if args.project and args.command == "profile":
            # Project profile changes managed routes only, never provider policies in either scope.
            selected = manager.Scope(args)
            previous = selected.config.get("policies")
            profile_config(selected.config, args.name, args.model, args.supervisor_model, args.acknowledge_billing, args.free_default)
            if previous is None:
                selected.config.pop("policies", None)
            else:
                selected.config["policies"] = previous
            for model in {selected.config["model"], *(entry["model"] for name, entry in selected.config["agents"].items() if name in (*ROLES, *BUILTINS))}:
                if provider_decision(project_policy_preview(selected.layers), model.split("/", 1)[0]) == "deny":
                    raise ValueError("Project profile model is denied by JSON policy; inspect before proceeding.")
            selected.save()
            print("Project profile changed only local model assignments and applicable profile endpoint; global settings unchanged.")
            return 0
        if args.project and args.command not in {"models", "set-model", "unset-model", "preflight"}:
            raise ValueError("--project supports models, set-model, unset-model and preflight; open-providers is global only.")
        if args.command in {"unset-model", "preflight"} and not args.project:
            raise ValueError(f"{args.command} requires --project /path/to/project before the subcommand.")
        if args.command == "preflight":
            return project_preflight(args.project, args.allow_no_git, args.config_dir)
        if args.project:
            return project_routes(args)
        if args.command == "install-global":
            install_files(ROOT / "global", (args.config_dir or GLOBAL).expanduser().absolute(), args.replace, args.dry_run, args.keep_config)
        elif args.command == "init-project":
            dest = project_root(args.directory)
            # Never silently introduce a root config that competes with an existing .opencode config.
            if args.layout_only and (args.replace or args.keep_project_files):
                raise ValueError("--layout-only already preserves every existing file; do not combine with --replace or --keep-project-files.")
            if not args.keep_project_files and not args.layout_only and any((dest / ".opencode" / f).exists() for f in ("opencode.json", "opencode.jsonc")):
                raise ValueError("Existing .opencode config; merge the template manually.")
            install_files(ROOT / "project", dest, args.replace, args.dry_run, keep_project_files=args.keep_project_files, layout_only=args.layout_only)
        else:
            path = active_file(args).expanduser().absolute()
            assert_safe_destination(path.parent, path)
            sibling_check(path)
            config = read_json(path)
            if args.command == "models":
                show_models(config)
            elif args.command == "open-providers":
                if not args.acknowledge_billing:
                    raise ValueError("Opening all accounts may permit paid usage. Pass --acknowledge-billing after verifying billing.")
                print("Replace only provider.use, integration.use and integration.connect with wildcard allow rules.")
                open_providers(config)
                routing_notice(config)
                save_config(path, config, args.dry_run)
            elif args.command == "set-model":
                validate_role(args.role, config)
                change_model(config, args.role, args.model, args.acknowledge_billing)
                if args.dry_run:
                    print(f"Global model change: {args.role} -> {args.model}")
                save_config(path, config, args.dry_run)
            elif args.command == "profile":
                profile_config(config, args.name, args.model, args.supervisor_model, args.acknowledge_billing, args.free_default)
                routing_notice(config)
                if args.dry_run:
                    print(f"Proposed profile: {args.name}")
                    show_models(config)
                save_config(path, config, args.dry_run)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
