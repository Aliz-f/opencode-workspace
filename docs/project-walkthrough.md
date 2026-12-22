# Practical walkthrough: develop a project from zero

The workspace is stack-neutral. This walkthrough deliberately uses a tiny Python standard-library example so no external framework, package installation or database is required. Replace it with any real codebase and its actual commands. The expected feature is a bounded change with deterministic verification, not a claim that a particular cloud model has completed it.

## 1. Prepare and configure

Install V2 and the workspace global templates following the [main README](../README.md). Start with `free-opencode` or `local-ollama`; confirm the account, exact model and policy. Do not test premium routes unless intentionally using the hybrid profile. This example assumes Python 3.10+ and Git.

```bash
mkdir -p ~/dev/agent-playground
cd ~/dev/agent-playground
git init -b main
mkdir -p tests
```

Create `inventory.py`:

```python
def total(items):
    return sum(items)
```

Create `tests/test_inventory.py`:

```python
import unittest
from inventory import total


class InventoryTests(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([2, 3]), 5)

    def test_empty(self):
        self.assertEqual(total([]), 0)


if __name__ == "__main__":
    unittest.main()
```

Run baseline:

```bash
python3 -m unittest discover -s tests -v
git add inventory.py tests/test_inventory.py
git commit -m 'Create minimal inventory baseline'
```

If the first commit requires Git identity, configure your preferred identity; don't overwrite existing global settings. Add `.gitignore` for `__pycache__/`, `.workspace-backups/`, and actual local secrets as appropriate. Don't commit generated caches.

From your workspace clone:

```bash
python3 scripts/workspace.py init-project ~/dev/agent-playground
cd ~/dev/agent-playground
```

Replace project `AGENTS.md` placeholders. For this example state purpose: sum inventory counts; language: Python; no external dependencies; verification: `python3 -m unittest discover -s tests -v` and `git diff --check`; tests under `tests/`; implementation only in `inventory.py`; no web access, no external services. Commit the reviewed project config before starting agent work.

```bash
git add AGENTS.md opencode.json .opencode/
git commit -m 'Configure project-specific OpenCode instructions'
git switch -c feature/validate-counts
```

## 2. Explore and plan

```bash
opencode
```

Use `/models` to confirm free model, then `/project-check` and `/team-plan Add validation to total(counts) while preserving valid behavior`. Desired behavior:

- Accept a list of non-negative integers.
- `total([])` returns 0.
- Negative counts raise `ValueError`.
- Non-integers (including booleans) raise `TypeError`.
- Existing valid behavior remains unchanged.
- Only `inventory.py` and `tests/test_inventory.py` may change; no dependencies.

A plan should identify types/validation order, tests, and exact checks. Confirm the supervisor/architect session and model; no changes should be made during planning. Correct scope if it misunderstands.

## 3. Multi-agent implementation

Invoke:

```text
/team-feature Implement the approved non-negative integer validation for total(items). Preserve valid behavior including empty lists. Raise ValueError for negatives and TypeError for non-integers including booleans. Only inventory.py and tests/test_inventory.py are in scope. No dependencies or network. Run python3 -m unittest discover -s tests -v and git diff --check. Ask independent tester and reviewer. Stop after two repair rounds and report actual checks.
```

Watch the child sessions. Developer should implement a minimal change; tester should add independent assertions for boundary valid case, negative values, non-integers and bool; debugger only repairs real failures. Approve only specific needed edits and shell checks. Don't approve unrelated or suspicious changes. If a model cannot delegate, use a small verified model as worker and a capable approved supervisor, or manually issue tasks in independent sessions with the same scope. Do not silently run paid inference.

## 4. Quality gate and final review

In a terminal, from the workspace checkout or with its absolute path:

```bash
python3 /path/to/opencode-workspace/scripts/gate.py \
  --cwd ~/dev/agent-playground \
  --check 'python3 -m unittest discover -s tests -v' \
  --check 'git diff --check'
```

Check changes manually:

```bash
cd ~/dev/agent-playground
git status --short
git diff --stat
git diff -- inventory.py tests/test_inventory.py
```

Use `/team-review Review current branch against the acceptance criteria and independent test evidence. No edits.` Pass actual non-sensitive test evidence. If reviewer identifies a failure, `/team-fix` with evidence, rerun gate and review. A green check is not sufficient if tests missed bool, negative counts, or other requirements. Verify code manually. If it is BLOCKED by quota, do not switch paid automatically; stop or choose a newly verified profile deliberately. Keep scope intact.

## 5. Integrate manually

Only after successful deterministic checks and review, human owner decides:

```bash
git add inventory.py tests/test_inventory.py
git diff --cached --check
git diff --cached
git commit -m 'Validate inventory counts with regression tests'
git switch main
git merge --no-ff feature/validate-counts
python3 -m unittest discover -s tests -v
```

These are human-run commands on this disposable example after checking clean state. Do not merge on a real repo without your team's process or required reviews; no remote push is required. The repo itself does not automate merge. If checks fail after integration, investigate with your existing Git workflow rather than destructive reset.

## 6. Evaluate and scale

Record task ID, model/account/variant for each role, elapsed time, number of repair rounds, tests actually passed, review issues, and real provider usage/allowance. Compare three tasks using free, local, and (if explicitly authorized) hybrid supervisor. Measure success rate and effective effort rather than assuming savings from token prices. Local compact models may struggle with large codebases, tool calling, or long contexts; keep small task packets, use focused tests, and split complex work. Promote a different model only based on evidence. Test parallel worktrees only after serial development reliably passes.

This is a minimal reusable process for any stack: project-specific context and commands, common roles and workflows, clear model routing, actual evidence, and human decisions.
