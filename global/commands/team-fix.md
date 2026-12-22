---
description: "Reproduce, repair and regression-test a bug"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Use debugging and team-delivery skills. Ask tester or debugger to reproduce with exact steps; if root cause is unclear ask architect only for analysis. Delegate minimal repair to debugger, then independent regression test and retest to tester. Limit repair to two rounds. Request reviewer for changed code and summarize root cause, evidence and status.

Confirm the intended project and applicable baseline; no dependent worker starts until the predecessor has actually completed. Use the same task-wide repair budget across test and review blockers. Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
