---
description: "Plan a change without implementing"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Use the team-delivery preflight and sequential handoff rules (for read-only workflows, apply only relevant stages).

Read the request and repository instructions. Delegate architecture analysis to architect; request missing requirements only if important. Provide a scoped plan, dependencies, acceptance criteria, test commands, risks and questions. Do not launch writers or modify files.

Confirm the intended project and applicable baseline; no dependent worker starts until the predecessor has actually completed. Use the same task-wide repair budget across test and review blockers. Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
