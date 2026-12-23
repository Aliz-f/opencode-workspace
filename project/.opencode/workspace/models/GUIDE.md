# Models

JSON: `model`, `default_agent`, `agents.ID.model`, and optional provider model definitions.

The default scaffold inherits global model assignments; it does not pin a model or introduce paid usage. Root model and supervisor should be coordinated. Verify live catalog and billing.

Manager commands: model list; model set ROLE PROVIDER/MODEL; model unset ROLE. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/models/)
