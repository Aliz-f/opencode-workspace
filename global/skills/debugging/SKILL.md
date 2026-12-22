---
name: debugging
description: "Use when reproducing, diagnosing and correcting a software failure."
---

# Debugging

1. Record failure, exact command, input and expected vs actual output. Protect secrets in logs.
2. Confirm current revision and determine whether failure predates change. Reproduce minimally.
3. Form a hypothesis based on evidence; isolate the smallest failing component. Change one thing at a time.
4. Implement a minimal repair; do not manipulate expectations to hide a failure.
5. Add a regression test where possible. Rerun the originally failing test and related checks.
6. Report root cause, files, evidence, remaining uncertainty. If unavailable, state what would reproduce it.
