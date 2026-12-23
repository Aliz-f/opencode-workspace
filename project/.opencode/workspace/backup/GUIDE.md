# Backup

Workspace helper backups live in private global storage, outside the project.

This folder is a guide only; do not put credentials, auth stores, exports or actual backups in Git. Manager backups can be restored by ID; older route/installer backups need manual review.

Manager commands: backup list; backup restore ID. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/config/)
