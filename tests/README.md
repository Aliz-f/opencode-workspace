# Test suite

Run from the root:

```bash
python3 -m unittest discover -s tests -v
```

Tests use standard library and temporary directories. They do not install OpenCode, change your actual configuration, connect to a model, read auth stores, or upload code. The suite checks explicit role routes, required billing acknowledgment, free/local/hybrid/verified-cloud profile rule generation, open-provider migration, billing acknowledgment, arbitrary provider routes, policy precedence and unrelated setting preservation, install preview and idempotence, preflight conflict behavior, backups, competing JSONC, symlink rejection, project initialization and deterministic gate behavior.

For schema validation use `scripts/validate.py` with the current official schema or a matching local schema and development dependencies. Validator checks native V2 fields, Markdown bodies mapped to schema system/template, example MCP disabled status, explicit role contracts, skill metadata and relative links. This is separate from tests because schema can change independently and downloading it is not needed to run offline tests.

## Adding tests

When adding a managed role, add its Markdown file, explicit default model, `ROLES` entry, supervisor allow rule, and augment the existing contract tests. When adding a profile, implement its validated routing branch and manifest, test model routing and open provider policy, rollback and type errors, and document billing/identity assumptions. Use temporary paths and test real failure modes, not mocked claims of success. Keep tests free of network and secrets; test integration locally only after informed approvals.

## What these tests cannot verify

The OpenCode binary/server, actual subscription authentication, external model price/availability/quotas, agent adherence to prompts, effective policy in a user's complete environment, real multi-agent collaboration, external MCP and Ollama GPU execution require the [manual smoke checklist](../docs/compatibility.md). Passing offline tests and JSON Schema does not prove a runtime or billing guarantee.

The hardening regression suite (`test_hardening.py`) exercises project override set/unset and source precedence, global deny and billing acknowledgment, dry runs, keep-config and project extension upgrades, Git boundary preflight, hybrid free-default/rollback, and independent gate JSON evidence (PASS, FAIL, BLOCKED, NOT RUN). Tests use temporary directories and do not invoke OpenCode or external models. For runtime testing see the [upgrade and validation checklist](../docs/upgrade-and-validation.md).

The manager suite additionally checks scoped CRUD, registry, ordered rules, disabled-by-default MCP, explicit acknowledgment, dry-run, schema enforcement, backup restore, scope isolation and interactive commands. See [manager guide](../docs/workspace-manager.md).

Project layout regression tests verify the complete neutral directory tree, dry-run, idempotence, preservation of existing JSONC and customized files, and refusal of symlink conflicts without partial installation.
