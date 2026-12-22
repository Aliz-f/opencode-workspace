---
description: "Refactor while preserving externally observable behavior"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Ask architect to identify invariants, scope and rollback strategy. Ask tester to establish baseline. After passing baseline, delegate minimal refactor to developer; wait. Retest behavior independently; debugger may fix regressions up to two rounds. Ask reviewer to verify behavior preservation. No new features without permission.

Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
