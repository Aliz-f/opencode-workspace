# Project-specific customization (any technology stack)

This is a neutral scaffold, not a catalog of project types. Apply it to a new or existing Git repository, then express the project's real constraints. Global agents and workflows remain available everywhere; add only overrides that genuinely differ.

## Initialize

```bash
# Run from the workspace repository
python3 scripts/workspace.py init-project ~/dev/my-project --dry-run
python3 scripts/workspace.py init-project ~/dev/my-project
```

The target must already exist. The helper copies `AGENTS.md`, `opencode.json`, and the contents of `.opencode/` excluding explanatory READMEs. It refuses to overwrite different files or introduce a rival `.opencode/opencode.json(c)` config. If project config already exists, merge relevant fields manually. `--replace` creates a backup but should not be used casually on a populated repository. The installer does not change Git configuration or install dependencies.

```text
my-project/
  AGENTS.md
  opencode.json
  .opencode/
    commands/project-check.md
    skills/project-context/SKILL.md
    agents/          # create as needed
    plugins/         # only if reviewed; not preinstalled
  ... actual project files ...
```

## 1. Set instructions

Fill the supplied `AGENTS.md`: purpose, stack discovered from the repository, exact install/build/test/lint commands, conventions, architecture, approved external access, and definition of done. Add nested `AGENTS.md` near specialized code. They are combined with global instructions; write additional rules that are compatible, not conflicting. Use `/project-check` to ask the supervisor to find missing commands. This is a read-only discovery workflow, not an installer.

## 2. Change a single project model

Merge this fragment into the **project** `opencode.json` after verifying the exact model and account. All providers are eligible under the shipped global wildcard policy:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "agents": {
    "tester": { "model": "opencode/big-pickle" }
  }
}
```

To reassign the supervisor, set both `model` and `agents.supervisor.model`; keep worker models explicit. New sessions and command model resolution differ from an already-open session. A project may choose a different allowed free model, but cannot lift a global policy deny. If a custom global policy denies the provider, inspect it and deliberately adjust the relevant policy; global profiles and open-providers reset routing rules. [Profiles](../profiles/README.md) explains how.

## 3. Add or override a project agent

Create `.opencode/agents/domain-expert.md`:

```markdown
---
description: Explain this project's domain rules without editing files
mode: subagent
model: opencode/big-pickle
steps: 8
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  - action: subagent
    resource: "*"
    effect: deny
---

Inspect the approved domain documentation and report relevant constraints with references.
Do not change files or call external tools.
```

This example blocks edits, shell and child tasks through those permissions, not every possible action. For a strict read-only profile use the broader deny-first pattern in [Agents](../global/agents/README.md), including limits on MCP and external paths. To make the supervisor able to launch the new worker, extend its `permissions` in project config (specific `subagent` allowance for `domain-expert`, after the default deny). Inspect effective rules and test the new agent; ordinary permission merge order differs from policies. Same ID overrides/merges a global definition; use unique IDs unless an override is intended. Explicit model avoids premium inheritance.

## 4. Add a project skill

```bash
mkdir -p .opencode/skills/domain-rules
```

Create `.opencode/skills/domain-rules/SKILL.md`:

```markdown
---
name: domain-rules
description: Use when implementing or reviewing this project's domain constraints.
---

- Read docs/domain.md if it exists.
- Preserve the documented invariants and test boundary cases.
- Ask the owner about missing or ambiguous domain requirements.
```

Call `@domain-rules` in a prompt, or have the model load by ID. Add supporting files inside the skill folder and instruct the agent to read them as needed. Same ID as a global skill overrides it under normal project discovery. Full instructions and custom source examples: [Skills](../global/skills/README.md).

## 5. Add a project MCP server

Merge a server object into the project's `mcp.servers` map. Use the complete object; a project definition with the same name replaces the whole lower-priority server object. Keep it disabled until the package or URL, scopes, secrets and data policy are reviewed. See [MCP Examples](../examples/mcp/README.md) for safe local and remote snippets, authentication, and permissions. Never put actual API keys in the project config.

## 6. Add a project command

Create `.opencode/commands/check-contract.md`:

```markdown
---
description: Review the project's public contract for a requested change
agent: supervisor
subagent: false
---

Review $ARGUMENTS against the documented public interface. Request the reviewer subagent.
Report affected contracts and missing tests without editing any implementation.
```

Use `/check-contract <scope>` within the project. It is a prompt, not a native guaranteed pipeline. See [Commands](../global/commands/README.md).

## 7. Other project override examples

```json
{
  "$schema": "https://opencode.ai/config.json",
  "instructions": ["CONTRIBUTING.md", "docs/architecture.md"],
  "skills": ["./team-skills"],
  "watcher": {"ignore": ["generated/**"]},
  "tool_output": {"max_lines": 1500, "max_bytes": 45000},
  "references": {
    "shared-docs": {"path": "../shared-docs", "description": "Approved supporting documentation"}
  },
  "worktree": {"directory": "../worktrees"}
}
```

Illustrative only: add paths that exist and are authorized. Relative skill paths resolve from the active workspace, references are supporting context not a permission grant, and `worktree.directory` changes the parent for newly created worktrees, not automatic per-agent isolation. Consult [configuration reference](https://opencode.ai/docs/config/). Global and managed settings may restrict these additions.

## 8. Version-control and local secrets

Commit project instructions, agent/skill/command definitions, and safe configuration. Inspect `git diff --cached` before committing. Keep keys, auth files, session logs, `.workspace-backups/`, test secrets and private `.env` files out of the project Git history. If a token was committed, rotate/revoke it; adding `.gitignore` later does not remove history. The root workspace `.gitignore` is an example, not automatically installed in your project to avoid replacing existing rules.

## 9. Verify behavior

1. Start a new OpenCode session in the project; review global and project config paths.
2. Verify `/models`, check the right agent, and invoke `/project-check`.
3. Try a read-only `/team-plan` or a custom command; check the real child agent/model before meaningful tasks.
4. Confirm disabled MCPs stay disconnected (`opencode mcp list`), provider/account choices are open subject to managed policy, and selected model routes match your intent.
5. Run a small change from a clean branch, inspect actual diff and test exits, then explicitly approve or reject.

The project scaffold stays stack-neutral. See [complete practical workflow](../docs/project-walkthrough.md) and [scope rules](../docs/scope-and-customization.md).

## Existing projects: upgrade and model overrides

Use the [upgrade guide](../docs/upgrade-and-validation.md) rather than reinitializing over your customized project. From the workspace checkout run `python3 scripts/workspace.py --project /path/to/project preflight` and `python3 scripts/workspace.py --project /path/to/project models`. The latter reports JSON sources, not actual session identity; prior session selections or Markdown/managed config may differ. To explicitly switch a project role use `--project /path/to/project set-model ROLE PROVIDER/MODEL --dry-run` then omit dry-run. To inherit again use `unset-model ROLE`. Custom role must be defined and supervisor permission granted separately. Project route changes never edit the global policy. Existing projects inherit the global wildcard allows, which take precedence over project routing denies. No project-specific allowlist or reinitialization is required. Review [script details](../scripts/README.md) and [scope](../docs/scope-and-customization.md).

## Workspace Manager

Use `python3 scripts/workspace.py --project /path/to/project interactive` for scoped configuration, custom agents, skills, MCP, commands and profiles without replacing global configuration. See the [manager guide](../docs/workspace-manager.md).
