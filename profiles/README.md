# Model profiles, provider setup, and spending control

Profiles are **this repository's helper manifests**, not an OpenCode `profiles` configuration field. `scripts/workspace.py profile ...` edits actual V2 fields (`model`, `agents`, `policies`, and local endpoint settings) in the installed global JSON. It never authenticates, sends an inference request, queries pricing, or reads provider secrets. It preserves unrelated policies/settings, resets all managed model routes, and backs up the config first. Every profile permits all providers and integrations via wildcard allows. It intentionally replaces existing `provider.use`, `integration.use`, and `integration.connect` policy statements; if you need custom rules for those actions, review and reapply them after switching. Managed system/Console policy may override this user config.

## Profiles at a glance

| Profile | Default / required model | Provider behavior | Risk |
|---|---|---|---|
| `free-opencode` (default) | `opencode/big-pickle` | All open; free default routes | Free limited offer; untrusted cloud data/privacy and quotas; model may disappear |
| `local-ollama` | `ollama/qwen3:4b` | All open; Ollama endpoint loopback | Local resource cost, tool capability, and potential cloud tags unless cloud disabled |
| `hybrid-plus` | Worker `opencode/big-pickle`; required exact `openai/...` supervisor ID | All open; explicit OpenAI supervisor | ChatGPT allowance; cannot prove subscription identity or disallow all account API-key billing by ID pattern alone |
| `verified-cloud` | Required exact provider/model worker ID | All open; verified model assignments | Provider can host paid models; owner must confirm actual zero-price model, account and plan |

Default model assignments target a signed-out free integration; verify that no billed account is selected. As of the documentation baseline OpenCode's [Console model table](https://opencode.ai/docs/console/models/) lists Big Pickle as `big-pickle` and zero input / output price. This is not a permanent entitlement or the best model ranking. Check availability and privacy before use. If it disappears, choose another confirmed free model from the signed-out catalog or switch to local. Never replace it with an arbitrary model based only on the name.

## Day-to-day operations

```bash
# Show configured model IDs (not actual live catalog)
python3 scripts/workspace.py models
# Set every role, hidden/built-in agent, and root default
python3 scripts/workspace.py set-model all opencode/big-pickle
# Change one worker only
python3 scripts/workspace.py set-model developer opencode/big-pickle
# Change supervisor and the root default together
python3 scripts/workspace.py set-model supervisor opencode/big-pickle
# Edit repository source instead of installed configuration
python3 scripts/workspace.py --source set-model all opencode/big-pickle
```

Run `opencode` and `/models` to discover exact IDs (with provider prefix). Use `/connect` if necessary, then choose a verified model. For an older restricted installation, run `python3 scripts/workspace.py open-providers --acknowledge-billing` after previewing with `--dry-run`; no profile reset is needed. The helper does not enforce model-level pricing: it rejects a matching JSON provider deny, but does not calculate effective policy across managed settings or external integrations. An explicit provider allow rule does not prove a specific model is free. Do not select paid models in free-first/verified-cloud modes. For a single CLI run, after verifying the route:

```bash
opencode run --model opencode/big-pickle "Read this README and summarize it. Do not change files."
```

This invokes a real model; prefer TUI for initial permissions. A session remembers its selected model, and selecting a different primary agent does not reset that selection. A command can specify a model or use its selected agent's model. Project overrides can alter role models, but broader global restrictions still apply. After profile changes close/finish active tasks and restart service if needed, then create a fresh session and confirm model/agent. Validate the worker's actual child session. Avoid launching paid tests without explicit approval.

Model IDs and variants are exact. Root default drops variants; the helper disallows a `#variant` for the root or supervisor/all. For a single worker, you may use an existing `#variant` copied from the model catalog. Step limits, warming off and reduced tool output can reduce waste but are not budgets.

## 1. Signed-out OpenCode free tier

```bash
python3 scripts/workspace.py profile free-opencode
```

1. Ensure V2 and the free tier environment are not disabled. If you have connected a paid Console account previously, check that it is not the active source; sign out/disconnect if necessary. Do not store `OPENCODE_API_KEY` in the OpenCode service environment. Remove conflicting API credentials using your own shell/service setup, not by sharing secrets.
2. Restart OpenCode's shared service after finishing work; open a disposable project and `/models`.
3. Confirm the selected model/account is the intended signed-out OpenCode route. Other providers and accounts may be visible; `/connect` remains available for all. A missing model must not be a reason to enable billing. No sign-in is necessary for the signed-out free path.
4. Test tools with a scoped read-only instruction, then a tiny edit and real check. If a model cannot use tools, switch to another verified free model or local, not a paid account.

Model availability changes. Compare the current catalog and [pricing](https://opencode.ai/docs/console/models/). The Console documents varying data use during free offers; don't send confidential code. No provider quotas are bypassed or multiplied by this workspace.

## 2. Ollama local model routing

Suitable for a Linux laptop with an RTX 2060 6 GiB VRAM and ~32 GB RAM: start small. Ollama's [Qwen3 4B tag](https://ollama.com/library/qwen3:4b) is a compact model supporting tools; this is a starter choice, not a guarantee of programming quality. Use the actual discovered tag and measure speed, context errors and VRAM.

Install Ollama according to [Linux instructions](https://docs.ollama.com/linux). In a regular foreground terminal (only if an existing Ollama service is not occupying the port):

```bash
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 OLLAMA_CONTEXT_LENGTH=4096 ollama serve
```

In another terminal:

```bash
ollama pull qwen3:4b
ollama list
ollama run qwen3:4b "Reply with OK only"
ollama ps
nvidia-smi
```

If using an existing systemd service, edit its override with `sudo systemctl edit ollama`, add the following, and restart when safe:

```ini
[Service]
Environment="OLLAMA_NO_CLOUD=1"
Environment="OLLAMA_HOST=127.0.0.1:11434"
Environment="OLLAMA_CONTEXT_LENGTH=4096"
```

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

Do not start a second server. Pulling a model requires network; local inference after download can run offline. Verify Ollama's actual cloud-disabled state and avoid any cloud model tag. `OLLAMA_CONTEXT_LENGTH=4096` is a conservative starting point for the GPU; tool prompts may exceed it, so increase gradually if your RAM/VRAM supports it or choose a more appropriate free cloud model for non-sensitive work. Ollama may offload to CPU. `ollama ps` and `nvidia-smi` help check. Run one local worker at a time initially. Do not lower project quality standards to accommodate a weak model.

```bash
python3 scripts/workspace.py profile local-ollama
# Or use an exact verified local tag
python3 scripts/workspace.py profile local-ollama --model ollama/qwen3:4b
```

OpenCode V2 automatically discovers Ollama's local completion models. The helper explicitly sets loopback `/v1`, leaves other previously configured provider settings intact, and leaves all inference providers eligible. Check `/models` and `/connect` before sending inference, and inspect any existing custom Ollama configuration for aliases/remote auth. For truly confidential work, also prevent network egress via OS isolation and disable external tools and unreviewed plugins/MCP. Local inference settings alone do not enforce an offline workspace.

## 3. ChatGPT Plus supervisor (explicit opt-in)

This is OpenCode's harness using the OpenAI ChatGPT integration, **not Codex CLI's own harness**. OpenCode [documents ChatGPT plan sign-in](https://opencode.ai/docs/providers/#chatgpt). The plan consumption is shared with the relevant subscription entitlement even when displayed API cost is zero. OpenAI API keys can be billed separately.

1. Confirm a current ChatGPT subscription and verify sign-in option, not API key. Remove `OPENAI_API_KEY` from the process/service environment if present and make sure no other OpenAI account or saved API key is selected. You can connect and inspect the available OpenAI models without changing the profile; refrain from prompts until you've verified the exact ID and account.
2. Run the helper using a verified ID. Replace the illustrative value below with the ID actually offered by your subscription (`openai/gpt-6.1-sol` is an example of a V2-doc model reference, not a promise of availability):

```bash
python3 scripts/workspace.py profile hybrid-plus \
  --supervisor-model openai/gpt-6.1-sol --acknowledge-billing
```

3. Launch OpenCode, use `/connect`, select OpenAI → Sign in with ChatGPT (Plus/Pro); complete official auth. Do not provide an API key. Open `/models`, check the account and exact model. If the ID differs, run `set-model supervisor <actual-model-id> --acknowledge-billing`. Restart/fresh session after route changes.
4. Verify the worker routes still point to signed-out OpenCode; all named workers and visible/maintenance built-ins are initialized to the worker model. Ask the supervisor to delegate a tiny read-only task and check the actual child model. The final review by supervisor consumes subscription too. The explicit acknowledgment flag is a guardrail, not billing consent sent to any provider.
5. For maximum separation, use `free-opencode` or `local-ollama` for normal work, use hybrid only for important planning/review, then revert. All profiles allow OpenAI and other providers/accounts; model assignments do not distinguish separately billed API keys from subscriptions or enforce role-level model prices. Keep only the correct credential and verify the actual sign-in. A project can select other allowed OpenAI models. Do not use this mode for untrusted repos or claim that all worker paths are hard-isolated.

Return to free:

```bash
python3 scripts/workspace.py profile free-opencode
```

Existing active sessions may keep old model selections and can still use paid routes; stop them and restart/new session. Review project overrides as well. Also check provider/account settings and usage dashboards independently.

## 4. Other verified cloud models (any provider)

Free-tier offerings change and may differ by region/account. Check account billing, credits, quota, input/output pricing, tool support, privacy and allowed use from the provider. Gemini [pricing](https://ai.google.dev/gemini-api/docs/pricing) and [terms](https://ai.google.dev/gemini-api/terms), Groq [models](https://console.groq.com/docs/models) and [rate limits](https://console.groq.com/docs/rate-limits), OpenRouter [free router](https://openrouter.ai/openrouter/free) and [pricing](https://openrouter.ai/pricing). A provider such as Google or OpenRouter hosts paid models too. Choose one provider and a fresh verified free plan with paid usage disabled/unfunded where possible. If you cannot establish that billing is blocked, do not call it a zero-cost configuration.

```bash
# Example only: verify this OpenCode catalog ID and provider account first.
python3 scripts/workspace.py profile verified-cloud \
  --model openrouter/openrouter/free --acknowledge-billing
```

The `openrouter/free` API route chooses a free candidate dynamically; the selected model can vary in behavior and capability. The full OpenCode `provider/model` reference can contain another slash in the model ID. Confirm it appears in `/models` after `/connect` and adjust if needed. You can instead choose exact zero-priced `:free` variants currently listed in your catalog. For Google/Groq provide a verified `google/<model>` or `groq/<model>`. The helper requires one exact worker model from any provider, including a custom provider ID; it doesn't query any price or enforce per-model billing. All managed roles use that route unless you explicitly change a role to another verified model. Use the official API key creation page, connect using `/connect` and keep keys out of Git. Do not route confidential source to free third-party services without authority.

## Rate limits and fallback

When a request hits HTTP 429 or model is unavailable:

- Stop the current run. Record session, task, provider/model, actual error and any partial patch.
- Respect the provider's retry guidance. Do not repeatedly submit prompts or create multiple accounts to evade limits.
- Inspect changed files and Git status before resuming; preserve legitimate work, avoid concurrent duplicate writes.
- Select another already verified free model via a role switch or deliberate profile change. Start or resume only with clear scope and known baseline. Do not automatically switch a failed free call to a paid model or cloud route for confidential content.
- Escalation to Plus is a separate human decision. Record before/after provider model and real usage.

No background automatic provider fallback is implemented. OpenCode itself may fall back from an unavailable root default to another supported model; the workspace leaves the catalog open and is not a per-model price firewall. For stronger guarantees use a model-allowlisting gateway with provider-side caps or a fully local network-isolated environment after verifying contract and billing behavior. The repo deliberately does not implement a gateway.

## Hybrid with a free global default (recommended)

The hybrid procedure sets the **global** primary model and all managed routes. If you want to assign OpenAI only in a selected repository while preserving your current global assignments, skip the profile command and use the project-specific switch below; all providers are already open. Alternatively, use the free-default variant to reset global managed routes to one free worker. First record your current global model assignments (the profile resets managed routes to one free worker model) and finish active sessions. Confirm that there are no separately billed API credentials configured for the OpenCode service. Run from the workspace checkout:

```bash
python3 scripts/workspace.py profile hybrid-plus --free-default --acknowledge-billing --dry-run
python3 scripts/workspace.py profile hybrid-plus --free-default --acknowledge-billing
python3 scripts/workspace.py models
```

This keeps the root, supervisor and other managed global roles/built-ins set to the free worker (default Big Pickle); it keeps all providers and integrations open, like every profile. There is no need to guess an unavailable OpenAI model ID before login. Do not combine `--free-default` with `--supervisor-model`. You may specify a verified free `--model opencode/...` instead. Your project JSON overrides remain unchanged.

Restart the service when idle and open the intended project. Use `/connect` → OpenAI → **Sign in with ChatGPT**, not an API key; confirm the account, then use `/models` or `opencode models` to find the exact supported ID. Do not send project code before verifying authorization, account and billing. Back in the workspace checkout:

```bash
PROJECT="$HOME/aliz_projects/opencode-test"  # replace with your actual project
MODEL="openai/REPLACE-WITH-VERIFIED-CATALOG-ID"
python3 scripts/workspace.py --project "$PROJECT" set-model supervisor "$MODEL" --acknowledge-billing --dry-run
python3 scripts/workspace.py --project "$PROJECT" set-model supervisor "$MODEL" --acknowledge-billing
python3 scripts/workspace.py --project "$PROJECT" models
```

The placeholder must be replaced with a real model from your account, not literally used. The supervisor override sets both project root and agent model; no worker override is changed by this command. Start a fresh session in that project, verify the selected primary model via `/models`, then delegate a harmless read-only task and verify actual child model metadata. Ensure all custom subagents and commands use explicit verified free models; absent a worker model it can inherit a paid parent. Also inspect built-ins, inherited project config and any command-specific model. Source model settings and agent self-report alone do not prove actual billing.

**Important:** this is a free global *default*, not globally free-only enforcement. Other projects and sessions may use any connected provider regardless of profile, and open account policy cannot guarantee subscription-only billing. A connected OpenAI integration may consume your ChatGPT allowance; API billing can be separate. Do not paste API keys or connect paid accounts. If uncertain, stop rather than test. Never claim hard per-role billing isolation.

Return to free default model assignments after finishing the session:

```bash
# Explicitly restore a verified free project supervisor (sets root too),
# or unset the project supervisor/root override if you want global inheritance.
python3 scripts/workspace.py --project "$PROJECT" set-model supervisor opencode/big-pickle
python3 scripts/workspace.py profile free-opencode
python3 scripts/workspace.py --project "$PROJECT" models
```

Restore any prior custom global/project model assignments from the backups if desired; the profile resets the managed global routes, not project JSON. Close active hybrid sessions, restart service and confirm the free catalog before new work. The free profile does not block OpenAI or other providers. Remove or restore paid project overrides and verify the actual selected account and model; disconnect paid accounts if appropriate. Where explicit provider blocking is required, apply separate owner-managed policy or network/billing controls.

## Project profiles

All profiles can also be applied with `--project PATH profile NAME`. A project profile changes its managed model assignments (and local Ollama endpoint if applicable), preserving project policy and global config. Matching JSON denies still block a route. Preview before applying, especially if you have custom role models. See the [manager guide](../docs/workspace-manager.md).
