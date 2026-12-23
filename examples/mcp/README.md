# MCP: add tools globally or per project

Model Context Protocol lets OpenCode call tools exposed by a local subprocess or remote MCP endpoint. Tools are code or remote services and may read/write data, require credentials, consume quota or cost money. A connection is not proof of safe behavior. This package ships two disabled examples only—`local.example.json` and `remote.example.json`—outside runtime paths. Do not copy entire examples over your config.

## Where to add a server

| Scope | Edit file | Effect |
|---|---|---|
| Global | `~/.config/opencode/opencode.json(c)` (tracked template `global/opencode.json`) | All projects unless replaced or blocked |
| Project | `<repo>/opencode.json(c)` OR `<repo>/.opencode/opencode.json(c)` | That project and descendants |
| Managed | `/etc/opencode/opencode.json(c)` | Machine-wide managed settings; administrator-controlled |

Use V2 **`mcp.servers`** (not the V1 shape). Merge each server by its unique name into the map. A higher-priority project config with the same name replaces the **entire server object**, so repeat required fields if you override it. Use different names for distinct accounts or environments. Server configs are ordinary config; broader `mcp.use` policy can deny the server everywhere. Empty `mcp.servers` does not remove inherited named servers.

## 1. Local MCP server

Example based on the upstream sample server (not a production integration):

```json
{
  "mcp": {
    "servers": {
      "everything-demo": {
        "type": "local",
        "command": ["npx", "-y", "@modelcontextprotocol/server-everything"],
        "disabled": true,
        "codemode": false
      }
    }
  }
}
```

For **global** use add under `mcp.servers` in the global file (review package & pin a version before enabling; `npx -y` can install/run software). For **project-only** use add under `mcp.servers` in the project's config. Use a valid local command, fixed absolute executable for sensitive workflows, and optionally `cwd` (`.` means workspace). Include `environment` only for documented server variables, with references such as `"SERVICE_TOKEN": "{env:SERVICE_TOKEN}"`. Do not send all secrets; local subprocess inherits OpenCode process environment. OAuth/HTTP headers are for remote server config, not stdio. Change `disabled` to false or remove the field only after review. Servers otherwise connect automatically. `codemode: false` exposes native MCP tools directly; default true groups tools via Code Mode. Read upstream docs and test tool support.

The V2 CLI can add a local server with `opencode mcp add everything -- npx -y @modelcontextprotocol/server-everything`; prefer editing the desired scope file for explicit global/project placement and previewing disabled settings first. Inspect `opencode mcp add --help` for release-specific flags. Do not execute a remote package merely to test its existence.

## 2. Remote MCP server (Streamable HTTP)

Example Context7 API-key configuration:

```json
{
  "mcp": {
    "servers": {
      "context7": {
        "type": "remote",
        "url": "https://mcp.context7.com/mcp",
        "disabled": true,
        "oauth": false,
        "headers": {"CONTEXT7_API_KEY": "{env:CONTEXT7_API_KEY}"}
      }
    }
  }
}
```

Check the real vendor URL, access rules, billing, and account restrictions independently. Set `oauth: false` only when an endpoint uses header-based authentication; for OAuth-enabled services omit it and follow the provider login. V2 uses snake_case fields for pre-registered OAuth settings. Keep actual API key in a private environment or credential store. `{env:NAME}` is resolved by the OpenCode server (not necessarily your current TUI client process). For a file substitution use `{file:~/.secrets/key}` in a private local config context; absent variables/files resolve to empty strings. Do not use `$TOKEN` shell expressions inside JSON. For environment changes, V2 shared server has `opencode service set env NAME VALUE` and `opencode service restart`; avoid entering sensitive values in shell history or passing them as plaintext process arguments. Prefer OAuth or a secure environment setup and verify the actual service environment without printing secrets.

## 3. Connect and verify

1. Choose scope and add the reviewed disabled server object. Check JSON/schema validation. Confirm broader policies allow it if applicable.
2. Decide which agent may use the tools. For a read-only role, allow only the exact necessary action after its deny-all rule (see below). Do not grant the entire server write access by default.
3. When ready, enable the server in the actual config. Finish active tasks/restart service if needed and open an approved disposable project.
4. `opencode mcp list` shows connection states. In TUI `/mcps` can connect/disconnect and authenticate. OAuth CLI: `opencode mcp auth <name>`; remove authorization with `opencode mcp logout <name>`.
5. Test one harmless read-only operation and observe the actual tool name, output and account. A successful connection is not a completed tool call. Monitor server quota and provider usage. Disable or delete server definition to disconnect permanently; disconnecting in the UI is not a persistent config change.

## 4. Permissions and hard policies

A server named `context7` exposes normalized actions such as `context7_<tool>`; exact names depend on its tools. Wildcards are whole-value matches. A read-only reviewer starts deny-all, so a connection alone does not grant tool use. Example per-agent permission (replace with exact observed read-only action when possible):

```json
{
  "agents": {
    "developer": {
      "permissions": [
        {"action": "context7_*", "resource": "*", "effect": "ask"}
      ]
    }
  }
}
```

Do not give a security/reviewer agent an MCP action that can modify remote state; a read-only role is only as safe as its allowed tools. For strict hard-block across repos:

```json
{
  "policies": [
    {"action": "mcp.use", "resource": "context7", "effect": "deny"}
  ]
}
```

Add to existing policy array: do not replace unrelated provider/spending rules. `mcp.use` policy blocks server use independent of ordinary agent permissions, `tool.use` can block a named tool. If using a deny-all MCP policy with allow exceptions, global allow/deny precedence may affect project controls; test the effective policy. The shipped config has no active servers and does not impose a global all-MCP deny so you can add project servers; most unknown tool actions ask, read-only roles deny them. Project config can still start a server automatically. Review untrusted repos before launch.

## 5. Common failures

| Problem | Check |
|---|---|
| Server absent | `mcp.servers` V2 nesting, correct config scope, `disabled`, policy, effective config |
| Command not found | executable path, package manager, working directory, OpenCode server user/PATH |
| Unauthorized | actual service environment, OAuth account, token scopes, remote URL; never print token |
| Tool not visible | role permission, tool normalization, Code Mode vs native tools, provider tool support |
| Duplicate or wrong account | full server-object replacement by name, unique IDs, OAuth name/account |
| Context explosion | enable only necessary servers/tools; consider small outputs or no MCP for local models |

Official source: [MCP servers](https://opencode.ai/docs/mcp-servers/), [Permissions](https://opencode.ai/docs/permissions/), [Policies](https://opencode.ai/docs/policies/). Example files are schema-valid but intentionally disabled and not live-connected during repository validation.

For corresponding scoped CLI commands, dry-runs and backups, see the [Workspace Manager guide](../../docs/workspace-manager.md).
