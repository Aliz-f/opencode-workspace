# Policies

JSON: `policies`.

Binary allow/deny rules have broader-scope precedence. A project cannot lift managed/global denial; broad global wildcard allows may also override project denies. Do not weaken existing security policy to add an extension.

Manager commands: policy list; policy add --file FILE. Run from the workspace checkout with `--project /path/to/project` before the command. Preview mutations and pass the required acknowledgment only after review.

[OpenCode documentation](https://opencode.ai/docs/policies/)
