# Validation

Workspace helper checks: doctor, preflight, validate.py and gate.py.

Run project preflight and approved project checks before declaring success. Static schema validation is not runtime account/model or permission verification. Never run arbitrary untrusted project code.

Manager commands: doctor; preflight. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/config/)
