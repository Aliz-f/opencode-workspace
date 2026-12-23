# Skills: reusable engineering procedures

A Skill is a small, discoverable instruction package the agent can load when relevant. Unlike `AGENTS.md`, the whole body is not necessarily injected into every step. Unlike a command, a skill specifies how to perform a recurring task. Unlike a role, a skill does not define a model. Unlike a permission, it cannot enforce a security boundary.

## Included skills

| Skill ID | When to use |
|---|---|
| `team-delivery` | Orchestrating the team, handoffs, independent evidence, repair budget |
| `debugging` | Reproducing failure and diagnosing root cause |
| `verification` | Designing behavioral tests and recording actual results |
| `review-evidence` | Review with concrete findings and acceptance criteria |
| `security-review` | Defensive local security/privacy review |
| `documentation-quality` | Reliable setup instructions, examples and maintenance docs |

Use a skill directly by mentioning `@verification` in a prompt, or ask a role to use it; the agent may discover it by its description. Check session trace/tool calls to confirm it was loaded. The file's directory name determines its skill ID; the frontmatter `name` is a display label. Use unique lowercase kebab-case names.

## Add globally

For reuse across all projects:

```bash
mkdir -p ~/.config/opencode/skills/release-checklist
```

Create `~/.config/opencode/skills/release-checklist/SKILL.md`:

```markdown
---
name: release-checklist
description: Use when preparing and validating a release candidate without publishing it.
---

# Release checklist
1. Read the project's documented release process and versioning rules.
2. Review the changelog and compatibility impact.
3. Run the existing approved build and test commands; record exits.
4. Return missing checks and a proposed release plan for human approval.
5. Do not tag, publish, push, or deploy automatically.
```

For version-controlled reuse in this workspace, create the same folder and `SKILL.md` beneath `global/skills/`, commit it after checking for secrets, then run `install-global --dry-run` followed by install. If updating an installed skill with local changes, merge or explicitly replace after inspecting the backup. Do not copy explanatory README files into a skill source root; root Markdown can itself be discovered as a skill in V2.

## Add to one project

```bash
cd ~/dev/my-project
mkdir -p .opencode/skills/domain-validation
```

Create `.opencode/skills/domain-validation/SKILL.md` with domain-specific validation instructions. Put any supporting reference files beside that `SKILL.md` and tell the agent when to read them. The agent sees metadata and a sample of supporting paths, not all contents automatically.

```text
.opencode/skills/
  domain-validation/
    SKILL.md
    examples.md
    checklist.md
```

If `domain-validation` exists globally too, the usual project discovery overrides that skill ID. Be deliberate about same IDs. OpenCode also reads compatibility locations (`.claude/skills`, `.agents/skills`, and their global equivalents); check duplicates when upgrading.

## Additional skill sources

Use `skills` in global or project `opencode.json(c)` to supplement native locations:

```json
{
  "skills": ["~/shared/opencode-skills", "./team-skills"]
}
```

`~/` resolves to the current user's home; relative paths resolve from the **active working directory** (not the JSON file). All discovered skill source arrays are combined. HTTP catalogs are supported but not enabled by default here—review and trust their contents before adding a URL. Explicit sources register after native sources and may supersede them; inspect the exact loaded skill before relying on its instructions.

## Frontmatter, discovery and access

`name` and `description` are recommended; description tells the model when a skill should be loaded. Set `metadata` → `opencode/autoinvoke: false`, or `disable-model-invocation: true`, if you want to hide it from the advertised list while still permitting explicit invocation. Check the V2 docs for precedence if both are set.

To permit only certain skills for a role, append ordered permissions to the agent. Example:

```json
{
  "agents": {
    "reviewer": {
      "permissions": [
        {"action": "skill", "resource": "*", "effect": "deny"},
        {"action": "skill", "resource": "review-evidence", "effect": "allow"}
      ]
    }
  }
}
```

Use `skill.use` policy to deny a skill more broadly. Policies are binary and cannot be undone by narrower project settings. Do not put secret values, privileged API tokens, private source excerpts or executable downloads in a skill. Frontmatter does not grant filesystem access; permissions apply when the skill tries to use tools.

## Smoke test a new skill

1. Check that the ID matches the directory and frontmatter includes a description.
2. Start a new session in a disposable project and invoke `@your-skill-id` for a read-only task.
3. Confirm the trace uses that ID and follows expected constraints. Test duplicate global/project IDs deliberately.
4. Check for access denials and missing supporting files. Do not weaken global policies just to make a skill load.
5. Update the relevant README description so future users know its intended use.

Official reference: [OpenCode Skills V2](https://opencode.ai/docs/skills/). Also see [scope](../../docs/scope-and-customization.md) and [commands](../commands/README.md).

For corresponding scoped CLI commands, dry-runs and backups, see the [Workspace Manager guide](../../docs/workspace-manager.md).
