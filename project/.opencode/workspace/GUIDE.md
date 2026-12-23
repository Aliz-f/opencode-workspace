# Project workspace sections

This directory is an **inert organizational layout** for documentation and reviewed draft files. OpenCode does not load it automatically. Active files live in the five native directories or the project's selected JSON config. Global defaults remain inherited; do not copy global agents or security rules unnecessarily.

Each section has a local guide with its actual config location and supported manager commands. From the workspace checkout use `python3 scripts/workspace.py --project /path/to/project interactive`.

- [agents](agents/GUIDE.md)
- [skills](skills/GUIDE.md)
- [commands](commands/GUIDE.md)
- [plugins](plugins/GUIDE.md)
- [themes](themes/GUIDE.md)
- [mcp](mcp/GUIDE.md)
- [providers](providers/GUIDE.md)
- [models](models/GUIDE.md)
- [profiles](profiles/GUIDE.md)
- [permissions](permissions/GUIDE.md)
- [policies](policies/GUIDE.md)
- [workflows](workflows/GUIDE.md)
- [instructions](instructions/GUIDE.md)
- [references](references/GUIDE.md)
- [worktrees](worktrees/GUIDE.md)
- [tools](tools/GUIDE.md)
- [automation](automation/GUIDE.md)
- [formatting](formatting/GUIDE.md)
- [media-search](media-search/GUIDE.md)
- [config](config/GUIDE.md)
- [backup](backup/GUIDE.md)
- [validation](validation/GUIDE.md)

Never store secrets or actual backups here. A file in this layout does not change runtime behavior until deliberately applied. For full usage see [Workspace Manager](https://github.com/Aliz-f/opencode-workspace/blob/main/docs/workspace-manager.md).
