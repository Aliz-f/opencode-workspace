# Agent definitions

An agent is a **named behavior + model preference + tool permissions**, not a model or a separate OS sandbox. OpenCode V2 loads definitions from Markdown or the `agents` map in config. The workspace uses Markdown for role prompts, descriptions and role-specific permissions, and `global/opencode.json` for centralized model routing. No `model` is repeated in these global Markdown files; their IDs match the JSON entries. This is by design, not model inheritance.

## Team and responsibilities

| ID | Mode | Responsibility | Allowed write scope (task contract) | Steps per model turn |
|---|---|---|---|---:|
| `supervisor` | primary | Coordinate, delegate, synthesize evidence, human gates | None | 24 |
| `architect` | subagent | Implementation plan, tradeoffs, boundaries | None | 12 |
| `developer` | subagent | Minimal implementation/refactor | Assigned code files only; edit asks | 18 |
| `debugger` | subagent | Reproduce and repair | Assigned fix files only; edit asks | 16 |
| `tester` | subagent | Independent tests, real check output | Assigned test files only; edit asks | 18 |
| `reviewer` | subagent | Independent diff/evidence review | None | 14 |
| `security` | subagent | Defensive security/privacy analysis | None | 14 |
| `documenter` | subagent | Update docs and examples | Assigned documentation only; edit asks | 12 |

Scope is an instruction unless an actual permission rule restricts the specific paths. Tech-neutral templates do not assume `src/` or `tests/` exists. The read-only roles begin with a deny-all rule, then allow reads/search/skills/questions and asks for limited Git inspection and external path access; this also denies unknown MCP and plugin tool actions by default. Write-capable roles inherit ask-first permissions; they cannot spawn children. Supervisor explicitly allows each listed worker, not arbitrary built-ins. Built-in and hidden agents have explicit free-worker routes in the global JSON to reduce unintended inheritance. This doesn't guarantee all internal model calls or future built-ins use our template; inspect actual usage.

## Where agents live

| Scope | Definition file | Model/other field override |
|---|---|---|
| Global | `~/.config/opencode/agents/my-agent.md` | `~/.config/opencode/opencode.json` under `agents.my-agent` |
| Project | `<repo>/.opencode/agents/my-agent.md` | `<repo>/opencode.json` under `agents.my-agent` |
| System (managed) | `/etc/opencode/agents/` on Linux | `/etc/opencode/opencode.json(c)` |

The repository `global/agents/` is the template source. Copy individual files or use the installer, not these READMEs. OpenCode derives agent ID from path (`agents/team/research.md` gives `team/research`), or from explicit YAML `name`. Merge entries under that same ID. Later scalar fields replace, request maps merge, permissions append. Keep routing in one place. A project can override only a model without copying a role prompt. This is separate from changing the session-selected primary model.

## Add a reusable agent

Create a file in either location. Example of a read-only research agent (replace model with a currently verified free one):

```markdown
---
description: Inspect local repository design and report evidence
mode: subagent
model: opencode/big-pickle
steps: 10
permissions:
  - action: "*"
    resource: "*"
    effect: deny
  - action: read
    resource: "*"
    effect: allow
  - action: glob
    resource: "*"
    effect: allow
  - action: grep
    resource: "*"
    effect: allow
  - action: skill
    resource: "*"
    effect: allow
---

Inspect the approved scope and report relevant file references, assumptions,
risks, and unresolved questions. Do not edit files or delegate.
```

Save as `research.md` to make ID `research`. For global integration, add an explicit model to `agents.research.model` in global JSON instead of repeating it in frontmatter. To let the supervisor launch it, add the following rule **after** the `subagent` deny in supervisor's role rules, or use `agents.supervisor.permissions` in the relevant config and verify effective ordering:

```json
{
  "agents": {
    "supervisor": {
      "permissions": [
        {"action": "subagent", "resource": "research", "effect": "allow"}
      ]
    }
  }
}
```

If adding a role, the helper's managed `ROLES` tuple, profile handling, and offline tests should also be updated if it must follow `set-model all` and profile changes. Otherwise give it a fixed verified free model and maintain it explicitly. An unconfigured subagent inherits the parent model, which may be subscription-backed. Built-ins can be customized by matching their IDs; `disabled: true` removes an agent at that config load point. Never disable a required built-in blindly.

## Agent fields

| Field | Role |
|---|---|
| `description` | Helps the parent select the right agent; keep concise and unique. |
| `mode` | `primary`, `subagent`, `all`. A child runs in a fresh background session. |
| `model` | `provider/model` optionally `#variant` where supported; no guessed IDs. |
| `steps` | Positive max model steps for a user input. On final step tool use stops; new input resets allowance. Not a monetary, token or global retry cap. |
| `permissions` | Ordered `action`, `resource`, `effect` entries. |
| Markdown body | System prompt (`system` in JSON); nonempty body replaces the provider base prompt, but project and other instructions are still included. |
| `request`, `hidden`, `color`, `disabled` | Optional request overrides, visibility, display and loading settings; use the current schema. |

Example project model override:

```json
{"agents": {"developer": {"model": "opencode/big-pickle"}}}
```

Example narrow path restriction for one specific project's tester (adapt actual path):

```json
{
  "agents": {
    "tester": {
      "permissions": [
        {"action": "edit", "resource": "*", "effect": "deny"},
        {"action": "edit", "resource": "tests/*", "effect": "ask"}
      ]
    }
  }
}
```

Note: built-in shell commands can edit files even when direct edit is denied, and a plugin can have its own behavior. This is not OS sandboxing. Disable shell entirely for a strict read-only agent; the shipped read-only roles offer a few Git inspection patterns with approval for convenience. Treat a repo's Git config/extensions as potentially executable. For protected code use a read-only mount/isolated worktree with no secrets and constrained network.

## Collaboration and debugging

Subagents run asynchronously. An idle report can arrive multiple times as the child receives more work. Wait for the required stage; ask for concrete evidence and task ID, not just status. Sequential writes avoid merge collisions. For each task hand off purpose, baseline commit, file boundaries, required checks and a report format; do not dump the full premium conversation into every child. Model-specific tool reliability matters; a free model that cannot call the subagent tool or execute tests is not a suitable supervisor/worker for that task. Test actual delegation in a disposable repository.

| Symptom | Action |
|---|---|
| Agent not visible | Confirm `mode`, path/ID, YAML frontmatter, and effective policy; select visible primary agent or request child by ID. |
| Wrong model | Check exact ID, explicit worker `agents.<id>.model`, project override, command model, and active session selection. Start new session. |
| No child report | Inspect child session/status; don't start overlapping writers or treat a launch as success. |
| Permission denial | Determine policy versus agent permissions; ask owner about a scoped change. No bypass or broad allow. |
| Step cap reached | Split task, report BLOCKED, and continue only with explicit user input. |

Source: [Agents](https://opencode.ai/docs/agents/), [Permissions](https://opencode.ai/docs/permissions/), [Policies](https://opencode.ai/docs/policies/). See [workflows](../../workflows/README.md).

### Observed handoff rules and evidence
Supervisor tracks actual completion, not just session launch. Debugger must finish before Tester retests; after blocking review findings, repair and independently retest/re-review under the same budget. Reviewer and Supervisor retain their restricted shell rules: inspection and child-reported evidence are not independent shell execution. Ask the owner for a deterministic gate or trusted CI when independent execution is required. Every project-specific child should have an explicit verified free model if the parent uses a subscription model; add an explicit supervisor allow rule for its ID only when intended. See [upgrade and validation](../../docs/upgrade-and-validation.md).

For corresponding scoped CLI commands, dry-runs and backups, see the [Workspace Manager guide](../../docs/workspace-manager.md).
