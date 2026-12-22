# Security, privacy, and cost control

The goal is to preserve premium capacity and avoid additional API charges. **No prompt or local config guarantees zero cost.** The default assigns free models while leaving all provider and integration paths open. Provider-side billing, actual account, current model price, available quotas, server settings, project configuration, and arbitrary executable code still matter. The user must verify real access and usage.

## Control layers

| Layer | What it controls | What it does not control |
|---|---|---|
| Agent prompt / skill | Task scope, evidence, handoffs, human decisions | Actual file/CLI permissions, billing, hard retry budget |
| `permissions` | Agent tool checks: allow, ask, deny, ordered | Arbitrary subprocess/plugin code outside checked tools; provider prices |
| `policies` | Binary provider/integration/skill/MCP/plugin and hard tool restrictions | OS sandbox, exact model price and credential type |
| Model profile helper | Sets explicit role routes and opens provider/account choices | Live discovery, new account provisioning, price enforcement |
| OS / container | Filesystem, network, CPU/memory, process identity | Provider billing unless egress/endpoint actually restricted |
| Provider/account | Entitlements, price, budget, quota, account settings | Local security and correctness |
| Human quality gate | Actual commands and code review | Model confidence is not test proof |

## Permission rules and policies

V2 permissions are an ordered array of `{action, resource, effect}`. The default global rules start `ask` for all operations; read/glob/grep/skill/question are then allowed, shell/edit/external directory explicitly ask, child launch denied. Per-agent rules are appended, so read-only agents deny all then allow specific discovery and prompt for limited Git inspection. The supervisor additionally allows specific child IDs. Write workers cannot delegate. If nothing matches, V2 asks. The configured file path deny policy covers common names, not every possible secret location or encoding. Tool patterns are simple whole-value wildcards, not shell pathname security.

Policies are binary. `provider.use` restricts provider IDs; `integration.use` differentiates signed-out/base integration from account identities; `integration.connect` limits `/connect`; `mcp.use`, `skill.use`, and `plugin.use` restrict named extensions; `tool.use` hard-blocks permission checks for matching resources. The shipped global policy uses wildcard allows for `provider.use`, `integration.use`, and `integration.connect`, including custom providers and connected accounts. Other security policies remain unchanged. Global wildcard allows override project routing denies; system/Console policy can still supersede them. Older V2 versions may silently ignore newer policies; this repository requires >=2.2.6. Check actual logs for invalid policies—a statement can be dropped, with the remaining rules still in effect. Validate against your installed version and verify negative behavior before meaningful data or requests.

A policy deny beats an ordinary allow or saved approval. Machine/system and Console policies may override these user-level entries, and a global policy deny beats project allow. Within one file match order matters. For a read-only role:

```json
{
  "agents": {
    "reviewer": {
      "permissions": [
        {"action": "*", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "*", "effect": "allow"},
        {"action": "glob", "resource": "*", "effect": "allow"},
        {"action": "grep", "resource": "*", "effect": "allow"}
      ]
    }
  }
}
```

This policy is stronger than just blocking `edit`, since shell, MCP and plugin tool actions could also mutate. It still only controls the tools, not arbitrary preinstalled executable code or data disclosure through a cloud inference call. In shipped read-only roles, Git status/diff/log require a human approval; if true read-only execution is mandatory, remove the shell exceptions and use read-only filesystem isolation. For write agents, test scope is described in role instructions; project owners can enforce additional per-path edit rules after adapting real directories. Do not blanket-allow shell to avoid approval prompts.

Example hard deny for a specific sensitive operation within a trusted configuration (merge into current `policies`):

```json
{"policies": [{"action": "tool.use", "resource": "shell:git push *", "effect": "deny"}]}
```

The shipped hard-deny patterns cover ordinary `sudo`, `su`, push, some destructive Git commands, common credential file names, web search/fetch, and image/video generation. They are illustrative guardrails, not a bypass-proof command scanner or egress firewall. Shell programs, wrappers, aliases, environment reads, Git configuration, plugin code, MCP, indirect paths and tests may escape simple pattern checks. User approvals must be meaningful. Never run as root. Never enter private keys into prompts, configs, logs or commands.

## Data and account checklist

Before using any cloud route:

- Is this your code and authorized for the model's service? Does it contain user data, employer IP, secrets, unpublished research or regulated information?
- Is the exact model and account billed at zero or intended subscription allowance? Check *both* input/output and tool/grounding prices, quota, data policies and actual authentication method. Free cloud models can process/log data according to provider terms.
- Keep only the intended provider/account connected. Do not authorize paid credentials implicitly. No secret values in Git, history, prompts, MCP or logs. If a credential was exposed, rotate it and address history.
- Check `/models`, active session and child routes. Verify policy is active before a valuable or private task. Avoid sending a real paid request simply to test a deny.
- Disable unnecessary tools, remote access, scheduled automations, warming and integrations; default does this for several surfaces. Do not expose a server beyond loopback without explicit access control. Review any existing global plugin/MCP config, other config files and managed policies; this repo never deletes unrelated user settings.

For confidential work, use the local profile, Ollama cloud disabled, actual local tags, and enforce no external network beyond the intended local inference path using OS/network isolation. Worktrees are Git isolation only. Rootless containers/read-only mounts/limited host files, least privilege and resource limits can help; do not mount Docker socket, whole home, SSH agent or credential files into untrusted tasks. Avoid privileged containers. Container isolation is not perfect; inspect code and dependencies before execution. Use an isolated copy/VM for unfamiliar projects and test with non-sensitive data.

## Spending and quality controls

- Default Free: signed-out OpenCode model assignments; all providers remain eligible. If catalog changes, stop, re-check or choose local. The helper does not implement automatic paid fallback, but OpenCode may choose another available model.
- Hybrid: explicit ChatGPT sign-in, model choice, no API key; worker and maintenance role model IDs explicitly set to signed-out free. All profiles permit OpenAI and other providers for every role; connected account identity does not prove a subscription, so verify auth. Existing sessions can retain selection.
- Verified-cloud: every provider allowed, exact model is user-verified, free account/budget is externally controlled; don't enable paid credits or an automatic top-up if goal is no additional charges.
- Local: managed model assignments use Ollama; hosted providers remain eligible for manual selection or runtime fallback. Cloud tags and plugins/network still require isolation; measure memory and electricity/time.
- Repair loops are prompt-guided maximum two; `steps` is per model turn, not enforceable global quota. Observe sessions and stop stuck tasks. Actual calls may retry at transport level.
- Use targeted test checks and bounded output, not unbounded logs. Compaction may send summary calls. Disable warming to avoid idle requests. Use tokens/requests/usage dashboards or local GPU measurements; do not claim a percentage reduction without real benchmark.

## Safer workflow with project owners

Start clean branch, review existing changes, plan, delegate bounded edits, inspect tests independently, review diff, ask permission for consequences. Quality gate exact commands via `scripts/gate.py`; passing all specified checks does not prove security or full correctness. The owner—not the model—executes `git push`, merge and release. Avoid autonomous deployment or dependency installs. If a test touches external systems, confirm scope and data first.

Primary references: [Permissions](https://opencode.ai/docs/permissions/), [Policies](https://opencode.ai/docs/policies/), [Providers](https://opencode.ai/docs/providers/), [Models](https://opencode.ai/docs/models/), [Warming](https://opencode.ai/docs/warming/), [Ollama FAQ](https://docs.ollama.com/faq).
