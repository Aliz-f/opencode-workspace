import contextlib
import copy
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import workspace
import gate


def run_quiet(*args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return workspace.main(list(args))


class Routes(unittest.TestCase):
    def setUp(self):
        self.config = workspace.read_json(ROOT / "global/opencode.json")

    def test_default_routes(self):
        self.assertEqual(self.config["model"], "opencode/big-pickle")
        self.assertEqual(self.config["default_agent"], "supervisor")
        for role in (*workspace.ROLES, *workspace.BUILTINS):
            self.assertEqual(self.config["agents"][role]["model"], "opencode/big-pickle")
        self.assertIn(workspace.policy("integration.use", "*", "deny"), self.config["policies"])
        self.assertIn(workspace.policy("integration.use", "opencode", "allow"), self.config["policies"])
        self.assertNotIn(workspace.policy("provider.use", "openai", "allow"), self.config["policies"])
        self.assertFalse(self.config["warming"])

    def test_hybrid_needs_ack_and_model(self):
        with self.assertRaises(ValueError):
            workspace.profile_config(copy.deepcopy(self.config), "hybrid-plus", supervisor="openai/model")
        with self.assertRaises(ValueError):
            workspace.profile_config(copy.deepcopy(self.config), "hybrid-plus", acknowledge=True)

    def test_hybrid_explicit_worker_routes_and_restore(self):
        result = workspace.profile_config(copy.deepcopy(self.config), "hybrid-plus", supervisor="openai/test-model", acknowledge=True)
        self.assertEqual(result["model"], "openai/test-model")
        for name in (*workspace.ROLES, *workspace.BUILTINS):
            target = "openai/test-model" if name == "supervisor" else "opencode/big-pickle"
            self.assertEqual(result["agents"][name]["model"], target)
        self.assertIn(workspace.policy("integration.use", "openai#*", "allow"), result["policies"])
        self.assertNotIn(workspace.policy("integration.use", "openai", "allow"), result["policies"])
        self.assertEqual(workspace.profile_config(result, "free-opencode"), self.config)

    def test_local_and_other_policies_preserved(self):
        result = workspace.profile_config(copy.deepcopy(self.config), "local-ollama")
        self.assertEqual(result["model"], "ollama/qwen3:4b")
        self.assertEqual(result["providers"]["ollama"]["settings"]["baseURL"], "http://127.0.0.1:11434/v1")
        self.assertEqual([r for r in result["policies"] if r["action"] not in workspace.ROUTING_ACTIONS], [r for r in self.config["policies"] if r["action"] not in workspace.ROUTING_ACTIONS])
        self.assertEqual([r["resource"] for r in result["policies"] if r["action"] == "provider.use" and r["effect"] == "allow"], ["ollama"])

    def test_verified_cloud_requires_model_and_ack(self):
        for kw in ({"model": "groq/x"}, {"acknowledge": True}, {"model": "openai/x", "acknowledge": True}):
            with self.assertRaises(ValueError):
                workspace.profile_config(copy.deepcopy(self.config), "verified-cloud", **kw)
        result = workspace.profile_config(copy.deepcopy(self.config), "verified-cloud", model="openrouter/openrouter/free", acknowledge=True)
        self.assertEqual(result["model"], "openrouter/openrouter/free")
        self.assertEqual(result["agents"]["tester"]["model"], result["model"])

    def test_model_switches(self):
        workspace.change_model(self.config, "developer", "opencode/verified-free#test")
        self.assertEqual(self.config["agents"]["developer"]["model"], "opencode/verified-free#test")
        self.assertEqual(self.config["model"], "opencode/big-pickle")
        workspace.change_model(self.config, "supervisor", "opencode/another-free")
        self.assertEqual(self.config["model"], "opencode/another-free")
        workspace.change_model(self.config, "all", "opencode/verified-free")
        self.assertTrue(all(x["model"] == "opencode/verified-free" for x in self.config["agents"].values()))
        for model in ("invalid", "openai/model", "opencode/model#variant"):
            with self.assertRaises(ValueError):
                workspace.change_model(self.config, "all", model)

    def test_set_model_disallowed_billing(self):
        workspace.profile_config(self.config, "hybrid-plus", supervisor="openai/test-model", acknowledge=True)
        with self.assertRaises(ValueError):
            workspace.change_model(self.config, "tester", "openai/test-model")


class Installation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.dest = self.root / "global"

    def test_dry_run_and_install_idempotence(self):
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global", "--dry-run"), 0)
        self.assertFalse(self.dest.exists())
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global"), 0)
        installed = sorted(p.relative_to(self.dest) for p in self.dest.rglob("*") if p.is_file())
        self.assertIn(pathlib.Path("commands/team-feature.md"), installed)
        self.assertIn(pathlib.Path("skills/verification/SKILL.md"), installed)
        self.assertFalse(any(p.name == "README.md" for p in installed))
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global"), 0)
        self.assertFalse((self.dest / ".workspace-backups").exists())

    def test_install_existing_file_never_partially_writes(self):
        self.dest.mkdir()
        x = self.dest / "AGENTS.md"
        x.write_text("my personal settings")
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global"), 1)
        self.assertEqual(x.read_text(), "my personal settings")
        self.assertFalse((self.dest / "opencode.json").exists())
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global", "--replace"), 0)
        backups = list((self.dest / ".workspace-backups").glob("*/AGENTS.md"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "my personal settings")

    def test_jsonc_collision(self):
        self.dest.mkdir()
        (self.dest / "opencode.jsonc").write_text("{}")
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global", "--replace"), 1)
        self.assertFalse((self.dest / "opencode.json").exists())

    def test_symlink_not_overwritten(self):
        outside = self.root / "outside"
        outside.mkdir()
        self.dest.symlink_to(outside, target_is_directory=True)
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global"), 1)
        self.assertEqual(list(outside.iterdir()), [])

    def test_model_update_backup_preserves_other_config(self):
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "install-global"), 0)
        before = workspace.read_json(self.dest / "opencode.json")
        self.assertEqual(run_quiet("--config-dir", str(self.dest), "set-model", "tester", "opencode/test-free"), 0)
        after = workspace.read_json(self.dest / "opencode.json")
        self.assertEqual(after["agents"]["tester"]["model"], "opencode/test-free")
        self.assertEqual(after["permissions"], before["permissions"])
        backup, = (self.dest / ".workspace-backups").glob("*/opencode.json")
        self.assertEqual(workspace.read_json(backup), before)

    def test_project_install_and_collision(self):
        project = self.root / "project"
        project.mkdir()
        self.assertEqual(run_quiet("init-project", str(project)), 0)
        self.assertTrue((project / ".opencode/skills/project-context/SKILL.md").exists())
        self.assertTrue((project / ".opencode/commands/project-check.md").exists())
        self.assertFalse((project / "README.md").exists())
        (project / "AGENTS.md").write_text("owner content")
        self.assertEqual(run_quiet("init-project", str(project)), 1)
        self.assertEqual((project / "AGENTS.md").read_text(), "owner content")
        nested = self.root / "nested"
        (nested / ".opencode").mkdir(parents=True)
        (nested / ".opencode/opencode.json").write_text("{}")
        self.assertEqual(run_quiet("init-project", str(nested)), 1)


class Gate(unittest.TestCase):
    def test_pass_fail_and_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)
            py = shlex_quote(sys.executable)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(gate.main(["--cwd", tmp, "--check", f'{py} -c "import sys; sys.exit(0)"']), 0)
                self.assertEqual(gate.main(["--cwd", tmp, "--check", f'{py} -c "import sys; sys.exit(7)"', "--check", f'{py} -c "from pathlib import Path; Path(\'not-run\').touch()"']), 1)
                self.assertFalse((p / "not-run").exists())


def shlex_quote(s):
    import shlex
    return shlex.quote(s)


if __name__ == "__main__":
    unittest.main()
