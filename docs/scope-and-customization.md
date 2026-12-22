# Configuration scope and customization

The goal is to keep reusable engineering behavior stable, while allowing each repository to define its own conventions and toolchain. OpenCode V2 has documented discovery and merge rules. This repo mirrors them deliberately; `global/`, `project/`, `profiles/`, `examples/` and `workflows/` are organizational source folders in Git, not configuration search paths by themselves.

## 1. Precedence and discovery

For ordinary config fields, user global comes first, then directly named project configs from farthest ancestor to nearest, then configs inside `.opencode` directories from farthest to nearest; machine/managed config has final authority. OpenCode searches upward to filesystem root for project config. A `.opencode/opencode.json(c)` may override all direct project config files, even a direct config closer to the current directory. Use one style consistently, check parent dirs and use the exact paths reported by your release.

```text
~/.config/opencode/opencode.json    # global baseline
~/dev/project/opencode.json        # project override
~/dev/project/module/opencode.json # more local override
/etc/opencode/opencode.json        # managed machine overrides if present
```

Policies differ: global and managed policies are evaluated after project policies, so a project cannot re-enable a globally denied provider. Within one file the last matching policy wins. The workspace now ends its global routing policies with wildcard allows for provider use, integration use and integration connect; these also supersede matching project denies. Managed policy may still block them. Run the global open-providers migration once for existing installations; project routing does not require separate provider allow rules. Permissions have their own ordering: common rules first, then agent-specific appended rules, last match wins; policies can block even saved permission approvals. Instructions combine as text, no automated semantic conflict solver. See [configuration](https://opencode.ai/docs/config/) and [policies](https://opencode.ai/docs/policies/).

## 2. Which mechanism should I use?

| Need | Use | Scope decision |
|---|---|---|
| Default inference route / endpoint | `model`, `providers`, explicit `agents.<id>.model` | Global default; project override only if needed and allowed |
| Agent identity and style | Markdown in `agents` or JSON `agents` | Global generic roles, project domain roles |
| Instructions that always apply | `AGENTS.md` / `instructions` | Global principles, project and nested conventions |
| Reusable procedure | `skills/<id>/SKILL.md` | Global general methods, project domain-specific recipe |
| A trigger for a process | `commands/<id>.md` / `commands` | Global workflows, project command variants |
| Tool access | `permissions` / `policies` | Global safety baseline; scoped agent/project refinements |
| External tools | `mcp.servers` | Global only when truly useful everywhere; project for domain/deployment-specific connections |
| New executable behavior | `plugins` / plugin package | Prefer project scope, pin and review before loading |
| Architecture reference | `references` / `instructions` as appropriate | Project-specific context; never assume public |
| More context / output | `compaction` / `tool_output` | Conservative global baseline; project/model-specific needs |
| Parallel branches | `worktree.directory` and explicit worktrees | Per-project location; not automatic child isolation |

## 3. Merge behavior by type

- **Ordinary scalar** (`model`, `formatter`, etc.): nearest loaded matching setting wins except machine/managed precedence. Existing session selection may remain independent. Project `update` is ignored in V2.
- **Agents**: match ID; later scalars replace; request maps merge; permission entries append. JSON `agents` entries can merge with Markdown frontmatter. Explicitly configure every worker's model when using a paid supervisor.
- **Skills**: ID from path; later discovery source wins for duplicate ID. Explicit `skills` sources are additive, after normal discovery; relative paths from active workspace. A project same-ID skill usually replaces global; always check duplicates and permissions.
- **Commands**: file ID/name; later project definition replaces global. Frontmatter plus body is the full prompt template. Test command model/agent precedence.
- **MCP**: named server object replaces completely at higher config precedence. Empty map doesn't remove inherited entries—override complete object with `disabled: true` or remove original where declared.
- **Instructions**: global and project instructions both loaded; nested discovery when reading relevant code. `instructions` array adds paths/globs/URLs. Use trusted sources; URLs are fetched by OpenCode. Global/project conflict requires human clarification.
- **Plugins**: use documented V2 package/dir format. Merged plugin sources and policy govern loading, not an isolation boundary. Projects can contain executable plugins, so review before opening.
- **Policies**: broader configuration wins (managed > Console workspace > user > project), same-file last match. Never replace the array with only one permissive statement while adjusting models or MCP.

## 4. Typical workflow to introduce global changes

1. Edit the appropriate file in the workspace source or use `python3 scripts/workspace.py --source ...` for routing. If it's a private local secret, do not edit tracked files; use a private auth method.
2. Run offline tests and schema validation (`scripts/validate.py`), inspect `git diff`.
3. `install-global --dry-run` first. Existing differing files are a signal to merge. Use `--replace` only when backups and full overwrite are intended.
4. Complete active sessions, restart shared service if needed, reopen and inspect `/models`, selected agent, command list, actual child reports and MCP state.
5. Commit reviewed non-secret files to Git. Avoid tracking backups. For rollback, restore only necessary backup file and restart/new session.

## 5. Typical workflow to customize one project

1. Run `init-project` or manually merge [project scaffold](../project/).
2. Fill repository `AGENTS.md` and put narrow guidance close to code. Add actual setup/test commands and definition of done.
3. Add `.opencode/skills/<id>/SKILL.md`, `.opencode/commands/<name>.md` or `.opencode/agents/<name>.md` as needed; add MCP configuration to the project config.
4. To choose another globally allowed model for one role, use `agents.<id>.model` in project config; leave unrelated shared config unduplicated.
5. Validate effective behavior from a new session. Keep project instructions under Git. Commit only safe values. If an override conflicts with broader policy, ask the owner to approve broader policy change rather than patching around it.

## 6. Complete minimal project config example

The following shows a project override only; the actual project's setup commands belong in `AGENTS.md` and provider/role IDs must be verified.

```json
{
  "$schema": "https://opencode.ai/config.json",
  "agents": {"tester": {"model": "opencode/big-pickle"}},
  "instructions": ["CONTRIBUTING.md", "docs/architecture.md"],
  "mcp": {"servers": {}},
  "tool_output": {"max_lines": 1500, "max_bytes": 45000}
}
```

Do not duplicate the global policy or every agent file. If you truly need a project-specific tool policy, add a narrowly scoped restriction. Review global policy precedence because a broader explicit allow may override a narrower policy deny. A system/Console policy may override both.

## 7. Where do variables come from?

`{env:NAME}` and `{file:path}` work in JSON string values; missing variable/file substitutes an empty string. File path relative to config directory; absolute or home paths supported. This repo uses actual model IDs instead of env placeholders for model routing, so installation has a usable default and no dependence on client shell env. For service credentials check where server process receives environment, not just current shell. Use provider login or secure secret injection, never commit actual credentials. Explicitly verify session account on first use and after switching.

## 8. Provider and tool settings without extra roles

To add a custom compatible endpoint, use `providers.<id>` with V2's `package`, `settings.baseURL`, and `models`, only when documented and safe. All provider IDs are eligible by default under the shipped wildcard policy; managed restrictions and authentication still apply. The model key and backend `modelID` can differ. Set true context/output limits and tool capabilities only with evidence. V2 supports automatic local discovery for Ollama/LM Studio/vLLM, so don't invent an adapter for engines it already supports. See [providers](https://opencode.ai/docs/providers/) and [models](https://opencode.ai/docs/models/).

`websearch`, `media`, `snapshots`, `formatter`, `lsp`, and `references` may be added when needed. This repo chooses disabled web search by policy so adding web search settings alone won't re-enable it; read [security](security-and-cost.md) before changing. `experimental` features may change; do not depend on them for core lifecycle or free-only enforcement. Enabling a feature does not grant tool permissions.

For a static, strict-JSON view of project and ancestor routes, use `workspace.py --project PATH models` from the workspace checkout. Use `set-model ROLE ID --dry-run`, then rerun without dry-run for one project, or `unset-model ROLE` to remove its local override. The helper does not parse Markdown agent fields, managed configuration, account or live session model; verify actual runtime from a new session. A custom JSON-defined agent does not automatically gain supervisor delegation permission. Review the [local tooling guide](../scripts/README.md) for limitations.
