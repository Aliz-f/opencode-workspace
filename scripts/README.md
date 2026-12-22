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
| `--source` | For `models`, `set-model`, `profile`, read or modify tracked `global/opencode.json` instead of installed JSON. Installation still copies from source. |
| `install-global/init-project --dry-run` | Preflight, print actions, no writes. |
| `install-global/init-project --replace` | Deliberately back up and replace differing template files, not a deep merge. |
| `set-model ROLE ID` | `all`, `default`, `supervisor`, named worker or managed built-in; role model updates are explicit. |
| `profile NAME` | Reset managed model IDs and the three routing policy actions from profile. |
| `--acknowledge-billing` | Required on hybrid/verified-cloud and nonlocal/non-OpenCode model switch; confirms the operator checked account risk. It does not configure billing. |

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
