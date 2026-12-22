---
description: "Refactor while preserving externally observable behavior"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Use the team-delivery preflight and sequential handoff rules (for read-only workflows, apply only relevant stages).

Ask architect to identify invariants, scope and rollback strategy. Ask tester to establish baseline. After passing baseline, delegate minimal refactor to developer; wait. Retest behavior independently; debugger may fix regressions up to two rounds. Ask reviewer to verify behavior preservation. No new features without permission.

Confirm the intended project and applicable baseline; no dependent worker starts until the predecessor has actually completed. Use the same task-wide repair budget across test and review blockers. Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
