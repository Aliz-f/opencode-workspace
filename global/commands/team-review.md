---
description: "Independently review existing changes"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Use the team-delivery preflight and sequential handoff rules (for read-only workflows, apply only relevant stages).

Read current change scope, baseline and acceptance criteria. Request reviewer to inspect actual diff and tests; request security if relevant. No code writers. Summarize findings in severity order, evidence, missing tests, and APPROVE/CHANGES REQUESTED/BLOCKED; no merge.

Confirm the intended project and applicable baseline; no dependent worker starts until the predecessor has actually completed. Use the same task-wide repair budget across test and review blockers. Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
