---
name: team-delivery
description: "Use for multi-agent feature delivery, fixes, refactors or coordinated review."
---

# Team Delivery

## Task packet
- Goal and user acceptance criteria.
- Base branch/commit or current working tree status; note existing uncommitted changes.
- Exact allowed paths or a concise scope; explicit exclusions and dependencies.
- Known project commands and test expectations; assumptions and approval needs.
- Maximum repair rounds and required output: changed files, commands, exit codes, findings, status.

## Stages
1. Inspect instructions, state and requirements. For high-risk or broad work, ask architect before implementation.
2. Delegate one scoped implementation, wait for its report; if using concurrent tasks, require disjoint owned paths/branches and human integration.
3. Ask tester to verify independently, including failure and edge cases. Keep test evidence separate from model confidence.
4. If checks fail, hand exact failing output to debugger and repeat the same checks, at most twice. Stop on quota or unknown access errors.
5. Request independent reviewer; include security for sensitive areas, documenter when behavior changes.
6. Supervisor synthesizes evidence and remaining risks. Never auto-merge. Ask owner to review `git diff` and quality-gate results.

## Status contract
PASS = agreed checks ran and passed, no unresolved blocker; FAIL = checks failed; BLOCKED = required evidence/access/decision missing. Never conflate an agent's confident answer with verified success.
