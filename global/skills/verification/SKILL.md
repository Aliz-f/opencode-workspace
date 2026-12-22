---
name: verification
description: "Use when designing tests, validating changes, or collecting evidence for acceptance."
---

# Verification

- Discover the project's own instructions and test tooling. Never guess a framework.
- Record baseline and scoped acceptance criteria. Include normal, edge, negative, and regression cases as appropriate.
- Prefer independent behavioral assertions. Avoid brittle implementation details, nondeterminism, and disabling failing tests.
- Run agreed checks with real exit codes; log commands, counts if available, failures and environmental blockers.
- For failures, copy a short non-sensitive excerpt. For skipped checks, say NOT RUN and why. Re-run after repairs.
- A green subset does not prove a full suite or deployment. A review claim is not a test result.
