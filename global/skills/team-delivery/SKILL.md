---
name: team-delivery
description: "Use for multi-agent feature delivery, fixes, refactors or coordinated review."
---

# Team Delivery

## Preflight
- Confirm specific project root; never scan Home, root or unrelated projects to infer intent. Ask the owner for a specific target when unclear.
- Identify Git HEAD/worktree/status, existing edits and instructions. A non-Git project needs explicit owner acceptance for writes. If permissions prevent inspection, request owner-provided evidence.
- Discover actual project checks; agree required versus optional checks and acceptance criteria. Confirm configured model routes; actual session metadata is stronger evidence than model self-report.

## Task packet
- Goal and user acceptance criteria.
- Project root, base branch/commit or current working tree status; note existing uncommitted changes.
- Exact allowed paths or a concise scope; explicit exclusions and dependencies.
- Approved project commands and test expectations; assumptions and approval needs.
- Remaining repair rounds and required output: changed files, commands, exit codes, findings, status.

## Sequential stage gates
1. Inspect task scope. For high-risk or broad work, ask architect before implementation; wait for actual completion.
2. Delegate one scoped implementation and record its session ID; RUNNING until the child completes/is idle with a terminal report. Never start a dependent worker on a spawn acknowledgment. If state is unknown, wait or BLOCKED.
3. Verify current patch/baseline, then delegate independent Tester. Wait for its completion. Review test commands, exits, coverage gaps and source state.
4. On failure dispatch one Debugger with exact evidence; count the dispatch against the two-round task-wide repair budget. Wait for Debugger terminal completion, inspect source/diff, then request Tester rerun (never launch both at once). Reproduce or distinguish hypotheses; do not speculate about stale snapshots/caches or delete them without evidence and approval.
5. After passing agreed checks request Reviewer; security for risk and documenter when needed. A review blocker requires a bounded repair, independent retest and new review using the same repair budget. Stop for owner approval when exhausted; stop on provider quota or unknown access. Never silently change policy/model.
6. Supervisor synthesizes evidence and remaining risks; owner runs independent Quality Gate/CI if required. Never auto-merge.

Only independent read-only work may overlap; concurrent writing requires explicitly approved separate worktrees and integration checks. Keep a ledger: stage, session ID, state, dependency, checked baseline, changed paths.

## Status contract
PASS = agreed mandatory checks ran and passed, no unresolved blocking finding; FAIL = required check or blocking review finding is negative; BLOCKED = required evidence/access/decision missing. Preserve known failures even if later progress is blocked. State code review and test execution separately: code inspection, agent-reported commands and independently verified tool/CI output are different evidence levels. If independent execution is required but denied, BLOCKED. Never treat a confident agent claim as verified success.
