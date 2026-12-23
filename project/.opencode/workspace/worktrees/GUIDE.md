# Worktrees

JSON: `worktree`.

Set a reviewed worktree destination and strategy only when needed. Worktrees are not OS sandboxes; do not put generated worktrees or secrets in this folder by default.

Manager commands: config set /worktree --file FILE. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/config/)
