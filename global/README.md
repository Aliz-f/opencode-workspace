# Global configuration

This directory is the **source template**, not where OpenCode automatically searches when you clone the repository. Install it to your user configuration directory using `python3 scripts/workspace.py install-global`. For manual installation, copy only deployable files; do not copy the READMEs into agent or command discovery directories.

## Layout

```text
~/.config/opencode/
  opencode.json
  AGENTS.md
  agents/             # named agents and role permissions
  commands/           # reusable slash commands
  skills/<id>/SKILL.md
  plugins/            # optional; none installed by this template
```

OpenCode V2 accepts JSON or JSONC. The checked-in and generated config intentionally uses strict JSON for standard-library tooling. If you prefer JSONC, rename after manual migration and edit it yourself; the helpers refuse to manage a competing sibling. Do not retain both variants. Check actual global directory with `opencode debug paths config`.

## What the default settings do

| Field | Default and reason | How to customize |
|---|---|---|
| `$schema` | Official current configuration schema | Keep it for IDE validation. Validate against your installed version if it differs. |
| `model` | `opencode/big-pickle` | Use `set-model all`, `set-model supervisor`, or edit the string. Root model alone does not reset existing sessions or every role. |
| `default_agent` | `supervisor` | Set another visible primary-capable agent only when intentionally changing the entry point. |
| `agents` | One explicit model per role and built-in agent | Edit model entries here, leave Markdown focused on role behavior. Explicit worker models prevent inherited supervisor inference. |
| `update` | `notify` | `disable` or `auto`; global only. Restart after an update. |
| `share` | `disabled` | Deliberate opt-in only after privacy review. |
| `automations` | `false` | Stops scheduled/push automation by default. Workflows here are user-triggered commands, not scheduled jobs. |
| `snapshots` | `true` | OpenCode's undo/revert assistance; not a replacement for commits or backups. |
| `formatter` | `true` | Available built-in formatters; configure per project to match existing tooling. |
| `warming` | `false` | No periodic cache-warming model calls. |
| `compaction` | automatic, buffer 15% | Tune using actual context limits and measured behavior. It is not a monetary budget. Summary generation can still consume tokens. |
| `tool_output` | 1000 lines, 30000 bytes | Adjust after checking truncated logs and context limits. Output limit is not a command resource limit. |
| `watcher.ignore` | common large generated directories | Add project-specific ignored patterns. Does not deny file access. |
| `mcp.servers` | empty | Merge server objects into this map; see [MCP](../examples/mcp/README.md). |
| `permissions` | ask-first, selected discovery allowed | Rules are ordered; agent rules append after common rules. See [security](../docs/security-and-cost.md). |
| `policies` | all provider/integration wildcard allows and explicit risk restrictions | Broader policy wins over project policy. Use model helpers for route switches; modify specific other rules only with informed approval. |

Other supported fields such as `providers`, `instructions`, `skills`, `commands`, `references`, `worktree`, `plugins`, `media`, `websearch`, `shell`, and `experimental` are intentionally omitted unless needed. Add the supported field to this config; refer to [official config](https://opencode.ai/docs/config/), [scope guide](../docs/scope-and-customization.md) and schema. Cloud credentials belong in account connections, service environment variables, or private files, not Git. Do not add a top-level `permission` or `agent` when targeting V2.

## Change global model versus project model

```bash
python3 scripts/workspace.py models
python3 scripts/workspace.py set-model developer opencode/big-pickle
python3 scripts/workspace.py set-model all opencode/big-pickle
```

`set-model supervisor` updates the root default as well; `set-model default` changes only the root; `set-model all` resets all managed roles/built-ins; other role changes affect that role only. Every helper change backs up the current config. If you want this change in Git rather than the installed copy, use `--source` before the subcommand. Projects can override specific role models with `agents` in their config, and all providers/accounts are eligible under the shipped global routing policy, subject to managed restrictions and authentication. Verify what actually runs; existing session selections are separate from configuration.

## Global instructions

Edit installed `AGENTS.md` for principles applicable to all repositories: evidence, approvals, privacy, and avoiding unrelated changes. Do not put project-specific packages, test commands, secrets, or transient feature requirements here. Add a project's special instructions in its own root `AGENTS.md`; nested files are discovered as the agent examines files. Instructions coexist rather than automatically resolving conflicts.

## Add global and project extensions

- [Add or override agents](agents/README.md)
- [Add a global or project skill](skills/README.md)
- [Add a slash command](commands/README.md)
- [Configure an MCP server](../examples/mcp/README.md)
- [Enable a plugin only after reviewing it](plugins/README.md)
- [Provider profiles and exact models](../profiles/README.md)

## Sync, backup, rollback

Git is the source of truth for reusable templates. Installed config may differ locally (for example during an API trial). Compare before updating:

```bash
diff -u global/opencode.json ~/.config/opencode/opencode.json
python3 scripts/workspace.py install-global --dry-run
```

Install refuses differing files. For an intentional replacement, `install-global --replace` backs up every affected file under `.workspace-backups/<UTC timestamp>/`. A model/profile switch also writes a dated backup. Backups may contain sensitive local settings: keep private. To restore, stop active sessions and copy the individual desired backup over the current file, after saving current changes. Remove new installed files individually if unwanted; the helper does not purge unrelated user files. Use `opencode service restart` only after active work is stopped. Start a new session and check `/models` and policies.

Source: [OpenCode config](https://opencode.ai/docs/config/), [model selection](https://opencode.ai/docs/models/), [instructions](https://opencode.ai/docs/instructions/).

Already installed? Use `install-global --keep-config --replace --dry-run` before updating reusable prompts. See [upgrade guide](../docs/upgrade-and-validation.md) for preserving the installed main config and reviewing any locally customized template files.

## Workspace Manager

For global CRUD, model routing, config inspection, extension imports and backups, use `python3 scripts/workspace.py --global interactive` from the checkout or the [manager guide](../docs/workspace-manager.md).
