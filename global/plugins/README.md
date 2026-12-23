# Plugins (opt-in extensions)

No third-party plugin is installed by this repository. OpenCode V2 supports config `plugins` entries and plugin discovery, but plugins execute code in the server process. A plugin that changes provider selection or intercepts calls can bypass the guarantees you think a prompt provides. Review source, permissions, dependencies and versions before use.

## Global vs project

- Global: configure `plugins` in the user's `opencode.json(c)` or install a valid V2 plugin package/directory under `~/.config/opencode/plugins/` as documented by OpenCode. It will affect all projects.
- Project: add only a reviewed plugin to `.opencode/plugins/` or project config. A project plugin can still execute code on the local server with the user's permissions.
- Do not copy a V1 TypeScript hook example into V2 without migrating it. Consult [V2 plugins](https://opencode.ai/docs/plugins/) and the [V2 migration guide](https://opencode.ai/docs/migrate-v1/).

Illustrative config (choose a real reviewed package and version; do not paste a nonexistent placeholder):

```json
{
  "plugins": [
    {"package": "./path-to-reviewed-plugin", "options": {"enabled": true}}
  ]
}
```

`options` is plugin-specific; `enabled` in the example is not a generic loading switch. Use the actual V2 package format and documented management commands. Inspect `opencode plugin --help` and `opencode plugin check` before updating. For a managed restriction use `plugin.use` policy with the package name or absolute local path; an allow does not install a plugin. Some built-ins enforcing policy/console are intentionally non-removable.

## Possible extensions, deliberately not implemented

| Idea | Requirements before implementing |
|---|---|
| Usage monitor | Verified event schema and actual provider usage records; avoid collecting prompt content by default. |
| Free router/fallback | Explicit exact-model allowlist, reliable live prices/entitlements, cooldown and retry limits, explicit fail-closed behavior, no silent paid fallback. |
| Deterministic workflow gate | Stable API integration, task state/exit handling, idempotency, human decisions, recovery from partial updates. |
| Audit logging | Scoped access, retention, redaction, no credentials. |

Current repo uses native configuration/agents, prompt commands and `scripts/gate.py` for deterministic command checks; it does not pretend that these extensions exist. Build them only when measurements show a real need. Test in isolation; a plugin should not be required for the initial workflow.

For corresponding scoped CLI commands, dry-runs and backups, see the [Workspace Manager guide](../../docs/workspace-manager.md).
