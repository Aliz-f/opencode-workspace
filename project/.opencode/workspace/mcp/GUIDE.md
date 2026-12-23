# Mcp

JSON: `mcp.servers` and optional `mcp.timeout`.

Store reviewed server definition drafts here. A local definition needs type and command argv; a remote one needs type and URL. The manager adds servers disabled; enable only after checking security and auth.

Manager commands: mcp list; mcp add ID --file FILE; mcp enable ID. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/mcp-servers/)
