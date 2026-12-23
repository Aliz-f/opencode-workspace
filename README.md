# OpenCode Workspace

A reusable, technology-neutral multi-agent engineering workspace for **OpenCode V2**. Use one harness and a team of specialized agents for architecture, implementation, debugging, testing, independent review, security and documentation. Choose free cloud or local inference by default; deliberately opt into a ChatGPT subscription supervisor when necessary.

This repository contains configuration, prompt templates, skills, commands, workflow guidance, safe installation helpers, and deterministic local checks. It is not an inference service, a fork of OpenCode, a guaranteed zero-cost gateway, or a framework-specific starter application.

**Documentation baseline:** OpenCode V2, 2.2.6 or newer (the current V2 documentation states that `websearch.use` is ignored before 2.2.6 and updated integration controls require 2.2.3+). Checked December 22, 2026. V1 config and agents use different fields. See [Compatibility](docs/compatibility.md).

## Why this repository exists

- Keep global model routes in one editable file, and switch roles or complete profiles with a single command.
- Reuse the same engineering team across any repository without prescribing FastAPI, React, Python, Kubernetes or any other stack.
- Use real commands and test evidence instead of treating an agent response as proof of quality.
- Avoid spending premium model allowance on routine work. Stop when a permitted free model is unavailable instead of automatically upgrading.
- Keep sensitive credentials out of Git; allow project-level customization without weakening broader policies unnoticed.

## Architecture

```mermaid
flowchart TD
  Owner[Human owner] --> Supervisor[Supervisor: primary agent]
  Supervisor --> Architect[Architect: plan]
  Supervisor --> Developer[Developer: implement]
  Developer --> Tester[Tester: test]
  Tester -->|Failed check| Debugger[Debugger: repair]
  Debugger --> Tester
  Tester -->|Evidence| Reviewer[Reviewer: inspect]
  Supervisor --> Security[Security review]
  Supervisor --> Docs[Documenter]
  Reviewer --> Supervisor
  Security --> Supervisor
  Docs --> Supervisor
  Supervisor --> Owner
```

Arrows between workers represent **supervisor-coordinated handoffs**. Workers are not permitted to spawn each other. Background child sessions are native V2 behavior, but the workflow ordering, task packets and repair budgets are prompt instructions, not a transactional workflow engine. Keep writing tasks sequential until you have deliberately isolated worktrees. The human owns merge and release.

## Already installed?

Follow the [upgrade and validation guide](docs/upgrade-and-validation.md). Upgrade reusable prompts without replacing your existing main config:

```bash
git pull --ff-only
python3 -m unittest discover -s tests -v
python3 scripts/workspace.py install-global --keep-config --replace --dry-run
# After inspecting the preview and manually merging any customized template files:
python3 scripts/workspace.py install-global --keep-config --replace
```

For existing projects, use `--keep-project-files` to refresh only extension templates. New commands include project-scoped JSON model inspection/switches, `preflight`, and independent JSON Quality Gate evidence. Hybrid can now keep all managed global model assignments free while allowing an explicit project supervisor override. These are convenience and verification mechanisms, not enforcement of a model-directed scheduling or pricing guarantee.

## Quick start (Linux / Manjaro)

### 1. Install and confirm V2

Install with one supported method. For an existing Node installation with a writable npm prefix:

```bash
npm install -g @opencode/cli
opencode --version
opencode debug paths config
```

Alternative instructions, AUR and binaries: [official installation](https://opencode.ai/docs/). Do not use `sudo npm` for routine installation. Confirm you have OpenCode V2 >= 2.2.6 before using these rules. Read the migration guide if V1 is already installed. No tool here will automatically uninstall or upgrade OpenCode.

### 2. Clone and preview global installation

```bash
git clone https://github.com/Aliz-f/opencode-workspace.git
cd opencode-workspace
python3 scripts/workspace.py install-global --dry-run
python3 scripts/workspace.py install-global
```

Python 3.10+ and Git are sufficient for the helper. It uses the Python standard library. The default destination is `$XDG_CONFIG_HOME/opencode` (or `~/.config/opencode` when unset). Confirm the location using `opencode debug paths config`. If it differs, use `--config-dir /actual/path` before the subcommand. A differing existing file or competing JSONC file causes the installer to stop. Merge manually or deliberately use `--replace` to back up and replace the conflicting template files. The helper does not remove other files, but replacing the entire config will discard settings in that file until restored. Review the backup; never copy this repository wholesale over your dotfiles.

### 3. Verify the default free route

On the first launch, do **not** connect an OpenCode Console billing account. The default global config permits all providers and integrations, including connected accounts and custom endpoints. Its explicit model routes still prefer the free signed-out OpenCode tier. `opencode/big-pickle` was listed at zero input/output price in the OpenCode Console catalog on the documentation baseline; availability and pricing are temporary. If free models are hidden by `OPENCODE_DISABLE_FREE_MODELS`, unset it in the server environment and restart the service. Check the actual account and `/models` catalog before submitting code.

```bash
python3 scripts/workspace.py models
opencode
```

For an existing installation, run the targeted migration after pulling this repository (no profile reset or project replacement needed):

```bash
python3 scripts/workspace.py open-providers --acknowledge-billing --dry-run
python3 scripts/workspace.py open-providers --acknowledge-billing
```

This changes only three routing policy actions and preserves existing role assignments, provider settings, MCP, security policies and project files. See [upgrade guide](docs/upgrade-and-validation.md).

Inside the TUI: `/models` → verify model ID and free/signed-out route → select the free model in a new session. First test in a disposable repository using a harmless prompt. Stop if unexpected models, an account, or a non-free route appears. A missing root default can cause OpenCode to select another available model. Open provider access is not a billing firewall. See [Model profiles](profiles/README.md) for all modes and limitations.

### 4. Set up any project

Clone or create your actual repository first. From the workspace checkout:

```bash
python3 scripts/workspace.py init-project ~/dev/my-project --dry-run
python3 scripts/workspace.py init-project ~/dev/my-project
cd ~/dev/my-project
```

Fill in the project's `AGENTS.md` with real setup, scope, commands and conventions. Review `opencode.json` and the optional project skill and command. Existing project instructions are never silently overwritten. No dependency or language stack is installed by this repository.

```bash
opencode
```

Inside OpenCode, try `/project-check`, `/team-plan Add a bounded feature`, then `/team-feature <your specific acceptance criteria>`. Confirm that the supervisor actually launches the correct worker, waits for its result, and reports what was checked. Read [workflow recipes](workflows/README.md) and [practical walkthrough](docs/project-walkthrough.md).

### 5. Switch model routes in seconds

Run the following from the workspace checkout (the helper edits **installed** global JSON by default; use `--project PATH` before `models` or `set-model` for project JSON):

```bash
python3 scripts/workspace.py models
python3 scripts/workspace.py set-model all opencode/big-pickle
python3 scripts/workspace.py set-model tester opencode/big-pickle
python3 scripts/workspace.py profile local-ollama
python3 scripts/workspace.py profile free-opencode
```

Pull and run Ollama first before applying the local profile. Check every ID against `/models`; these examples are not provider discovery or price checks. To opt into ChatGPT Plus, use the `hybrid-plus` procedure in the [profiles README](profiles/README.md). To change a single session only, use `/models`. To change the version-controlled template, put `--source` **before** the subcommand; preview your Git diff and deploy deliberately. Restart the V2 shared service (`opencode service restart`) only after finishing active tasks, then start a fresh session if the old session retains its model.

## Repository map

| Path | Purpose | Guide |
|---|---|---|
| `global/opencode.json` | Default free routes, shared permission rules, policies, resource settings | [Global setup](global/README.md) |
| `global/AGENTS.md` | Common engineering principles; not a security sandbox | [Instructions](docs/scope-and-customization.md) |
| `global/agents/` | Eight reusable agent definitions | [Agents](global/agents/README.md) |
| `global/skills/` | Six reusable process skills | [Skills](global/skills/README.md) |
| `global/commands/` | Nine `/team-*` prompt workflows | [Commands](global/commands/README.md) |
| `global/plugins/` | Documentation and extension boundary; no active plugins shipped | [Plugins](global/plugins/README.md) |
| `project/` | Technology-neutral project scaffold; project scope examples | [Project setup](project/README.md) |
| `profiles/` | Four helper routing profiles; not native OpenCode config files | [Profiles & model switching](profiles/README.md) |
| `examples/mcp/` | Disabled local/remote V2 MCP examples | [MCP guide](examples/mcp/README.md) |
| `workflows/` | Detailed delivery processes, handoffs and failure paths | [Workflow catalog](workflows/README.md) |
| `scripts/` | Installer, model/profile switches, validation and deterministic checks | [Scripts](scripts/README.md) |
| `tests/` | Offline tests of helpers, install safety and workflow contracts | [Tests](tests/README.md) |
| `docs/` | Cross-scope configuration, security, migration, troubleshooting and walkthrough | [Documentation index](docs/README.md) |

## What runs where?

| Feature | Global installed path | Project path |
|---|---|---|
| Main settings / models / policies / MCP | `~/.config/opencode/opencode.json` | `<repo>/opencode.json` OR `<repo>/.opencode/opencode.json` |
| Instructions | `~/.config/opencode/AGENTS.md` | `<repo>/AGENTS.md`, nested `AGENTS.md` |
| Agents | `~/.config/opencode/agents/name.md` | `<repo>/.opencode/agents/name.md` |
| Skills | `~/.config/opencode/skills/id/SKILL.md` | `<repo>/.opencode/skills/id/SKILL.md` |
| Commands | `~/.config/opencode/commands/name.md` | `<repo>/.opencode/commands/name.md` |
| Plugins | `~/.config/opencode/plugins/` or config `plugins` | `<repo>/.opencode/plugins/` or config `plugins` |

Most project config takes precedence over global config. **Policies invert that priority**: a global deny cannot be lifted by a project allow. MCP server objects replace by name; agents merge fields, permissions append, skills/commands with duplicate IDs use discovery precedence; instructions combine. See [scope and customization](docs/scope-and-customization.md) before introducing overrides. These READMEs are not runtime agents or skills; the installer deliberately excludes them.

## Verification and maintenance

```bash
python3 -m unittest discover -s tests -v
# Optional schema-dependent validation (requires development dependencies):
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate.py --fetch-schema
```

Schema validation downloads only the public configuration schema, never sends a project to an LLM. Alternatively, download the official schema yourself and pass `--schema /path/to/config.json`. Tests and schema checks do not prove authenticated provider availability or multi-agent behavior. The [compatibility guide](docs/compatibility.md) lists the manual integration test and version checks. Never run real model calls in CI by default.

## Safety and spending boundaries

Default model routes prefer free models; provider/account selection is unrestricted by the workspace. Tool and extension policies still apply. The configuration disables warming, web search, automations, repository push and remote pairing, and requests approval for most edits and shell execution. OpenCode cannot act as an OS sandbox, provider billing system, or comprehensive data-loss prevention layer. Projects can contain executable plugins, command templates, MCP servers, tests or malicious instructions. Inspect them before opening untrusted repositories. Free cloud models still receive source code and prompts; never submit private or regulated code without authorization. The local profile needs Ollama cloud disabled, a local tag, and network isolation when confidentiality requires it. Hybrid/profile routing can consume subscription or API allowance; verify the exact authentication source and billing state first.

## Upstream links

[OpenCode docs](https://opencode.ai/docs/) · [Configuration schema](https://opencode.ai/config.json) · [Models](https://opencode.ai/docs/models/) · [Agent docs](https://opencode.ai/docs/agents/) · [Policies](https://opencode.ai/docs/policies/) · [V1 migration](https://opencode.ai/docs/migrate-v1/) · [Console pricing](https://opencode.ai/docs/console/models/)

## Workspace Manager

Manage both global and project configuration, agents, skills, MCP, providers, plugins, policies, commands, profiles and backups with the new scoped CLI. Start with `python3 scripts/workspace.py interactive` or `python3 scripts/workspace.py --help`. See the [complete Workspace Manager guide](docs/workspace-manager.md). Existing installations do not need to be reinstalled.

### Complete project layout

Every new project now includes all five native V2 extension directories and a documented set of organizational sections under `.opencode/workspace/`. See the [complete layout](project/README.md#complete-project-layout). Existing projects can receive missing folders/guides without any replacement: `python3 scripts/workspace.py init-project PATH --layout-only` (preview with --dry-run).
