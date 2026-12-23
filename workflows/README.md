# Engineering workflows

This catalog explains the **native OpenCode slash commands** under [`global/commands/`](../global/commands/). They are reusable prompt workflows, coordinated by the primary supervisor with real subagent calls. They are intentionally technology-neutral: each project defines its own build/test/tool commands in `AGENTS.md` or repository instructions. No external orchestrator is required. The recipes do not guarantee execution order independently of the model, retry count, test success, paid routing, nor transactional rollback. Use the actual logs and deterministic checks below.

## Choose the right mechanism

| Workflow | Pattern | Agent writes? | Completion evidence |
|---|---|---|---|
| `/team-plan` | Planner / human decision | No | Scope, plan, acceptance, risk |
| `/team-feature` | Supervisor-worker; generator–critic | Yes | Patch + tests + review |
| `/team-fix` | Reproduce / evaluator–optimizer | Yes | Failing repro, repair, regression retest |
| `/team-test` | Independent verification | Tests only | Exact commands, exits, failures |
| `/team-review` | Independent critic | No | Severity-ranked findings and decision |
| `/team-refactor` | Baseline / preserve invariants | Yes | Before/after behavior, tests, diff |
| `/team-security` | Independent defensive assessment | No | Findings, evidence, limitations |
| `/team-docs` | Writer–reviewer | Docs only | Updated documentation, verified examples |
| `/team-explore` | Read-only discovery | No | Architecture, file references, unknowns |

## Standard task packet (copy into any command)

```text
Objective: [desired observable change]
Baseline: [branch/commit, status, relevant existing change]
In scope: [paths/components or precise task boundary]
Out of scope: [protected modules, secrets, unrelated behavior]
Acceptance:
- [observable behavior]
- [error/boundary behavior]
- [compatibility or non-functional constraint if relevant]
Verification commands: [from project AGENTS.md or owner; no guesses]
Constraints: [data privacy, dependencies, external access, cost]
Expected report: changed paths, exact commands and exits, failures,
review findings, status PASS / FAIL / BLOCKED.
```

Subagent context is separate. Give each child this packet plus only the relevant decisions, patches or failing log excerpt. Do not send the full conversation or secrets. The supervisor waits for a child's report before starting a dependent writer. On slow provider, check child status rather than launching a duplicate. Stop at unclear/stalled state.

## 1. Planning only (`/team-plan`)

Use before risky work, migrations, public-interface changes or ambiguous requests.

1. Supervisor reads instructions and clarifies scope.
2. Architect examines relevant code and returns plan, tradeoffs, dependencies, invariants and test strategy.
3. Supervisor validates assumptions and presents plan. No writer launched, no unapproved install.
4. Owner accepts/change scope, then choose `/team-feature` or `/team-refactor` with the approved plan. A plan is not implementation.

Example: `/team-plan Add request-id propagation while keeping the public response contract unchanged`.

## 2. Feature development (`/team-feature`)

```mermaid
flowchart TD
  A[Owner request] --> B[Supervisor + architect if needed]
  B --> C[Developer changes scoped code]
  C --> D[Tester adds independent tests and executes checks]
  D --> E{Actual evidence passed?}
  E -->|No: up to two repair rounds| F[Debugger receives failing evidence]
  F --> D
  E -->|Yes| G[Reviewer and security as applicable]
  G --> H{Blocking findings?}
  H -->|Yes| I[Owner or scoped correction then repeat checks]
  H -->|No| J[Supervisor final report]
  I --> J
  J --> K[Human verifies and merges if satisfied]
```

Steps:
- Define acceptance up front; inspect existing work and branch status. Choose a minimal design.
- Developer gets explicit allowed paths; ask before dependency or migration changes. Wait for a concrete diff summary.
- Tester receives observable requirements and actual patch; tests only assigned test scope. Execute targeted then agreed broader checks.
- A test failure creates a repair task with exact command/exit/failure details; don't ask tester to weaken tests. Max two repair rounds before BLOCKED unless owner approves more.
- Independent reviewer checks actual diff and evidence. Security review when touching authorization, secrets, boundaries or dependencies. Documenter records externally observable changes if needed.
- Supervisor reports remaining risks and status. Owner runs the agreed quality gate and reads diff before merge.

Example: `/team-feature Add an optional filter; preserve old behavior when omitted, reject invalid values, test both cases`.

## 3. Bug fixing (`/team-fix`)

Pattern: reproduce → isolate → fix → retest → review. Evidence is essential even if the answer appears obvious.

- Capture the real error, baseline, expected and actual output. If environment is unavailable, state that reproduction is BLOCKED.
- Assign debugger minimal repair; do not broaden scope into a refactor.
- Tester independently adds a regression case and reruns the original failing command plus relevant tests.
- If failure persists, another repair round is allowed only within the stated budget.
- Request reviewer; summarize root cause, files, results and remaining uncertainty.

Example: `/team-fix Invalid input causes a 500; reproduce, correct behavior and add a regression test` (actual program may not be HTTP; adapt the problem).

## 4. Testing only (`/team-test`)

Identify existing test tools. Ask tester to cover positive, edge, negative and regression behaviors with deterministic assertions, in test scope only. Report baseline, full/targeted commands, exit codes, failed cases and skipped checks. If application code needs change, stop and create `/team-fix` with evidence. A test agent cannot give itself production-edit scope.

## 5. Code review (`/team-review`)

Supervisor gives reviewer base commit or diff scope and acceptance criteria. Reviewer and optionally security perform read-only analysis. Return severity, file/line, reproducible rationale, proposed fix, test gaps, and `APPROVE` / `CHANGES REQUESTED` / `BLOCKED`. Do not modify code as part of read-only review, and do not treat approval as permission to merge. Use a separate fix request for corrections.

## 6. Refactoring (`/team-refactor`)

Architect defines observable invariants and rollback strategy. Tester establishes a baseline. If baseline is red, decide whether to fix first. Developer makes a scoped change with no new behavior. Tester reruns same baseline checks and adds edge coverage if necessary. Reviewer ensures contract and migration impact remain acceptable. Stop if desired feature changes would expand scope.

## 7. Defensive security (`/team-security`)

Establish authorized local scope and data boundaries. Security agent reviews trust models, authentication/authorization, validation, dependencies, logs, secret handling and privacy as applicable. Produce concrete findings and actionable remediation with confidence. No external exploit, network probing, credential access, or automatic changes. Owner chooses which remediation becomes a separate `/team-fix` or `/team-feature` task. This is not a certified audit or proof of compliance.

## 8. Documentation (`/team-docs`)

Documenter checks source interfaces, setup/config, and actual test evidence. Update only assigned docs; avoid invented feature claims or examples. Reviewer verifies instructions and consistency. Report commands executed and examples not tested.

## 9. Exploration (`/team-explore`)

Read-only: supervisor and architect inspect existing code to answer architecture, component interaction or code-navigation questions. Reviewer may validate a specific claim. Report file paths, decisions and unknowns. Do not change files or install dependencies. Especially useful before introducing a new model or unfamiliar project.

## Quality gate independent of agents

Use the project's own approved checks. From any directory, invoke the deterministic helper with real commands (replace examples with your repo's commands):

```bash
python3 /path/to/opencode-workspace/scripts/gate.py \
  --cwd /path/to/your/project \
  --check 'git diff --check' \
  --check 'python3 -m unittest discover -s tests'
```

The helper splits arguments with `shlex`, executes sequentially without shell parsing, stops on failures or timeout, and returns a nonzero process exit. Commands themselves are powerful, may write files or contact networks, and must be owner-approved. No invented commands; if using a different test stack choose its actual test command. Test exit success only covers those checks, not all requirements. Keep the output with your review notes. The CLI script does not automatically connect to OpenCode, approve, or merge; it is a verifiable manual gate. Run it from a trusted isolated checkout for unfamiliar code.

## Worktrees and parallel development (advanced)

Default: one task writer at a time in the same project. Parallelize read-only exploration/review when helpful, or disjoint tasks in separate Git worktrees. Native `subagent` doesn't imply automatic per-agent Git isolation. Use explicit worktrees and independent sessions, assigning a distinct owned branch and baseline per worker; no writer touches another's tree. Example with a clean repo and chosen branch names:

```bash
git status --short
git worktree add ../feature-a -b work/feature-a HEAD
git worktree add ../feature-b -b work/feature-b HEAD
git worktree list
```

Open OpenCode independently in each directory with the correct model/role and permissions. Review each actual diff and integrate manually; re-run tests on combined result. Worktrees share Git history, objects and possibly config; they are not a security sandbox. Do not automatically delete, reset, merge or push someone else's branch. Read [worktree docs](https://git-scm.com/docs/git-worktree/) and [OpenCode config](https://opencode.ai/docs/config/).

## Completion and failure mechanism

| State | Definition | Next action |
|---|---|---|
| READY | Goal, scope and model checked | Start a task |
| RUNNING | Child exists, actual work pending | Wait/observe; no duplicate writes |
| VALIDATING | Patch available, independent tests pending | Run actual tests |
| REPAIR | Failing evidence passed to debugger | Retry at most twice, then block |
| REVIEW | Checks passed, findings pending | Independent review |
| PASS | Required checks actually passed, blockers resolved | Human approval remains |
| FAIL | Essential check failed | Repair or reject |
| BLOCKED | No model, scope conflict, quota, denied access, missing evidence | Stop, inspect, ask human |

Quota fallback is manual and fail-narrow, not silently paid. Step budgets are per model turn, so only human oversight plus real workflow enforcement can enforce a run-wide maximum. For automated state machines implement and test a controller through V2's documented API only when required; do not confuse prompts with real state. See [profiles](../profiles/README.md) and [security](../docs/security-and-cost.md).

## Stage ledger and mandatory completion barriers

Use the agent/session's actual terminal report/idle completion as a prerequisite, not its launch result. Track `stage | session ID | dependency | state | baseline | owned paths`. If Debugger is still RUNNING, Tester must not start a dependent retest. Check the current worktree/loaded code before assuming a cached snapshot is stale; remediation needs evidence and approval. Count each repair dispatch against a task-wide budget, including review blockers; after correction repeat independent checks and review. If the final review has a known blocking finding, do not report PASS simply because tests passed.

An independent reviewer can inspect code without shell access by design; explicitly distinguish review based on agent-reported test evidence from independently executed checks. If independent execution is a required gate and evidence is missing, BLOCKED. Use the owner's deterministic [Quality Gate](../scripts/README.md#machine-readable-gate-evidence) or trusted CI for actual commands and structured exits. For a live smoke checklist and model comparison method see [upgrade and validation](../docs/upgrade-and-validation.md).

For corresponding scoped CLI commands, dry-runs and backups, see the [Workspace Manager guide](../docs/workspace-manager.md).
