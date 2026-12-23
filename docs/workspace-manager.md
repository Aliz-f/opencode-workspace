# OpenCode Workspace Manager (V2)

The workspace manager is an owner-side Python CLI for editing and maintaining the existing OpenCode harness. It does not implement a new agent runtime, install model providers, connect accounts, send prompts, run plugins or execute shell commands. It writes documented OpenCode V2 configuration and extension files.

## 1. Upgrade, install and choose a scope

Run from the checkout, after finishing active tasks:

```bash
git status --short
git pull --ff-only
python3 -m unittest discover -s tests -v
python3 scripts/workspace.py --help
```

This update does not require replacing your existing global or project configuration. For a first installation only, run `python3 scripts/workspace.py install-global --dry-run` and then without dry-run. For an older restricted provider configuration, see [targeted migration](upgrade-and-validation.md). Existing projects can be managed without reinitializing. For a new empty directory, use `init-project PATH --dry-run` first.

All global options precede the subcommand. These examples use Bash or Zsh:

```bash
WS="$PWD/scripts/workspace.py"  # run at checkout root
PROJECT="$HOME/aliz_projects/opencode-test"
python3 "$WS" --global doctor
python3 "$WS" --project "$PROJECT" doctor
```

| Scope | Target |
|---|---|
| Omit scope / `--global` | `$XDG_CONFIG_HOME/opencode` or `~/.config/opencode` |
| `--project PATH` | Exact project root; local direct or nested JSON and .opencode extensions |
| `--project-id ID` | Registered project path, same behavior as --project |
| `--source` | Checkout global template; changes are not deployed automatically |
| `--config-dir PATH` | Alternate global config and backup store, useful for isolated trials |

The manager requires strict JSON for config files it inspects. JSONC, competing files, symlinks, ambiguous direct/nested targets and Home/root projects are refused rather than rewritten. It does not scan arbitrary home directories. The project root and global config may not overlap the backup store. When running against an existing project, run `preflight` separately to confirm the Git root and status.

## 2. Validation and change safety

Python 3.10+ suffices for most commands. For Markdown metadata and full official schema validation:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
curl --fail --location https://opencode.ai/config.json -o /tmp/opencode-v2-schema.json
.venv/bin/python "$WS" --schema-file /tmp/opencode-v2-schema.json --global config validate
```

Use a schema matching your installed version; current upstream can differ. The local schema option runs on manager config saves and project profiles, and on JSON-converted Markdown agent definitions. Without it, basic structural checks are not complete schema validation. The separate `scripts/validate.py` validates the tracked templates and generated profiles. Commands do not contact the schema URL themselves.

Most manager mutations require `--acknowledge-risk` on actual apply (not dry-run). It acknowledges executable extensions, data exposure, rule changes and billing consequences. The model-specific commands instead retain `--acknowledge-billing` for providers outside OpenCode/Ollama. Always preview first, then repeat with the acknowledgment and without dry-run:

```bash
python3 "$WS" --global agent add api-reviewer --file /tmp/agent.json --dry-run
python3 "$WS" --global agent add api-reviewer --file /tmp/agent.json --acknowledge-risk
```

Dry-run reads/validates input, lists affected targets, and writes nothing. Existing JSON objects are recursively merged for edit/import, with explicitly supplied arrays/scalars replacing old values. Add refuses an existing local ID; remove deletes the selected local entry, not an inherited entry. Changes are atomic per file, not transactional across multiple files. Avoid concurrent editors or active OpenCode sessions. Generic config editing is powerful: it can deliberately change security rules or paid routes, so inspect inputs and backups. Never put secrets into tracked config; use approved integrations or documented secret references.

## 3. Command reference

All examples below are usable with either scope unless noted. Run any group with `--help` or a subcommand with `--help` for exact arguments.

| Group | Operations | Input |
|---|---|---|
| config | show, validate, set, unset, import, export | JSON value/object file, JSON pointer |
| agent | list, add, edit, remove, set-model | JSON definition or Markdown |
| model | list, set, unset | role and verified catalog ID |
| profile | list or profile name | optional worker/supervisor model |
| skill | list, add, edit, remove | SKILL.md or local skill directory |
| mcp | list, add, edit, remove, enable, disable | V2 server JSON object |
| provider | list, add, edit, remove | V2 provider JSON object |
| plugin | list, add, edit, remove | JSON string or package object |
| command | list, add, edit, remove | JSON command or Markdown |
| workflow | list, add, edit, remove | command definition; no separate runtime field |
| permission, policy | list, add, edit, remove | ordered rule JSON object |
| project | list, add, remove | global-only path registry |
| backup | list, restore | scope-specific backup ID |
| doctor, interactive | direct command | selected scope |

Legacy commands `models`, `set-model`, `unset-model`, `install-global`, `init-project`, `preflight`, `open-providers` remain available. New `model unset` works globally too; removing an explicit free assignment can lead to paid inherited models.

## 4. Agents and model routing

Create /tmp/agent.json (review and use a currently available free model):

```json
{
  "description": "Review Python API contracts",
  "mode": "subagent",
  "model": "opencode/big-pickle",
  "system": "Read the assigned code and report findings with evidence. Do not edit."
}
```

```bash
python3 "$WS" --project "$PROJECT" agent add api-reviewer --file /tmp/agent.json --dry-run
python3 "$WS" --project "$PROJECT" agent add api-reviewer --file /tmp/agent.json --acknowledge-risk
python3 "$WS" --project "$PROJECT" agent list
python3 "$WS" --project "$PROJECT" agent set-model api-reviewer opencode/big-pickle --dry-run
python3 "$WS" --project "$PROJECT" agent set-model api-reviewer opencode/big-pickle
```

New JSON agents default to subagent and Big Pickle if omitted. JSON edit merges supplied fields, including model/request/permissions; it is not a Markdown editor. To import a reviewed Markdown definition, pass `--markdown --file /path/agent.md`. Remove with `--markdown` removes only the Markdown file. JSON and Markdown can both contribute to an agent, so use list and review both before deleting. JSON routing can override Markdown model settings; inspect actual child metadata. A new agent does not automatically gain delegation rights: the shipped supervisor denies unapproved children. Add the precise permission in its owning config only after review; no security rules are relaxed automatically. See [agents](../global/agents/README.md) and [official documentation](https://opencode.ai/docs/agents/).

```bash
python3 "$WS" --global model list
python3 "$WS" --project "$PROJECT" model list
python3 "$WS" --project "$PROJECT" model set supervisor opencode/big-pickle
python3 "$WS" --project "$PROJECT" model unset supervisor --acknowledge-risk
python3 "$WS" profile list
python3 "$WS" --project "$PROJECT" profile free-opencode --dry-run
python3 "$WS" --project "$PROJECT" profile free-opencode
```

Project profiles reset local managed routes and, for Ollama, the local endpoint. They preserve project policy and never edit global config; matching JSON provider denies are checked. Global profiles retain previous behavior (all providers open). A profile resets all managed roles; use individual model commands if you want to preserve existing routing. For paid/subscription models, replace the ID with a verified one and add `--acknowledge-billing`. Provider access is not a price firewall.

## 5. Skills

A reviewed skill can contain only SKILL.md, or a folder with supporting resources. Example /tmp/example-skill/SKILL.md:

```markdown
---
name: API Review
description: Check API contract changes and regression risk
---

Read the assigned files and identify missing boundary tests.
```

```bash
python3 "$WS" --global skill add api-review --file /tmp/example-skill --dry-run
python3 "$WS" --global skill add api-review --file /tmp/example-skill --acknowledge-risk
python3 "$WS" --global skill list
python3 "$WS" --global skill edit api-review --file /tmp/example-skill/SKILL.md --acknowledge-risk
python3 "$WS" --global skill remove api-review --acknowledge-risk
```

Use project scope for project-specific skills. Add/edit accepts a local file or full directory, rejects symlinks and hidden paths, copies reviewed resources without executing them, and preserves unrelated existing resources. Directory updates are backed up per file. Remove deactivates the local skill by removing SKILL.md, retaining resources to avoid unexpected deletion. Restore via backup to reactivate. External skill paths/catalogs can be set using generic config; list covers only direct selected extension locations. See [skills](../global/skills/README.md).

## 6. MCP servers, providers and plugins

Example /tmp/mcp.json:

```json
{"type": "local", "command": ["echo", "replace-with-reviewed-server"], "disabled": true}
```

This is a nonfunctional placeholder, not a real MCP server. Replace with a verified server command. New MCP entries are always initially disabled, even if the input specifies otherwise. Enable explicitly only after reviewing the executable, auth, data, and existing policy:

```bash
python3 "$WS" --project "$PROJECT" mcp add example --file /tmp/mcp.json --acknowledge-risk
python3 "$WS" --project "$PROJECT" mcp list
python3 "$WS" --project "$PROJECT" mcp enable example --dry-run
python3 "$WS" --project "$PROJECT" mcp enable example --acknowledge-risk
python3 "$WS" --project "$PROJECT" mcp disable example --acknowledge-risk
python3 "$WS" --project "$PROJECT" mcp remove example --acknowledge-risk
```

A remote server uses `type: remote` and `url` in JSON. Existing MCP policy can override enablement; the manager never connects or changes policy automatically. Confirm actual connection with `opencode mcp list`. See [MCP examples](../examples/mcp/README.md).

Custom providers are named JSON objects under `providers`. Use a reviewed JSON file with the exact documented provider adapter, settings and models. For instance, a loopback Ollama settings override:

```json
{"settings": {"baseURL": "http://127.0.0.1:11434/v1"}}
```

```bash
python3 "$WS" --global provider add ollama --file /tmp/provider.json --acknowledge-risk
python3 "$WS" --global provider list
python3 "$WS" --global provider edit ollama --file /tmp/provider.json --acknowledge-risk
```

The manager doesn't authenticate or discover live models. Use `/connect` and `/models` with verified account and price. See [official providers](https://opencode.ai/docs/providers/).

Plugins are an ordered list. Put a reviewed and pinned package string (JSON quoted string) or package/options object in /tmp/plugin.json. Use `plugin add --file /tmp/plugin.json`, `plugin list`, `plugin edit INDEX --file ...` or `plugin remove INDEX` with acknowledgment on mutations. The index is zero-based; re-list before modifying. It may cause OpenCode to install/execute code on subsequent startup; the manager itself does not. Local plugin directories can be referenced by documented path in the plugin declaration. List does not enumerate auto-discovered plugin files. [Plugin guide](../global/plugins/README.md).

## 7. Commands and workflows

A workflow is a slash command and/or skill using the existing agent harness, not a new configuration key. Create /tmp/command.json:

```json
{"description": "Plan a small change", "agent": "supervisor", "template": "Plan $ARGUMENTS. Do not modify files."}
```

```bash
python3 "$WS" --project "$PROJECT" workflow add plan-change --file /tmp/command.json --acknowledge-risk
python3 "$WS" --project "$PROJECT" workflow list
python3 "$WS" --project "$PROJECT" command edit plan-change --file /tmp/command.json --acknowledge-risk
python3 "$WS" --project "$PROJECT" command remove plan-change --acknowledge-risk
```

Both aliases manage commands in the same scope. Markdown command import is also supported using --markdown. Run `/plan-change` in OpenCode after creation. Review templates for embedded shell expansion and tool requests; the manager does not execute them. See [workflows](../workflows/README.md).

## 8. Policies, permissions and generic config

List ordered rules, then append, replace or remove by zero-based index. Example /tmp/policy.json:

```json
{"action": "skill.use", "resource": "untrusted-skill", "effect": "deny"}
```

```bash
python3 "$WS" --global policy list
python3 "$WS" --global policy add --file /tmp/policy.json --dry-run
python3 "$WS" --global policy add --file /tmp/policy.json --acknowledge-risk
```

Permission rules have the same object structure but permit `ask` too. `permission list/add/edit/remove` edits the common ordered list; agent-specific permissions are edited via agent JSON or its Markdown file. Project policy cannot supersede a broader policy; global wildcard provider allows supersede project provider denies. Last matching rule wins within a scope. Never weaken security rules as a side effect of adding an extension.

Generic config is the escape hatch for documented V2 fields without dedicated commands. Examples:

```bash
python3 "$WS" --global config show
python3 "$WS" --project "$PROJECT" config show --merged
printf '12\n' > /tmp/steps.json
python3 "$WS" --project "$PROJECT" config set /agents/reviewer/steps --file /tmp/steps.json --dry-run
python3 "$WS" --project "$PROJECT" config set /agents/reviewer/steps --file /tmp/steps.json --acknowledge-risk
python3 "$WS" --project "$PROJECT" config unset /agents/reviewer/steps --acknowledge-risk
```

RFC 6901 object-key pointers escape slash as ~1 and tilde as ~0; array indexes are not supported. Use an entire JSON array or ordered group commands. `config import --file PATH` merges objects and replaces supplied arrays/scalars; `--replace` deliberately replaces the entire scoped JSON (including security defaults if omitted). `config export --output PATH` creates a private new file, refuses overwrite; it may contain secrets. Export contains only selected JSON, not credentials stored elsewhere, prompts, MCP auth or other extensions. `show --reveal` explicitly prints raw config; avoid sharing its output. `--merged` is an approximate static JSON merge, not a runtime resolver; ordinary objects merge, arrays replace except policies/permissions, which are ordered separately. Markdown, special array merges, managed settings, environment substitution and live session choices are excluded. Without --reveal only keys and paths are shown.

## 9. Project registry, interactive mode and recovery

```bash
python3 "$WS" project add calculator "$PROJECT"
python3 "$WS" project list
python3 "$WS" --project-id calculator agent list
python3 "$WS" --project-id calculator interactive
python3 "$WS" project remove calculator
```

Registry is private local JSON under the installed global directory and ignored by Git. Removing an entry unregisters the name only; it never deletes the project. Menu selects a category and accepts the corresponding CLI argument string (including --dry-run and acknowledgment). It uses the same parser, not a shell. Select a scope before opening the menu.

```bash
python3 "$WS" --project "$PROJECT" backup list
# Replace BACKUP_ID with the listed actual timestamp
python3 "$WS" --project "$PROJECT" backup restore BACKUP_ID --dry-run
python3 "$WS" --project "$PROJECT" backup restore BACKUP_ID --acknowledge-risk
```

Manager backup records contain original bytes (or an absent-file marker), relative target and SHA-256 integrity hashes. They live under the global private .workspace-backups/manager store; project records are separated by a scope hash. Restore refuses an unexpected current target hash unless --replace is explicitly supplied; it creates a new backup of the current state first. Keep records private; old installer and legacy route backups remain in their original locations and require manual restoration. No account credentials are managed. Restart OpenCode after changes only when idle; verify actual model/account, extension state, and permissions in a fresh session. Doctor is a static check, not an authenticated provider test or OS sandbox.

## Complete project scaffold

Normal init-project creates the five native extension directories and the inert workspace management section guides (including MCP, providers, policies, models, profiles and workflow drafts). For an existing project use `init-project PATH --layout-only --dry-run`, then omit dry-run. This never modifies an existing config or prompt. See [project layout](../project/README.md#complete-project-layout).
