# Automation

JSON: `automations`, `warming`, `compaction`, `snapshots`.

Inherit existing global behavior. Periodic/background features may spend tokens or execute actions; enable intentionally only. No automation or background request is added by init.

Manager commands: config set /compaction --file FILE. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/config/)
