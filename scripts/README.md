# Local tooling

The scripts are plain Python 3.10+ and intentionally avoid SDKs, model requests, API keys, and shell-command evaluation in the installation path. `workspace.py` and `gate.py` require only the standard library. `validate.py` requires [requirements-dev.txt](../requirements-dev.txt) and an official matching schema. Run from the workspace checkout or use an absolute file path.

## `workspace.py`: installation and routing

```bash
python3 scripts/workspace.py --help
python3 scripts/workspace.py install-global --dry-run
python3 scripts/workspace.py install-global
python3 scripts/workspace.py init-project /path/to/existing/project --dry-run
python3 scripts/workspace.py init-project /path/to/existing/project
python3 scripts/workspace.py models
python3 scripts/workspace.py set-model developer opencode/big-pickle
python3 scripts/workspace.py profile free-opencode
```

Global options go **before** the subcommand:

| Option | Meaning |
|---|---|
| `--config-dir PATH` | Override the installed global directory for tests or other setup; check `opencode debug paths config`. |
| `--source` | For `models`, `set-model`, `profile`, `open-providers`, read or modify tracked `global/opencode.json` instead of installed JSON. Installation still copies from source. |
| `install-global/init-project --dry-run` | Preflight, print actions, no writes. |
| `install-global/init-project --replace` | Deliberately back up and replace differing template files, not a deep merge. |
| `set-model ROLE ID` | `all`, `default`, `supervisor`, named worker or managed built-in; role model updates are explicit. |
| `profile NAME` | Reset managed model IDs and open the three provider/integration policy actions. |
| `open-providers` | Migrate only the three global routing policy actions to wildcard allow; preserve all other settings. |
| `--acknowledge-billing` | Required on open-providers, hybrid/verified-cloud and nonlocal/non-OpenCode model switch; confirms the operator checked account risk. It does not configure billing. |

`--source` creates private ignored `.workspace-backups` inside `global/`. For live config updates, use installed target and integrate/review safe source changes if needed. The validator/test suite intentionally expects the checked-in source default to remain free; for a different source template update tests/contracts consciously or restore the signed-out free profile before committing.

Script safety: preflight all tracked destination collisions, reject destination symlinks, reject competing JSONC, skip explanatory READMEs/examples/backups, preserve identical files, backup every replaced file, atomic replacement per file. A multi-file install is not an all-or-nothing transaction after preflight; a filesystem error can partially install. It doesn't remove obsolete files, merge user configs automatically, or inspect external managed/ancestor config. It does not manage OpenCode's auth store or change Git state. Backups may be sensitive; keep them private and restore individually. When you need custom routing not supported by this helper, edit actual JSON and verify scope/policy manually.

## `gate.py`: deterministic checks

```bash
python3 scripts/gate.py --cwd /path/to/project \
  --check 'git diff --check' \
  --check 'python3 -m unittest discover -s tests -v' \
  --timeout 120
```

`--check` repeats; each value is one shell-quoted argument list, parsed by `shlex.split`. It does not expand environment syntax, pipe, shell redirect, glob, or `&&`; supply real argv commands separately. Runs sequentially, prints command and actual result, stops on nonzero exit/error/timeout, returns zero only if all selected commands exit zero. `--timeout` is a per-process time limit, not a sandbox and not a guarantee of terminating every descendant process. Tests may execute arbitrary code; only run in a trusted, isolated project and choose approved commands. Never put secrets in `--check` strings, since they are printed. It does not auto-merge or update agent statuses.

## `validate.py`: source validation

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate.py --fetch-schema
# Or use an exact locally saved official schema for reproducibility:
.venv/bin/python scripts/validate.py --schema /path/to/opencode-v2-config.json
python3 -m unittest discover -s tests -v
```

Validation checks schema of global/project files, disabled MCP examples, full agent/command definitions and generated profiles; also checks role contracts, skill metadata and relative Markdown links. Official schema may move forward beyond your installed release; for reproduction supply matching schema. No credentials/model calls. Offline helper tests exercise installation in temporary dirs, JSONC conflicts, backups, symlinks, model routing and deterministic gate. See [Tests](../tests/README.md) and [Compatibility](../docs/compatibility.md).

## Open providers without resetting existing routes

```bash
python3 scripts/workspace.py open-providers --acknowledge-billing --dry-run
python3 scripts/workspace.py open-providers --acknowledge-billing
```

Global-only, strict JSON; dry-run does not write. The migration replaces only provider.use, integration.use and integration.connect rules with wildcard allows. It backs up actual changes, is idempotent and preserves all other settings and existing project files. Project routing inherits global allows; managed policy and authentication still apply. It neither connects accounts nor guarantees free usage.

## Safe upgrades without replacing owner config

```bash
python3 scripts/workspace.py install-global --keep-config --replace --dry-run
python3 scripts/workspace.py install-global --keep-config --replace
python3 scripts/workspace.py init-project /path/to/project --keep-project-files --replace --dry-run
```

`--keep-config` skips the global main config entirely (requires an existing JSON/JSONC file, leaves competing files unchanged). It preserves provider, MCP, permission and model choices there. `--keep-project-files` skips the project's main config and AGENTS.md; refreshes only shipped extension templates, even if the project uses nested config. `--replace` backs up differing managed files, including customized prompts, so inspect the preview and merge any customization you want to preserve. Extra files are not removed. For existing project extension replacements, ignore `.workspace-backups/` before committing. See [upgrade guide](../docs/upgrade-and-validation.md).

## Project routing and preflight

```bash
python3 scripts/workspace.py --project /path/to/project preflight
python3 scripts/workspace.py --project /path/to/project models
python3 scripts/workspace.py --project /path/to/project set-model tester opencode/big-pickle --dry-run
python3 scripts/workspace.py --project /path/to/project set-model tester opencode/big-pickle
python3 scripts/workspace.py --project /path/to/project unset-model tester
```

Options `--config-dir`, `--source` and `--project` precede subcommands. `--source` and `--project` are mutually exclusive. `--config-dir` selects the associated global config for JSON inspection/policy checks. `--project` targets strict JSON only, in existing root or .opencode config, or creates one minimal file. It refuses JSONC or competing same-directory formats; if an ancestor .opencode config would override an existing direct project config, merge manually. It does not create an override when unsetting an absent file. Backups of project model changes are stored under the selected global config's `.workspace-backups/project-routes/` outside the project. Use the printed backup path to restore manually.

`models` in project mode shows static JSON routes and source paths in V2 order, including inherited global and ancestor JSON. It labels a model denied by the inspected JSON provider rules. It does not parse Markdown agents, system/Console settings, auth, live catalog, environment substitutions, or selected sessions; no claim of effective runtime configuration. Verify exact IDs, prices and actual child models. A JSON-declared custom agent ID can be changed explicitly; the helper does not create the agent or authorize delegation. `all` changes the managed roles/built-ins only; it does not rewrite arbitrary custom agents. `supervisor` sets both its explicit model and root default; `unset-model supervisor` removes both overrides from the selected project JSON, not from other layers. `unset-model default` removes root only. Legacy global unset is not supported; use the grouped model unset command with explicit acknowledgment. `set-model`, `unset-model` and `profile` support `--dry-run` (no file write or backup). Profiles also support project scope, changing only local model assignments and applicable profile endpoint. The helper rejects a final matching JSON provider deny; unmatched actions are allowed; this is conservative static validation, not managed policy or account authorization.

Preflight uses Git read-only commands without optional locks. It refuses Home/root and ambiguous repo locations and requires an explicit `--allow-no-git` exception for non-Git examples; it reports global JSON routing openness (or missing/custom/conflicting config), warns about billing, and reports unborn HEAD, dirty state and TODO instruction fields without scanning unrelated files. It does not execute project tests or initialize Git. See [validation](../docs/upgrade-and-validation.md).

### Machine-readable gate evidence

```bash
python3 scripts/gate.py --cwd /path/to/project   --check "git diff --check"   --check "python -m pytest -q"   --report /existing/private-directory/new-evidence.json
```

Optional `--report` reserves a new private JSON file before any check; will not overwrite an existing report. Stores command arguments, cwd, exit status, duration, timestamps and NOT RUN for checks skipped after a failure. Stdout/stderr remain on the terminal. Do not pass secrets or use untrusted executable code. Return code 0 means all selected checks passed, 1 means FAIL or BLOCKED (inspect the report), and invalid CLI arguments may exit 2. External termination can leave an incomplete report; never regard an empty or partial report as PASS. The gate is not tied to Git HEAD and doesn't enforce the Agent schedule, so preserve the verified baseline separately.

## Scoped Workspace Manager

The new grouped commands support both scopes, optional local schema validation, project registration, and private reversible backups. See the [complete command reference and examples](../docs/workspace-manager.md). Existing flat commands remain available.

### Add missing project layout only

Use `python3 scripts/workspace.py init-project PATH --layout-only --dry-run` then omit dry-run. This never updates existing files, creates a new active config, or refreshes prompts. The five native directories and inert section guides are installed additively. Cannot combine with --replace or --keep-project-files. See [layout](../project/README.md#complete-project-layout).
