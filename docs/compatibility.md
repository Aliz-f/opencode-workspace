# Compatibility and verification

Documentation reviewed on December 22, 2026 against official OpenCode V2 docs and the live `https://opencode.ai/config.json` schema. The baseline requires OpenCode V2 >= 2.2.6; newer rules (`integration.use`, `integration.connect`, `mcp.use`, `skill.use`, `plugin.use`) require >= 2.2.3 and `websearch.use` >= 2.2.6 per the docs. This repository does not pin the OpenCode binary because no version was available in the build environment; pin an actual tested client version in your environment after integration validation. Do not assume compatibility with V1, future releases, or an older background server.

## Syntax audit

| Area | V2 choice used here | Source |
|---|---|---|
| Installation | `@opencode/cli`; check `opencode --version` | [Intro](https://opencode.ai/docs/) |
| Scope | `~/.config/opencode/opencode.json(c)` / project config and `.opencode/` | [Config](https://opencode.ai/docs/config/) |
| Agents | `agents` plural, Markdown frontmatter `mode`, `description`, `permissions`, `steps`; JSON `model` | [Agents](https://opencode.ai/docs/agents/) |
| Worker behavior | Background child sessions, model inheritance from parent absent explicit model | [Agents](https://opencode.ai/docs/agents/) |
| Models | `provider/model`, optional role/command variant, current session separate | [Models](https://opencode.ai/docs/models/) |
| Providers | `providers`, `settings`, built-in local discovery; `/connect` | [Providers](https://opencode.ai/docs/providers/) |
| Skills | global/project `skills/<id>/SKILL.md`, path-derived IDs, optional `skills` list | [Skills](https://opencode.ai/docs/skills/) |
| Commands | plural `commands`, file body template, `$ARGUMENTS`, `subagent` | [Commands](https://opencode.ai/docs/commands/) |
| Permissions | ordered `permissions` array, `shell`, `subagent`, `edit`, rule effects | [Permissions](https://opencode.ai/docs/permissions/) |
| Policies | top-level `policies`, provider and integration actions, reverse precedence | [Policies](https://opencode.ai/docs/policies/) |
| MCP | `mcp.servers`, `type`, `command`/`url`, `disabled`, `environment`/`headers` | [MCP](https://opencode.ai/docs/mcp-servers/) |
| Plugin config | `plugins`, V2 package/dir format; no third-party plugin shipped | [Plugins](https://opencode.ai/docs/plugins/) |
| Instructions | `AGENTS.md` global, project and nested | [Instructions](https://opencode.ai/docs/instructions/) |
| Runtime and testing | `opencode`, `opencode run --model ...`, service and paths | [CLI](https://opencode.ai/docs/cli/) |
| Free models | Current signed-out free catalog, pricing and data terms subject to change | [Console models](https://opencode.ai/docs/console/models/) |

Do not mix legacy top-level `agent`, `provider`, `permission`, `command`, `plugin`, `enabled_providers` or `disabled_providers` in a new V2 template. Use [migration from V1](https://opencode.ai/docs/migrate-v1/) if you have an older config. Some aliases may still parse but are deliberately excluded here.

## Reproducible offline verification

```bash
python3 -m unittest discover -s tests -v
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate.py --fetch-schema
```

Alternatively pass `--schema /path/to/config.json` with the exact official V2 schema you obtained. Validator checks root global/project config, disabled MCP examples, agent/command frontmatter plus Markdown body against schema, each generated profile, explicit model contracts, references to installed roles and required frontmatter. Skill metadata is checked locally. It verifies source configuration, not effective policy with arbitrary existing system/Console/project files. Tests use temporary directories and do not send LLM calls. Cost tests are assertions about produced rules, not validation of billing.

## Required integration tests on your machine

1. Check current client version, service version, effective config directory and upstream changelog.
2. Install into clean target or deliberate merge; verify no hidden conflicting parent/global/system/Console settings and validate matching schema.
3. With default free profile, confirm provider/account choices are open subject to managed settings and the selected routes remain verified free. Inspect /connect and /models without submitting inference requests to paid models.
4. Open disposable repo; choose exact current free model and test a harmless read and one tiny edit with permission prompt. Verify actual model and data policy.
5. Run `/team-plan` or a read-only delegation; inspect child model, report and effective permissions. Test a new child in a project override; check global and project skill/command discovery.
6. Run `/team-feature` for a deliberately bounded toy feature, including a failed check scenario; ensure real test exits, repair limit behavior and human gate.
7. Optional local: verify Ollama cloud disabled, local tag, discovery, tool support, performance, memory/context and network isolation.
8. Optional hybrid: deliberately use subscription OAuth rather than OpenAI API key; inspect actual account usage/allowance and verify each free child route. If model identity is unclear, stop. Return to default free profile afterwards.
9. Optional MCP: explicitly enable a reviewed read-only test server in desired scope, inspect `/mcps`, call one harmless tool, and disable it again. Test project override by name and role denial.
10. Record actual observed versions, model IDs, outcomes, skipped checks and privacy/cost limits. Update docs only after verifying behavior.

**Validation boundary:** static JSON schema validation, helper tests, offline script checks and markdown links are feasible without inference credentials. The real end-to-end OpenCode CLI, provider authentication, multi-agent handoffs, Ollama GPU execution, billing and external MCP connections must be validated on the owner's installed environment. No claim is made that those integration tests have already passed.

## Upgrade checklist

- Back up installed config and finish sessions. Read migration and changelog, especially policy action support and agent/command formats.
- Fetch/pin the matching schema, run unit tests and validator; inspect newly introduced built-ins and model fallback behavior. Verify roles and permissions still match.
- Check the signed-out free list and account policy. Never update security-critical code just because a new version accepts legacy aliases.
- Test in a disposable repo before opening a real project with source or secrets. Test MCP/plugins independently.
- Record version compatibility in this file, not just package name; retain the old setup until required checks pass.

## Hardening regression checklist

The offline helper tests now exercise project route source preview, last matching provider policy across JSON layers, all-open migration and profile preservation, refusal of JSONC/ambiguous targets, project overrides and backups, keep-config/project-file upgrades, preflight, hybrid with free global default, and gate evidence including failure/NOT RUN. These checks do **not** prove actual live dependency ordering, session identity or account billing. Separately run the [upgrade and validation checklist](upgrade-and-validation.md) on your installed OpenCode version; record exact client/server version and a real terminal/session result. Verify the policy and child model in the UI when using hybrid.
