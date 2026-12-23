# Upgrade and end-to-end validation

The workspace remains free-first and technology-neutral. This update addresses observed issues in a real multi-agent calculator exercise: a dependent retest was requested before its debugger had finished; a green suite missed an invalid input; reviewer shell access was intentionally denied; and model identity was reported by the child rather than independently verified. These are engineering workflow gaps, not reasons to install another harness.

## 1. Upgrade an already installed workspace

Finish active tasks and close OpenCode clients before replacing runtime definitions. From your existing workspace checkout:

```bash
git status --short
git pull --ff-only
python3 -m unittest discover -s tests -v
python3 scripts/workspace.py open-providers --acknowledge-billing --dry-run
# Review the preview first, then apply:
python3 scripts/workspace.py open-providers --acknowledge-billing
```

This targeted migration is sufficient for the provider-access update. It backs up and changes only the three global routing policy actions, retaining existing model assignments, account/provider settings, MCP and security rules. Projects inherit the global allows without touching their files. JSONC or competing config files require a manual merge; managed policies can override these allows. All providers become eligible, including paid accounts; verify billing before use.

For other agent/skill/template upgrades only, preview separately:

```bash
python3 scripts/workspace.py install-global --keep-config --replace --dry-run
```

Review **every** create/replace path. If you have customized a listed agent, skill, command or global AGENTS.md, manually merge that file rather than blindly overwriting it. If the preview is acceptable:

```bash
python3 scripts/workspace.py install-global --keep-config --replace
```

`--keep-config` requires an existing main global JSON/JSONC file and excludes the template main config from the operation. Your existing models, MCP servers, provider settings and policies in the main config are not replaced. Other existing matching template paths may be replaced; changed files are backed up under the printed `.workspace-backups` directory. Extra custom files are left untouched. If your old config contains multiple competing JSON/JSONC files, this option leaves that problem alone; reconcile them manually. Use the same `--config-dir` option before the subcommand if your configuration path is nonstandard.

Optional: refresh only the two shipped project extension templates. Do not copy the default project config over your personal model overrides or replace your project instructions:

```bash
PROJECT="$HOME/aliz_projects/opencode-test"
python3 scripts/workspace.py init-project "$PROJECT" --keep-project-files --replace --dry-run
python3 scripts/workspace.py init-project "$PROJECT" --keep-project-files --replace
```

Use the actual project path on your machine. `--keep-project-files` excludes root `AGENTS.md` and `opencode.json`, and does not change nested config. It refreshes shipped extension templates, including the `project-check` command, `project-context` skill and layout guides; custom versions at those exact paths still need manual merge if you want to keep them. If you use Git, exclude `.workspace-backups/` and check `git status` before committing. A new project still needs the ordinary `init-project` command.

Complete active sessions before restarting the shared service:

```bash
opencode --version
opencode debug paths config
opencode service restart
```

Start a **fresh** session in the specific project. Existing sessions can retain their previously selected model. If using a standalone server instead of the shared service, close it and start a fresh standalone instance.

## 2. Establish the project boundary and baseline

From the workspace checkout:

```bash
python3 scripts/workspace.py --project "$PROJECT" preflight
python3 scripts/workspace.py --project "$PROJECT" models
```

Preflight is a read-only owner-side scope check. It rejects Home, filesystem root, a Git subdirectory instead of the repository root, and unknown Git state. It reports whether Git has a commit, whether the working tree is dirty, and the number of unfilled AGENTS.md fields. It prints no file names from the Git status; inspect the real status yourself. Dirty or unborn repositories and missing/TODO instructions can be legitimate, so they are reported rather than silently modified. Establish the task baseline and complete instructions before important development.

For a deliberately non-Git disposable exercise, pass `preflight --allow-no-git`. This is not a Git initialization, permission change, security sandbox, or complete readiness certification. Supply a short non-sensitive result to OpenCode when shell permissions prevent the supervisor from checking the root. For real projects prefer Git, a reviewed baseline commit, and intentional ignore rules.

## 3. Manage one project's model routes

```bash
python3 scripts/workspace.py --project "$PROJECT" set-model developer opencode/mimo-v2.6-flash-free --dry-run
python3 scripts/workspace.py --project "$PROJECT" set-model developer opencode/mimo-v2.6-flash-free
python3 scripts/workspace.py --project "$PROJECT" models
python3 scripts/workspace.py --project "$PROJECT" unset-model developer --dry-run
```

The example is the model used in the original exercise, not a guarantee of current availability, price or performance. Confirm the ID in `opencode models` / `/models`. See [scripts](../scripts/README.md) for all modes and limitations. Model listing is a static JSON preview with source paths, not runtime metadata or a price check. A custom Markdown agent must still receive an explicit JSON or Markdown model and be explicitly allowed by the supervisor's subagent rules; check its actual child session. No worker should inherit a subscription model accidentally.

## 4. Validate the recommended workflow in a free session

Start from the project root (not your Home directory) with a verified signed-out free model:

```bash
cd "$PROJECT"
opencode
```

Try the following prompts in separate fresh runs as appropriate; no paid routes are needed.

1. `/project-check Confirm project scope, baseline and mandatory verification commands. Do not edit files.`
2. `/team-plan Add one small feature to this existing project; include negative and boundary behavior and the regression test strategy.`
3. `/team-feature Implement the approved feature. Before every dependent stage, wait for the prior session's terminal completion. Keep a task ledger with child IDs and scope. No commit/push. Require exact test commands/exits and independent review.`
4. Choose a deliberately failing regression in a disposable branch/fixture, ask `/team-fix` to reproduce first and use a single bounded repair. Ensure Tester starts only after Debugger finishes. Do not deliberately introduce failing code into valuable work.
5. Check Reviewer's findings against actual behavior; reproduce uncertain assertions with Tester or Debugger. If a blocking issue is identified after tests pass, it must re-enter the remaining repair budget, be retested and re-reviewed.
6. Verify model identity in the actual child session's model display/metadata; if unavailable, label the result as self-report only. Verify each relevant source path and Git diff manually.

A prompt workflow is not a deterministic scheduler: the test passes only if the expected handoffs actually occurred in the observed run. Report any overlap or violation; do not assume the new prompt guarantees it.

## 5. Run deterministic final checks

Use the approved commands from your project's AGENTS.md. From the workspace checkout, for the calculator only:

```bash
python3 scripts/gate.py --cwd "$PROJECT" \
  --check "python -m pytest -q" \
  --report "$HOME/opencode-calculator-$(date +%Y%m%d-%H%M%S).json"
```

If Git and other checks are applicable, add each approved check as a separate `--check`, for example `--check "git diff --check"` before tests. The JSON file must be a **new** path in an existing directory. It records argv, checked cwd, statuses, exit codes, durations and timestamps, including checks skipped after failure. The terminal shows real tool output. Report does not contain captured stdout/stderr, does not verify the exact Git tree or code coverage, and commands can run arbitrary project code. Use trusted code, keep evidence private, record your separately reviewed Git baseline, and do not put credentials in command strings. If one mandatory check is blocked/fails, fix or report that decision. A gate PASS is not a semantic code review or merge authorization.

## 6. Optional: use your subscription supervisor in just one project

Only after a successful free run, follow [Hybrid profile with free global default](../profiles/README.md#hybrid-with-a-free-global-default-recommended). All providers and integrations are already globally permitted; this optional profile resets all managed global model *assignments* to free; set the verified OpenAI supervisor ID in one project after subscription OAuth sign-in. It is not a role-level billing firewall. Before sending project code, verify the specific OpenAI sign-in account is the intended subscription, not API billing, and explicit free model routes for every worker. Record actual child models, account and observed usage. Then restore the free project model if desired; provider access remains open.

## 7. Optional matrix for ongoing evaluation

Use the same pinned fixture/baseline in separate clean branches or disposable copies; compare at least three repeats if quota permits. Do not compare responses from differently modified code, or choose a model only because of a self-reported model name. Avoid spending paid usage on benchmarking unless explicitly approved.

| Role | Test | Record |
|---|---|---|
| Architect | Plan a bounded change with tricky public contract | Correct assumptions, interfaces, edge cases, useful plan, latency |
| Developer | Implement same ticket with hidden/independent acceptance tests | Pass rate, unrelated edits, tool errors, latency |
| Debugger | Diagnose a seeded reproducible failure | Correct cause, minimal patch, regression result, latency |
| Tester | Write tests against a fixed implementation including a seeded defect | Defects caught, false positives, test quality, exit codes |
| Reviewer | Review a pinned diff with known issue(s) | True/false findings, severity fit, unsupported claims |
| Supervisor | Run feature/fix scenario with one failing check | Actual dependency order, bounded repair count, status accuracy, usage |

For each run record date, OpenCode client/server version, actual model ID/variant/provider, role, task and baseline, checks and exit codes, result, latency and quota/errors. Timing depends on context, provider queue and hardware; do not infer model quality from tokens/sec alone. Free catalog changes are expected. Model benchmarking is manual and opt-in; no live calls are made by this workspace's offline tests.

## Rollback

Finish active sessions. Restore only affected backed-up files after comparing them with current customizations; don't overwrite new user changes. Restart/fresh session. To restore free default assignments, apply the free profile deliberately (it resets managed global routes; record custom choices first) and remove or restore any project paid overrides. This does not disable providers; use separate deliberate global/managed deny rules or disconnect accounts if blocking is needed. A later profile or migration will replace custom user-level routing rules. Confirm the live model catalog and account state before sending another prompt. No automatic push, merge, or account change occurs.

## Workspace Manager upgrade

After pulling, the grouped CLI is available immediately; no template replacement is required for it. Run the tests and `python3 scripts/workspace.py --global doctor`. See the [manager guide](workspace-manager.md) for all operations and recovery.

## Add the full project layout without replacing settings

From the checkout run `python3 scripts/workspace.py init-project "$PROJECT" --layout-only --dry-run` and repeat without dry-run. It adds only missing markers and guides, not active definitions or config values. Existing JSON/JSONC, AGENTS.md, prompts, and customized guides are preserved. See [project layout](../project/README.md#complete-project-layout).
