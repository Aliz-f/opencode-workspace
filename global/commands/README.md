# Commands: reusable workflow entry points

Commands turn a prompt template into a slash command. They reduce repetitive context and give the team consistent workflows. They are **not a deterministic workflow DSL**: the model must still follow the listed stages and tool permissions. Use deterministic external checks for final quality gates.

## Available global commands

| Command | Example |
|---|---|
| `/team-plan` | `/team-plan Introduce a versioned API without breaking clients` |
| `/team-feature` | `/team-feature Implement pagination with limit validation and tests` |
| `/team-fix` | `/team-fix Fix the failing regression test described in issue #12` |
| `/team-test` | `/team-test Add coverage for invalid inputs and the approved full suite` |
| `/team-review` | `/team-review Review current branch against main, no edits` |
| `/team-refactor` | `/team-refactor Decouple this module without changing public behavior` |
| `/team-security` | `/team-security Review authorization and secret handling in the current repository` |
| `/team-docs` | `/team-docs Update installation and API examples against actual behavior` |
| `/team-explore` | `/team-explore Explain how the request flows through this repository` |

All commands select the primary `supervisor`, `subagent: false`, and omit the model so the supervisor's centrally assigned configuration controls the run. In `hybrid-plus` these commands can consume subscription allowance; use the free or local profile for routine work. To bypass the team for a single free session, explicitly select an appropriate primary agent and free model using `/models`; the commands still deliberately select supervisor if used. Do not assume changing a primary agent automatically changes the current session model.

## Define a global command

Create `~/.config/opencode/commands/inspect-change.md` (or create it in `global/commands/` and install):

```markdown
---
description: Inspect a requested change without implementation
agent: supervisor
subagent: false
---

Analyze $ARGUMENTS. Delegate a read-only review to reviewer. Return concrete
findings, acceptance gaps and required checks. Do not edit or merge.
```

Call `/inspect-change validate error handling`. `$ARGUMENTS` is the entire argument text. `$1`, `$2`, etc. select positional arguments. Quoted values may be grouped. For configuration-file form use `commands.inspect-change` with a `template` property; in Markdown the body is the template, do not put `template` in frontmatter. File path determines ID; nested paths prefix IDs. Avoid naming a command `README.md` in an installed discovery directory.

## Define or override a project command

Create `<repo>/.opencode/commands/inspect-change.md` using that same pattern, with project-specific acceptance criteria. The project command with the same ID replaces the global command. Use unique IDs if you want both. A different project can use the same installed global commands and completely different stack; no hardcoded test command is necessary.

## Agent/model precedence and commands in background

A command's explicit `model` wins, otherwise its selected agent's configured model wins, otherwise the currently active model. With `subagent: true`, the command runs in a background child; the parent stays available and receives a report. A background command's role, model, and permissions need verification; don't put a paid model in a shared prompt or rely on inherited model for a free worker. This workspace uses foreground supervisor entry points and actual background child agents for delegation.

OpenCode V2 allows shell output interpolation in command templates. This repository deliberately does not use it, because interpolation executes before the resulting prompt and can expose credentials or unsafe commands. Never interpolate untrusted `$ARGUMENTS` into a shell block. Prefer ordinary prompts and ask-first shell permissions. Use `scripts/gate.py` for developer-controlled, explicitly chosen real checks.

## Add a new workflow safely

1. Write a new command in `global/commands/` for general workflows or in project `.opencode/commands/` for domain-specific ones.
2. Define input requirements, agent role(s), handoffs and completion criteria. Use a skill for reusable process details.
3. Select `agent: supervisor` and keep model unset unless you have an intentional, verified route.
4. Specify no concurrency for overlapping writes, maximum repair attempts, confirmed test commands, privacy and approval gates.
5. Test a read-only request first from a disposable repository. Then test a small implementation and a deliberate test failure; verify status/effective child models.
6. Document how to use it in [workflows](../../workflows/README.md). Never automatically merge, push or release.

Reference: [OpenCode Commands V2](https://opencode.ai/docs/commands/), [Agents](https://opencode.ai/docs/agents/).

For corresponding scoped CLI commands, dry-runs and backups, see the [Workspace Manager guide](../../docs/workspace-manager.md).
