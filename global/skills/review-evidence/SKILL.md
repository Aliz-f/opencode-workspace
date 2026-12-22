---
name: review-evidence
description: "Use for independent code review and final acceptance decisions."
---

# Review Evidence

Review requirements against an actual diff and tests. Check correctness, failure modes, state consistency, compatibility, readability, maintainability, and operational impact. Look for issues not covered by tests. List findings by severity with path and line, evidence, impact and fix suggestion. Distinguish verified and suspected issues. Record which checks actually ran and which did not. Avoid cosmetic churn. Conclude APPROVE, CHANGES REQUESTED or BLOCKED. No code change from this skill alone.

Reproduce concrete runtime claims where permission allows; otherwise label the proposed mechanism as suspected and request exact reproduction. Report code inspection separately from execution. If required independent execution cannot occur, return BLOCKED; do not turn missing evidence into approval. A blocking finding must remain visible and be retested after any fix.
