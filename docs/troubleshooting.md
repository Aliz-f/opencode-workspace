# Troubleshooting

Do not change several layers at once. Isolate install, configuration, model routing, permissions, tool calls, then workflow quality. Keep logs local and redact credentials before sharing.

| Symptom | Diagnostic and action |
|---|---|
| CLI mismatch or unknown config | `opencode --version`; expect V2 >= 2.2.6. Check executable path (`command -v opencode`) and [migration](https://opencode.ai/docs/migrate-v1/). |
| Global config not loaded | `opencode debug paths config`; check `XDG_CONFIG_HOME`, V2 vs V1 channel, actual server user, and duplicate JSON/JSONC. |
| Install refuses existing config | This is deliberate; merge existing file manually or review `--replace` backup. Installer never edits project Git or credentials. |
| Invalid schema/policy warning | Run `scripts/validate.py` with actual matching schema and inspect server logs. V2 can drop invalid policy while applying rest; don't ignore warnings. |
| Provider hidden | Check global policy and provider/account source. Run `open-providers --acknowledge-billing --dry-run` with the workspace helper to preview migration of legacy restrictions; then apply, restart and verify managed policy and authentication. Profiles no longer restrict provider choices. |
| OpenCode free model unavailable | Confirm signed-out tier, `OPENCODE_DISABLE_FREE_MODELS` on server, exact ID and current pricing. Do not connect a paid Console account as a workaround; choose verified free/local route. |
| Wrong model after update | Existing session retains its model; check `/models`, command agent model and project overrides; restart service after active work and create new session. |
| Child inherits premium | Check explicit worker `agents.<id>.model`, agent ID, project override and newly introduced agents. Stop and reconfigure. Model changes alone aren't a hard price firewall. |
| Quota exhausted / 429 | Stop run, note actual error and retries, inspect partial patch, respect quota reset; select free alternative manually or block. No paid fallback. |
| Ollama absent | Check `ollama list`, server port, `ollama ps`, `nvidia-smi`, real local tag, `OLLAMA_NO_CLOUD=1`, loopback endpoint. |
| Local model can't delegate | Test tool support and context. Split task, increase context carefully if memory permits, try verified capable free model; manual handoff is valid. |
| Worker not allowed | Supervisor allows selected child IDs only; add exact approved role after deny, ensure child's own scope and model. |
| Worker report missing | Background child isn't done automatically. Inspect session/status, wait or cancel. Do not start overlapping writes. |
| Skill not loaded | Exact ID determined by folder/file, description, permissions and duplicate precedence; test `@skill-id`. |
| Command missing | Correct `commands/` plural scope and file ID, body, valid frontmatter; inspect global/project collision. |
| MCP tool missing | See [MCP guide](../examples/mcp/README.md): `opencode mcp list`, `/mcps`, server config name, auth, policy, permissions, Code Mode. |
| Shell or file edit keeps asking | Ask-first behavior deliberate; add only specific approved patterns, not broad auto-allow. Policy denial cannot be overridden by permission. |
| Project command reports tests passed without evidence | Treat BLOCKED; run deterministic gate, inspect logs and actual files, request independent tester. |
| Output truncated | Check `tool_output`, inspect targeted log or real test output; do not increase context indiscriminately. |
| Profile backup restore | Complete tasks, locate `.workspace-backups/<timestamp>/opencode.json`, inspect locally, copy chosen file back, restart/new session. |

## Server context and logs

V2 normally uses a shared background server, so changing environment in the client shell may not affect it. Use V2's documented `opencode service` subcommands for server configuration; `opencode service --help` and `opencode debug paths log` aid diagnosis. Finish active work before restarting:

```bash
opencode service restart
opencode debug paths log
```

Do not dump the server environment or credential files into chat. When a dedicated server is useful for diagnostic isolation, V2 supports `opencode --standalone`; it is not OS sandboxing or a separate guaranteed billing account. Use a disposable repository and fresh model-verified session. Report actual version, config source, error, role and provider without exposing any secret.

## Rollback

Each helper config rewrite backs up the old JSON. Installer backups include replaced files. It does not roll back an interrupted multi-file install automatically: review the printed plan and backup directory, restore affected files individually, and re-run dry-run. Remove only files you know were installed; do not wipe `~/.config/opencode` (might contain unrelated user config). Use Git to restore source template changes; never force-reset unrelated work.

Sources: [OpenCode troubleshooting](https://opencode.ai/docs/troubleshooting/), [CLI](https://opencode.ai/docs/cli/), [OpenCode config](https://opencode.ai/docs/config/), [Models](https://opencode.ai/docs/models/).
