---
description: "Independently review existing changes"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Read current change scope, baseline and acceptance criteria. Request reviewer to inspect actual diff and tests; request security if relevant. No code writers. Summarize findings in severity order, evidence, missing tests, and APPROVE/CHANGES REQUESTED/BLOCKED; no merge.

Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
