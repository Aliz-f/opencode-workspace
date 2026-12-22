---
description: "Create and execute scoped independent tests"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Use the team-delivery preflight and sequential handoff rules (for read-only workflows, apply only relevant stages).

Use verification skill. Identify the test framework and baseline from repository. Delegate test scope to tester and wait for evidence. Do not change production code. If failure reveals a code defect, report it and ask before starting a fix workflow. Return test cases, commands, exits, coverage gaps and status.

Confirm the intended project and applicable baseline; no dependent worker starts until the predecessor has actually completed. Use the same task-wide repair budget across test and review blockers. Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
