# Agents

Native directory: `.opencode/agents/`; JSON: `agents`.

Add Markdown agent definitions there or use a reviewed JSON file with `agent add ID --file FILE`. Existing global agents are inherited; a new local agent does not automatically receive delegation permission. Explicitly choose a verified model.

Manager commands: agent list; agent add ID --file FILE. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/agents/)
