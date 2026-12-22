---
description: "Defensively audit an authorized repository or scoped change"
agent: supervisor
subagent: false
---

Request: $ARGUMENTS

Use security-review skill. Confirm owned/authorized scope. Delegate security review to security, and reviewer if useful. No external scans or modifications. Report prioritized concrete findings, evidence, safe local test ideas, limitations and recommended remediation. Ask before starting a fix.

Follow project instructions and global constraints. Never infer that a child completed because it was launched. Stop on quota, missing evidence, unexpected changes, or policy blockers; no automatic paid fallback or merge.
