"""Regression tests for the owner-side V2 workspace management CLI."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import workspace


class ManagerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.global_dir = self.root / "global"
        self.global_file = self.global_dir / "opencode.json"
        self.project = self.root / "project"
        self.project.mkdir()
        self.project_file = self.project / "opencode.json"
        self.assertEqual(self.call("install-global")[0], 0)

    def call(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = workspace.main(["--config-dir", str(self.global_dir), *map(str, args)])
        return code, out.getvalue(), err.getvalue()

    def scoped(self, *args):
        return self.call("--project", self.project, *args)

    def value(self, data, name="input.json"):
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def mutate(self, *args, project=False, expected=0):
        result = (self.scoped if project else self.call)(*args, "--acknowledge-risk")
        self.assertEqual(result[0], expected, result)
        return result

    def test_agent_json_crud_preserves_global(self):
        before = self.global_file.read_bytes()
        source = self.value({"description": "Review", "system": "Read code."})
        self.assertEqual(self.scoped("agent", "add", "custom", "--file", source)[0], 1)
        self.assertEqual(self.scoped("agent", "add", "custom", "--file", source, "--dry-run")[0], 0)
        self.assertFalse(self.project_file.exists())
        self.mutate("agent", "add", "custom", "--file", source, project=True)
        config = workspace.read_json(self.project_file)
        self.assertEqual(config["agents"]["custom"]["model"], "opencode/big-pickle")
        self.assertEqual(config["agents"]["custom"]["mode"], "subagent")
        self.mutate("agent", "edit", "custom", "--file", self.value({"steps": 4}), project=True)
        self.assertEqual(workspace.read_json(self.project_file)["agents"]["custom"]["system"], "Read code.")
        self.assertEqual(self.scoped("agent", "set-model", "custom", "google/sample")[0], 1)
        self.assertEqual(self.scoped("agent", "set-model", "custom", "google/sample", "--acknowledge-billing")[0], 0)
        self.mutate("agent", "remove", "custom", project=True)
        self.assertNotIn("custom", workspace.read_json(self.project_file)["agents"])
        self.assertEqual(self.global_file.read_bytes(), before)

    def test_markdown_and_skill_restore(self):
        skill = self.root / "SKILL.md"
        skill.write_text("---\nname: Project Helper\ndescription: Help with tasks\n---\n\nRead docs.\n")
        self.mutate("skill", "add", "helper", "--file", skill, project=True)
        destination = self.project / ".opencode/skills/helper/SKILL.md"
        self.assertEqual(destination.read_bytes(), skill.read_bytes())
        self.assertIn("helper", self.scoped("skill", "list")[1])
        self.mutate("skill", "remove", "helper", project=True)
        self.assertFalse(destination.exists())
        records = self.scoped("backup", "list")[1].splitlines()
        backup = records[-2].split()[0]
        self.mutate("backup", "restore", backup, project=True)
        self.assertEqual(destination.read_bytes(), skill.read_bytes())
        self.assertEqual(self.call("backup", "restore", backup, "--acknowledge-risk")[0], 1)

    def test_mcp_disabled_by_default_and_independent_enable(self):
        source = self.value({"type": "local", "command": ["echo", "demo"], "disabled": False})
        self.mutate("mcp", "add", "sample", "--file", source)
        self.assertTrue(workspace.read_json(self.global_file)["mcp"]["servers"]["sample"]["disabled"])
        self.mutate("mcp", "enable", "sample")
        self.assertFalse(workspace.read_json(self.global_file)["mcp"]["servers"]["sample"]["disabled"])
        self.mutate("mcp", "disable", "sample")
        self.mutate("mcp", "remove", "sample")
        self.assertEqual(workspace.read_json(self.global_file)["mcp"]["servers"], {})

    def test_config_merge_pointer_export_and_backup_conflict(self):
        before = workspace.read_json(self.global_file)
        self.mutate("config", "import", "--file", self.value({"agents": {"reviewer": {"steps": 7}}}))
        after = workspace.read_json(self.global_file)
        self.assertEqual(after["agents"]["reviewer"]["model"], before["agents"]["reviewer"]["model"])
        self.assertEqual(after["policies"], before["policies"])
        record = self.call("backup", "list")[1].splitlines()[0].split()[0]
        self.mutate("config", "set", "/agents/reviewer/steps", "--file", self.value(8))
        self.assertEqual(self.call("backup", "restore", record, "--acknowledge-risk")[0], 1)
        self.mutate("backup", "restore", record, "--replace")
        self.assertEqual(workspace.read_json(self.global_file), before)
        export = self.root / "export.json"
        self.assertEqual(self.call("config", "export", "--output", export)[0], 0)
        self.assertEqual(export.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.call("config", "export", "--output", export)[0], 1)
        self.assertNotIn("opencode/big-pickle", self.call("config", "show")[1])

    def test_ordered_rules_and_plugin(self):
        before = workspace.read_json(self.global_file)
        rule = self.value({"action": "skill.use", "resource": "demo", "effect": "deny"})
        self.mutate("policy", "add", "--file", rule)
        index = len(before["policies"])
        self.mutate("policy", "edit", str(index), "--file", self.value({"action": "skill.use", "resource": "demo", "effect": "allow"}))
        self.mutate("policy", "remove", str(index))
        self.assertEqual(workspace.read_json(self.global_file)["policies"], before["policies"])
        self.mutate("permission", "add", "--file", self.value({"action": "read", "resource": "demo", "effect": "ask"}))
        self.mutate("plugin", "add", "--file", self.value("example-plugin@1.2.3"))
        self.assertIn("example-plugin", self.call("plugin", "list")[1])
        self.mutate("plugin", "remove", "0")

    def test_provider_command_workflow_and_registry(self):
        self.mutate("provider", "add", "custom", "--file", self.value({"name": "Custom"}), project=True)
        self.mutate("workflow", "add", "delivery", "--file", self.value({"template": "Plan and verify", "agent": "supervisor"}), project=True)
        self.assertIn("delivery", self.scoped("command", "list")[1])
        self.assertEqual(self.call("project", "add", "demo", self.project)[0], 0)
        self.assertIn(str(self.project), self.call("project", "list")[1])
        self.assertIn("delivery", self.call("--project-id", "demo", "workflow", "list")[1])
        self.assertEqual(self.call("project", "remove", "demo")[0], 0)
        self.assertTrue(self.project_file.exists())

    def test_reject_jsonc_and_symlink_and_traversal(self):
        self.project_file.with_suffix(".jsonc").write_text("{}")
        self.assertEqual(self.scoped("config", "set", "/model", "--file", self.value("opencode/demo"), "--acknowledge-risk")[0], 1)
        self.project_file.with_suffix(".jsonc").unlink()
        outside = self.root / "outside"
        outside.mkdir()
        (self.project / ".opencode").symlink_to(outside, target_is_directory=True)
        skill = self.root / "skill.md"
        skill.write_text("---\nname: Example\ndescription: Example\n---\nBody")
        self.mutate("skill", "add", "x", "--file", skill, project=True, expected=1)
        self.assertEqual(list(outside.iterdir()), [])
        self.mutate("skill", "add", "../escape", "--file", skill, project=True, expected=1)

    def test_project_profile_preserves_policy_and_global(self):
        before = self.global_file.read_bytes()
        self.project_file.write_text(json.dumps({"policies": [{"action": "skill.use", "resource": "x", "effect": "deny"}], "instructions": ["README.md"]}))
        initial = workspace.read_json(self.project_file)
        self.assertEqual(self.scoped("profile", "free-opencode", "--dry-run")[0], 0)
        self.assertEqual(workspace.read_json(self.project_file), initial)
        self.assertEqual(self.scoped("profile", "free-opencode")[0], 0)
        result = workspace.read_json(self.project_file)
        self.assertEqual(result["policies"], initial["policies"])
        self.assertEqual(result["instructions"], initial["instructions"])
        self.assertEqual(result["model"], "opencode/big-pickle")
        self.assertEqual(self.global_file.read_bytes(), before)

    def test_doctor_and_interactive(self):
        self.assertIn("PASS", self.call("doctor")[1])
        with patch("builtins.input", side_effect=["0"]):
            self.assertEqual(self.call("interactive")[0], 0)
        with patch("builtins.input", side_effect=["1", "show", "0"]):
            self.assertIn("Selected config", self.call("interactive")[1])

    def test_schema_rejects_bad_mutation(self):
        # Minimal local JSON schema fixture checks actual schema enforcement without network.
        schema = self.value({"type": "object", "properties": {"model": {"type": "string"}}}, "schema.json")
        before = self.global_file.read_bytes()
        self.assertEqual(self.call("--schema-file", schema, "config", "set", "/model", "--file", self.value(5), "--acknowledge-risk")[0], 1)
        self.assertEqual(self.global_file.read_bytes(), before)

    def test_skill_directory_import_and_removal_preserve_resources(self):
        source = self.root / "source"
        source.mkdir()
        (source / "SKILL.md").write_text("---\nname: Resource Skill\ndescription: Read resources\n---\nBody")
        (source / "references").mkdir()
        (source / "references/docs.md").write_text("resource")
        result = self.scoped("skill", "add", "resources", "--file", source, "--dry-run")
        self.assertEqual(result[0], 0, result)
        self.assertFalse((self.project / ".opencode").exists())
        self.mutate("skill", "add", "resources", "--file", source, project=True)
        dest = self.project / ".opencode/skills/resources"
        self.assertEqual((dest / "references/docs.md").read_text(), "resource")
        self.mutate("skill", "remove", "resources", project=True)
        self.assertFalse((dest / "SKILL.md").exists())
        self.assertTrue((dest / "references/docs.md").exists())

    def test_markdown_agent_model_and_global_unset(self):
        source = self.root / "agent.md"
        source.write_text("---\ndescription: Custom reviewer\nmode: subagent\n---\nRead the code.")
        self.mutate("agent", "add", "custom", "--markdown", "--file", source)
        self.assertIn("custom", self.call("agent", "list")[1])
        self.assertEqual(self.call("agent", "set-model", "custom", "opencode/big-pickle")[0], 0)
        self.assertIn("custom", workspace.read_json(self.global_file)["agents"])
        self.mutate("model", "unset", "custom")
        self.assertNotIn("custom", workspace.read_json(self.global_file)["agents"])
        self.assertTrue((self.global_dir / "agents/custom.md").exists())

    def test_profile_respects_explicit_global_deny(self):
        config = workspace.read_json(self.global_file)
        config["policies"].append({"action": "provider.use", "resource": "openai", "effect": "deny"})
        self.global_file.write_text(json.dumps(config))
        before = self.global_file.read_bytes()
        result = self.scoped("profile", "hybrid-plus", "--supervisor-model", "openai/example", "--acknowledge-billing")
        self.assertEqual(result[0], 1)
        self.assertFalse(self.project_file.exists())
        self.assertEqual(self.global_file.read_bytes(), before)

    def test_backup_integrity_and_scope(self):
        self.mutate("config", "set", "/agents/reviewer/steps", "--file", self.value(5))
        record = next((self.global_dir / ".workspace-backups/manager").glob("*/*/original"))
        record.write_text("tampered")
        before = self.global_file.read_bytes()
        self.mutate("backup", "restore", record.parent.name, expected=1)
        self.assertEqual(self.global_file.read_bytes(), before)

    def test_cli_subprocess(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/workspace.py"), "--config-dir", str(self.global_dir), "--global", "agent", "list"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("supervisor", result.stdout)


if __name__ == "__main__":
    unittest.main()
