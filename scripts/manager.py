"""Owner-side scoped OpenCode V2 management. No model calls, shell or plugin execution."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import tempfile
from datetime import datetime, timezone

# Imported lazily by workspace.main; also works when workspace.py runs as __main__.
import workspace as ws

GROUPS = ("config", "agent", "skill", "mcp", "provider", "plugin", "command",
          "workflow", "permission", "policy", "model", "profile", "project",
          "backup", "doctor", "interactive")
MAPS = {"agent": ("agents",), "command": ("commands",), "mcp": ("mcp", "servers"),
        "provider": ("providers",)}
LISTS = {"plugin": "plugins", "permission": "permissions", "policy": "policies"}
POLICY_ACTIONS = {*ws.ROUTING_ACTIONS, "tool.use", "experimental.tool.auto",
                  "experimental.permission.save", "experimental.server.pair",
                  "mcp.use", "skill.use", "plugin.use", "websearch.use"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")


def identifier(value):
    if not ID.fullmatch(value) or value.lower() == "readme":
        raise ValueError("Use a non-reserved ID composed of letters, digits, hyphens or underscores.")
    return value


def options(p, *, risk=True):
    p.add_argument("--dry-run", action="store_true")
    if risk:
        p.add_argument("--acknowledge-risk", action="store_true",
                       help="Explicitly accept security, execution, data and billing implications")


def register(commands):
    def group(name, help):
        return commands.add_parser(name, help=help).add_subparsers(dest="operation", required=True)

    def action(sub, name, *, name_arg=False, file=False, write=False, markdown=False, risk=True):
        p = sub.add_parser(name)
        if name_arg:
            p.add_argument("name")
        if file:
            p.add_argument("--file", type=Path, required=True, help="Local reviewed input file")
        if markdown:
            p.add_argument("--markdown", action="store_true", help="Operate on Markdown definition instead of JSON")
        if write:
            options(p, risk=risk)
        return p

    for name in (*MAPS, "skill", "workflow"):
        sub = group(name, "Manage scoped " + name + " definitions")
        action(sub, "list")
        for op in ("add", "edit", "remove"):
            p = action(sub, op, name_arg=True, file=op != "remove", write=True,
                       markdown=name in ("agent", "command", "workflow"))
        if name == "mcp":
            for op in ("enable", "disable"):
                action(sub, op, name_arg=True, write=True)
        if name == "agent":
            p = action(sub, "set-model", name_arg=True, write=True, risk=False)
            p.add_argument("model")
            p.add_argument("--acknowledge-billing", action="store_true")
    for name in LISTS:
        sub = group(name, "Manage ordered scoped " + name + " entries")
        action(sub, "list")
        for op in ("add", "edit", "remove"):
            action(sub, op, name_arg=op != "add", file=op != "remove", write=True)
    sub = group("config", "Inspect and manage selected JSON config")
    p = action(sub, "show")
    p.add_argument("--reveal", action="store_true", help="Print raw config (may expose secrets); default shows keys only")
    p.add_argument("--merged", action="store_true", help="Approximate merged ordinary JSON plus ordered policies/permissions, not runtime")
    action(sub, "validate")
    for op in ("set", "unset"):
        p = action(sub, op, name_arg=True, file=op == "set", write=True)
        p.description = "Use an RFC 6901 JSON pointer; only object keys, no array indexing."
    p = action(sub, "import", file=True, write=True)
    p.add_argument("--replace", action="store_true", help="Replace entire selected config; default merges object keys")
    p = action(sub, "export")
    p.add_argument("--output", type=Path, required=True)
    sub = group("model", "Show, set or unset scoped model routes")
    action(sub, "list")
    p = action(sub, "set", name_arg=True, write=True, risk=False)
    p.add_argument("model")
    p.add_argument("--acknowledge-billing", action="store_true")
    action(sub, "unset", name_arg=True, write=True)
    sub = group("project", "Manage an explicit local project registry")
    action(sub, "list")
    p = action(sub, "add", name_arg=True, write=True, risk=False)
    p.add_argument("directory", type=Path)
    action(sub, "remove", name_arg=True, write=True, risk=False)
    sub = group("backup", "List and restore manager-created scoped backups")
    action(sub, "list")
    p = action(sub, "restore", name_arg=True, write=True)
    p.add_argument("--replace", action="store_true", help="Restore even if the target has changed since backup")
    p = commands.add_parser("doctor", help="Read-only scope/config checks; no runtime connection")
    commands.add_parser("interactive", help="Interactive scoped command menu (no shell evaluation)")


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def read_bytes(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"Expected regular file: {path}")
    return path.read_bytes()


def safe_id_index(name, entries):
    if not name.isascii() or not name.isdecimal() or int(name) >= len(entries):
        raise ValueError("Use an existing zero-based index from list.")
    return int(name)


def read_value(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def merge(old, new):
    """Recursive object merge; arrays/scalars are replaced intentionally, never silently concatenated."""
    if isinstance(old, dict) and isinstance(new, dict):
        result = copy.deepcopy(old)
        for key, value in new.items():
            result[key] = merge(result[key], value) if key in result else copy.deepcopy(value)
        return result
    return copy.deepcopy(new)


def config_map(config, keys, create=False):
    for key in keys:
        config = config.setdefault(key, {}) if create else config.get(key, {})
        if not isinstance(config, dict):
            raise ValueError(f"Expected object at {key}; merge manually.")
    return config


def validate_config(config, schema_file=None):
    """Basic V2 structure; optional official full local schema (no network)."""
    if not isinstance(config, dict):
        raise ValueError("Expected a JSON object")
    for key in ("agents", "commands", "mcp", "providers"):
        if key in config and not isinstance(config[key], dict):
            raise ValueError(f"{key} must be an object")
    for group, keys in MAPS.items():
        for key, val in config_map(config, keys).items():
            if not isinstance(val, dict):
                raise ValueError(f"{group} {key} must be an object")
    for key in LISTS.values():
        if key in config and not isinstance(config[key], list):
            raise ValueError(f"{key} must be a V2 ordered list")
    for key in ("permissions", "policies"):
        for rule in config.get(key, []):
            if (not isinstance(rule, dict) or set(rule) != {"action", "resource", "effect"}
                    or not all(isinstance(v, str) and v for v in rule.values())
                    or rule["effect"] not in ({"allow", "deny"} if key == "policies" else {"allow", "deny", "ask"})):
                raise ValueError(f"Invalid {key} statement")
    if schema_file:
        try:
            import jsonschema
        except ImportError as exc:
            raise ValueError("Install requirements-dev.txt to use --schema-file.") from exc
        schema = ws.read_json(schema_file)
        try:
            jsonschema.Draft202012Validator.check_schema(schema)
            errors = list(jsonschema.Draft202012Validator(schema).iter_errors(config))
        except jsonschema.SchemaError as exc:
            raise ValueError("Invalid local schema.") from exc
        if errors:
            # Do not echo values: they may include credentials.
            raise ValueError("Official schema rejected config at: " +
                             ", ".join("/".join(map(str, e.absolute_path)) or "root" for e in errors[:10]))


class Scope:
    def __init__(self, args):
        self.args = args
        self.global_path = ws.active_file(args).expanduser().absolute()
        self.project = ws.project_root(args.project) if args.project else None
        self.root = self.project or self.global_path.parent
        self.extensions = self.root / ".opencode" if self.project else self.root
        self.store = self.global_path.parent / ".workspace-backups" / "manager"
        if self.project and self.store.is_relative_to(self.project):
            raise ValueError("Global backup store must be outside the project.")
        if self.project:
            self.layers = ws.project_layers(self.project, self.global_path)
            self.path = ws.project_target(self.project, self.layers)
        else:
            self.path = self.global_path
            ws.assert_safe_destination(self.root, self.path)
            ws.sibling_check(self.path)
            self.layers = [(self.path, ws.read_json(self.path))] if self.path.is_file() else []
        self.config = copy.deepcopy(dict(self.layers).get(self.path, {"$schema": ws.SCHEMA}))
        self.key = hashlib.sha256(str(self.root).encode()).hexdigest()[:24]

    def check_target(self, path):
        ws.assert_safe_destination(self.root, path)
        ws.sibling_check(path)
        # Restrict restoration and manager writes to config, private registry and extension files.
        allowed_json = {self.path}
        if self.project:
            # A previously restored absence can change project_target() from nested to direct.
            for candidate in (self.project / "opencode.json", self.project / ".opencode/opencode.json"):
                if candidate == path:
                    competing = self.project / ".opencode/opencode.json" if candidate.parent == self.project else self.project / "opencode.json"
                    ws.sibling_check(competing)
                    if competing.exists() or competing.is_symlink():
                        raise ValueError("Competing project config exists; merge manually before restoring.")
                    allowed_json.add(candidate)
        if path not in allowed_json and not (not self.project and path == self.root / ".workspace-projects.json"):
            if not path.is_relative_to(self.extensions):
                raise ValueError("Target outside selected extension scope.")
            parts = path.relative_to(self.extensions).parts
            if (len(parts) == 2 and parts[0] in ("agents", "commands") and parts[1].endswith(".md")
                    and ID.fullmatch(Path(parts[1]).stem) and parts[1].lower() != "readme.md"):
                return
            if len(parts) >= 3 and parts[0] == "skills" and ID.fullmatch(parts[1]) and all(not part.startswith(".") for part in parts[2:]):
                return
            raise ValueError("Unsupported manager target.")

    def change(self, path, data, *, dry=None):
        self.check_target(path)
        before = read_bytes(path)
        if before == data:
            print(f"Unchanged: {path}")
            return
        print(f"{'Remove' if data is None else 'Update' if before is not None else 'Create'}: {path}")
        if (self.args.dry_run if dry is None else dry):
            print("Dry run; nothing written.")
            return
        store = self.store / self.key
        ws.assert_safe_destination(self.store, store)
        store.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(store, 0o700)
        backup_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        record = store / backup_id
        record.mkdir(mode=0o700)
        meta = {"target": str(path.relative_to(self.root)), "before": digest(before), "after": digest(data)}
        if before is not None:
            private_write(record / "original", before)
        private_write(record / "manifest.json", json_bytes(meta))
        print(f"Backup: {backup_id} ({record})")
        if data is None:
            path.unlink()
        else:
            private_write(path, data, preserve_mode=True)
        print("Saved. Inspect runtime policy, account and model before use.")

    def save(self):
        validate_config(self.config, self.args.schema_file)
        if self.path.exists() and ws.read_json(self.path) == self.config:
            print(f"Unchanged: {self.path}")
            return
        self.change(self.path, json_bytes(self.config))

    def restore(self, name):
        if not re.fullmatch(r"\d{8}T\d{12}Z", name):
            raise ValueError("Use a backup ID from backup list.")
        record = self.store / self.key / name
        ws.assert_safe_destination(self.store, record / "manifest.json")
        meta = ws.read_json(record / "manifest.json")
        relative = Path(meta["target"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid backup target")
        path = self.root / relative
        self.check_target(path)
        before = None
        if meta["before"] is not None:
            ws.assert_safe_destination(self.store, record / "original")
            before = (record / "original").read_bytes()
            if digest(before) != meta["before"]:
                raise ValueError("Backup integrity check failed")
        if digest(read_bytes(path)) != meta["after"] and not self.args.replace:
            raise ValueError("Target changed since backup; review and use --replace if intentional.")
        if path.name == "opencode.json" and before is not None:
            validate_config(json.loads(before), self.args.schema_file)
        self.change(path, before)

    def list_backups(self):
        store = self.store / self.key
        ws.assert_safe_destination(self.store, store)
        for record in sorted(store.glob("*/manifest.json")):
            ws.assert_safe_destination(self.store, record)
            meta = ws.read_json(record)
            print(record.parent.name, meta["target"])
        print("Manager backups only; older installer/route backups remain on disk.")


def private_write(path, data, preserve_mode=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".workspace-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        if preserve_mode and path.exists():
            os.chmod(temp, path.stat().st_mode & 0o777)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def accept(args):
    if not args.dry_run and not args.acknowledge_risk:
        raise ValueError("Review security, code execution, data exposure and billing; pass --acknowledge-risk to apply.")


def markdown_path(scope, group, name):
    return (scope.extensions / "skills" / name / "SKILL.md" if group == "skill"
            else scope.extensions / ("agents" if group == "agent" else "commands") / (name + ".md"))


def markdown_items(scope, group):
    base = scope.extensions / ("skills" if group == "skill" else "agents" if group == "agent" else "commands")
    ws.assert_safe_destination(scope.root, base)
    for path in sorted(base.glob("*/SKILL.md" if group == "skill" else "*.md")):
        if path.name == "README.md":
            continue
        ws.assert_safe_destination(scope.root, path)
        print(f"{path.parent.name if group == 'skill' else path.stem} [Markdown: {path}]")


def markdown_change(scope, group, args):
    path = markdown_path(scope, group, identifier(args.name))
    scope.check_target(path)
    if args.operation == "add" and path.exists():
        raise ValueError("Definition exists; use edit.")
    if args.operation in ("edit", "remove") and not path.is_file():
        raise ValueError("No local definition; inherited definitions are not removed here.")
    if args.operation == "remove":
        scope.change(path, None)
        return
    source = args.file.expanduser().absolute()
    assets = []
    if group == "skill" and source.is_dir():
        ws.assert_safe_destination(source, source)
        for item in sorted(source.rglob("*")):
            ws.assert_safe_destination(source, item)
            if item.is_dir():
                continue
            if not item.is_file():
                raise ValueError(f"Unsupported skill resource: {item}")
            dest = path.parent / item.relative_to(source)
            scope.check_target(dest)
            if item != source / "SKILL.md":
                data = item.read_bytes()
                existing = read_bytes(dest)
                if args.operation == "add" and existing is not None and existing != data:
                    raise ValueError("Skill resource already exists; edit or manually merge.")
                assets.append((dest, data))
        source = source / "SKILL.md"
    ws.assert_safe_destination(source.parent, source)
    content = source.read_bytes()
    text = content.decode("utf-8")
    if not text.strip():
        raise ValueError("Empty Markdown definition.")
    if group in ("skill", "agent"):
        try:
            import yaml
        except ImportError as exc:
            raise ValueError("Install requirements-dev.txt to validate Markdown metadata.") from exc
        parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.MULTILINE)
        if len(parts) != 3 or parts[0].strip() or not parts[2].strip():
            raise ValueError("Expected YAML frontmatter and nonempty body.")
        try:
            meta = yaml.safe_load(parts[1])
        except yaml.YAMLError as exc:
            raise ValueError("Invalid YAML frontmatter") from exc
        if not isinstance(meta, dict) or not meta.get("description"):
            raise ValueError("Description is required.")
        if group == "skill" and not isinstance(meta.get("name"), str):
            raise ValueError("Skill name is required.")
        if group == "agent":
            meta.pop("name", None)
            if "model" not in meta:
                print("Markdown agent has no explicit model; verify inheritance or use agent set-model to avoid paid routing.")
            validate_config({"agents": {args.name: dict(meta, system=parts[2].strip())}}, args.schema_file)
    for dest, data in assets:
        scope.change(dest, data)
    scope.change(path, content)


def mapped(scope, group, args):
    op = args.operation
    if op == "list":
        for name in config_map(scope.config, MAPS[group]):
            print(f"{name} [JSON: {scope.path}]")
        if group in ("agent", "command"):
            markdown_items(scope, group)
        print("Selected scope only; inherited and managed definitions may also exist.")
        return
    if op == "set-model":
        return model_command(scope, args, "set")
    accept(args)
    if getattr(args, "markdown", False):
        return markdown_change(scope, group, args)
    name = identifier(args.name)
    entries = config_map(scope.config, MAPS[group], create=True)
    if op == "add":
        if name in entries:
            raise ValueError("Entry exists; use edit.")
        value = ws.read_json(args.file)
    elif name not in entries:
        raise ValueError("No local JSON entry; add an explicit local definition or edit its owning scope.")
    elif op == "remove":
        del entries[name]
        return scope.save()
    elif op in ("enable", "disable"):
        entries[name]["disabled"] = op == "disable"
        return scope.save()
    else:
        value = merge(entries[name], ws.read_json(args.file))
    if group == "agent" and op == "add":
        value.setdefault("mode", "subagent")
        value.setdefault("model", "opencode/big-pickle")
        if not value.get("description") or not value.get("system"):
            raise ValueError("New JSON agent requires description and system.")
    if group == "command" and not isinstance(value.get("template"), str):
        raise ValueError("Command requires a template string.")
    if group == "mcp":
        if value.get("type") == "local":
            if not isinstance(value.get("command"), list) or not value["command"] or not all(isinstance(x, str) for x in value["command"]):
                raise ValueError("Local MCP needs a command argv array.")
        elif value.get("type") == "remote":
            if not isinstance(value.get("url"), str) or not value["url"]:
                raise ValueError("Remote MCP needs a URL.")
        else:
            raise ValueError("MCP type must be local or remote.")
        if op == "add":
            value["disabled"] = True
    entries[name] = value
    scope.save()


def ordered(scope, args):
    entries = scope.config.setdefault(LISTS[args.command], [])
    if not isinstance(entries, list):
        raise ValueError("Expected V2 ordered array.")
    if args.operation == "list":
        for i, value in enumerate(entries):
            # Keep plugin options private, show only package identifier.
            print(i, value.get("package", "(object)") if args.command == "plugin" and isinstance(value, dict) else value)
        return
    accept(args)
    if args.operation == "remove":
        del entries[safe_id_index(args.name, entries)]
    else:
        value = read_value(args.file)
        if args.command == "plugin":
            if not (isinstance(value, str) and value or isinstance(value, dict) and isinstance(value.get("package"), str)):
                raise ValueError("Plugin must be a package string or package object.")
        elif not isinstance(value, dict) or (args.command == "policy" and value.get("action") not in POLICY_ACTIONS):
            raise ValueError("Expected a V2 rule object with a supported action.")
        if args.operation == "add":
            entries.append(value)
        else:
            entries[safe_id_index(args.name, entries)] = value
    scope.save()


def pointer(name):
    if not name.startswith("/") or re.search(r"~(?![01])", name):
        raise ValueError("Use an RFC 6901 pointer, e.g. /agents/reviewer/steps.")
    return [part.replace("~1", "/").replace("~0", "~") for part in name[1:].split("/")]


def configuration(scope, args):
    op = args.operation
    if op == "show":
        print(f"Selected config: {scope.path}")
        print("JSON preview only; not merged runtime config. Layers:")
        for path, config in scope.layers:
            print(f"  {path}: {', '.join(config)}")
        if args.merged:
            preview = {}
            for _, config in scope.layers:
                preview = merge(preview, config)
            preview["policies"] = ws.project_policy_preview(scope.layers)["policies"]
            preview["permissions"] = [rule for _, config in scope.layers for rule in config.get("permissions", [])]
            print("Approximation: objects merged, other arrays replaced, policies reversed, permissions appended. Markdown, special array merges, managed settings and runtime state excluded.")
            if args.reveal:
                print(json.dumps(preview, indent=2, ensure_ascii=False))
            else:
                print("Merged top-level keys:", ", ".join(preview))
        elif args.reveal:
            print(json.dumps(scope.config, indent=2, ensure_ascii=False))
        return
    if op == "validate":
        validate_config(scope.config, args.schema_file)
        print("PASS: " + ("official schema + basic structure" if args.schema_file else "basic V2 structure only"))
        return
    if op == "export":
        path = args.output.expanduser().absolute()
        ws.assert_safe_destination(path.parent, path)
        # Exclusive private file, never overwrite.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(json_bytes(scope.config))
        print("Exported selected config; may contain credentials. Keep private.")
        return
    accept(args)
    if op == "import":
        value = ws.read_json(args.file)
        scope.config = value if args.replace else merge(scope.config, value)
    else:
        *parents, key = pointer(args.name)
        obj = config_map(scope.config, parents, create=op == "set")
        if op == "set":
            obj[key] = read_value(args.file)
        else:
            if key not in obj:
                raise ValueError("No local value at pointer.")
            del obj[key]
    scope.save()


def model_command(scope, args, op):
    if op == "list":
        if scope.project:
            ws.print_project_routes(scope.layers)
        else:
            ws.show_models(scope.config)
            for name, definition in scope.config.get("agents", {}).items():
                if name not in (*ws.ROLES, *ws.BUILTINS):
                    print(name, ws.model_label(definition.get("model")))
        return
    name = args.name
    configs = [c for _, c in scope.layers]
    if name not in ("all", "default", *ws.ROLES, *ws.BUILTINS):
        identifier(name)
        paths = [markdown_path(scope, "agent", name), scope.global_path.parent / "agents" / (name + ".md")]
        for path in paths:
            ws.assert_safe_destination(path.parent, path)
        if any(path.is_file() for path in paths):
            configs.append({"agents": {name: {}}})
    ws.validate_role(name, scope.config, *configs)
    if op == "set":
        ws.change_model(scope.config, name, args.model, args.acknowledge_billing,
                        provider_config=ws.project_policy_preview(scope.layers) if scope.project else None)
    else:
        accept(args)
        if name == "all":
            raise ValueError("Unset one model at a time.")
        if name in ("default", "supervisor"):
            scope.config.pop("model", None)
        if name != "default":
            agents = scope.config.get("agents", {})
            if name in agents:
                agents[name].pop("model", None)
                if not agents[name]:
                    del agents[name]
        print("Removing explicit route may inherit another model. Verify account and billing.")
    scope.save()


def registry(scope, args):
    if scope.project:
        raise ValueError("Project registry is global; omit --project.")
    path = scope.root / ".workspace-projects.json"
    scope.check_target(path)
    entries = ws.read_json(path) if path.exists() else {}
    if args.operation == "list":
        for name, location in entries.items():
            print(name, location)
        return
    name = identifier(args.name)
    if args.operation == "add":
        if name in entries:
            raise ValueError("Project ID already registered.")
        entries[name] = str(ws.project_root(args.directory))
    else:
        if name not in entries:
            raise ValueError("Unknown project ID.")
        del entries[name]
    scope.change(path, json_bytes(entries))


def interactive(args):
    # Reuse the same CLI parser, validation and backup paths. No shell/eval.
    prefix = []
    if args.config_dir:
        prefix += ["--config-dir", str(args.config_dir)]
    if args.schema_file:
        prefix += ["--schema-file", str(args.schema_file)]
    if args.source:
        prefix += ["--source"]
    elif args.project:
        prefix += ["--project", str(args.project)]
    else:
        prefix += ["--global"]
    menu = [g for g in GROUPS if g != "interactive"]
    while True:
        print("\nOpenCode Workspace Manager —", " ".join(prefix))
        for i, name in enumerate(menu, 1):
            print(f"{i:2}. {name}")
        print(" 0. Exit")
        try:
            choice = input("Category: ").strip()
            if choice == "0":
                return 0
            name = menu[int(choice) - 1] if choice.isdecimal() and 1 <= int(choice) <= len(menu) else None
            if not name:
                print("Choose a listed category.")
                continue
            try:
                ws.main(prefix + [name, "--help"])
            except SystemExit:
                pass
            tail = input(f"{name} arguments (blank to return): ").strip()
            if tail or name == "doctor":
                try:
                    ws.main(prefix + [name] + shlex.split(tail))
                except (SystemExit, ValueError):
                    print("Invalid arguments; review help.")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0


def run(args):
    if args.command == "interactive":
        return interactive(args)
    scope = Scope(args)
    if not scope.layers and args.command not in ("project", "doctor", "backup"):
        raise ValueError("No installed global config; install-global first.")
    if args.command == "doctor":
        print("Scope:", scope.root, "\nConfig:", scope.path)
        for path, config in scope.layers:
            validate_config(config, args.schema_file)
            print("Checked:", path)
        if not scope.layers:
            raise ValueError("No installed global config; install-global first.")
        ws.routing_notice(scope.layers[0][1])
        for name in ("agents", "skills", "commands", "plugins", "themes", *(("workspace",) if scope.project else ())):
            path = scope.extensions / name
            ws.assert_safe_destination(scope.root, path)
            if path.exists() and not path.is_dir():
                raise ValueError(f"Expected extension directory: {path}")
            print(f"{name}: {path} ({'present' if path.is_dir() else 'absent'})")
        print("PASS: static checks only; use OpenCode to verify live catalog, extensions and auth.")
    elif args.command == "config":
        configuration(scope, args)
    elif args.command in MAPS:
        mapped(scope, args.command, args)
    elif args.command in ("skill", "workflow"):
        if args.operation == "list":
            if args.command == "workflow":
                print("Workflow = prompt command, not a separate OpenCode runtime field.")
                mapped(scope, "command", args)
            else:
                markdown_items(scope, "skill")
        else:
            accept(args)
            if args.command == "workflow" and not args.markdown:
                mapped(scope, "command", args)
            else:
                markdown_change(scope, "skill" if args.command == "skill" else "command", args)
    elif args.command in LISTS:
        ordered(scope, args)
    elif args.command == "model":
        model_command(scope, args, args.operation)
    elif args.command == "project":
        registry(scope, args)
    elif args.command == "backup":
        if args.operation == "list":
            scope.list_backups()
        else:
            accept(args)
            scope.restore(args.name)
    return 0
