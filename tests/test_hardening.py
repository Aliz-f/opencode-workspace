"""Offline behavior checks for scope, routing, safe upgrades and independent evidence."""
import contextlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import workspace
import gate


def output(call, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
        code = call(list(args))
    return code, out.getvalue(), err.getvalue()


class WorkspaceHardening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.global_dir = self.root / "global"
        self.project = self.root / "project"
        self.project.mkdir()
        self.assertEqual(self.run_ws("install-global")[0], 0)
        self.global_file = self.global_dir / "opencode.json"
        self.project_file = self.project / "opencode.json"

    def run_ws(self, *args):
        return output(workspace.main, "--config-dir", str(self.global_dir), *args)

    def run_project(self, *args):
        return self.run_ws("--project", str(self.project), *args)

    def write_project(self, obj):
        self.project_file.write_text(json.dumps(obj))

    def test_keep_config_upgrade_preserves_exact_bytes_and_extra_files(self):
        original = self.global_file.read_bytes() + b"\n"
        self.global_file.write_bytes(original)
        extra = self.global_dir / "skills/custom/SKILL.md"
        extra.parent.mkdir(parents=True)
        extra.write_text("custom")
        supervisor = self.global_dir / "agents/supervisor.md"
        supervisor.write_text("old")
        self.assertEqual(self.run_ws("install-global", "--keep-config", "--replace", "--dry-run")[0], 0)
        self.assertEqual(supervisor.read_text(), "old")
        self.assertEqual(self.run_ws("install-global", "--keep-config", "--replace")[0], 0)
        self.assertEqual(supervisor.read_text(), (ROOT / "global/agents/supervisor.md").read_text())
        self.assertEqual(self.global_file.read_bytes(), original)
        self.assertEqual(extra.read_text(), "custom")
        backup, = (self.global_dir / ".workspace-backups").glob("*/agents/supervisor.md")
        self.assertEqual(backup.read_text(), "old")

    def test_keep_config_supports_existing_jsonc_without_replacing(self):
        self.global_file.rename(self.global_file.with_suffix(".jsonc"))
        self.assertEqual(self.run_ws("install-global", "--keep-config", "--replace")[0], 0)
        self.assertFalse(self.global_file.exists())

    def test_project_set_and_unset_preserve_global_and_unrelated_fields(self):
        original = self.global_file.read_bytes()
        config = {"instructions": ["README.md"], "agents": {"tester": {"steps": 17}, "custom": {"description": "Review API"}}, "mcp": {"servers": {}}}
        self.write_project(config)
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free", "--dry-run")[0], 0)
        self.assertEqual(workspace.read_json(self.project_file), config)
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free")[0], 0)
        self.assertEqual(self.run_project("set-model", "custom", "opencode/test-free")[0], 0)
        code, stdout, _ = self.run_project("models")
        self.assertEqual(code, 0)
        self.assertIn("opencode/test-free", stdout)
        self.assertIn("[Project:", stdout)
        self.assertIn("[Global:", stdout)
        self.assertIn("not effective runtime", stdout)
        self.assertEqual(self.run_project("unset-model", "tester")[0], 0)
        self.assertEqual(self.run_project("unset-model", "custom")[0], 0)
        self.assertEqual(workspace.read_json(self.project_file), config)
        self.assertEqual(self.global_file.read_bytes(), original)
        self.assertFalse((self.project / ".workspace-backups").exists())
        self.assertTrue(list((self.global_dir / ".workspace-backups/project-routes").glob("*/opencode.json")))

    def test_project_supervisor_and_default_set_unset(self):
        self.assertEqual(self.run_project("set-model", "supervisor", "opencode/test-free")[0], 0)
        config = workspace.read_json(self.project_file)
        self.assertEqual(config["model"], config["agents"]["supervisor"]["model"])
        self.assertEqual(self.run_project("unset-model", "supervisor")[0], 0)
        self.assertNotIn("model", workspace.read_json(self.project_file))
        self.assertNotIn("supervisor", workspace.read_json(self.project_file)["agents"])

    def test_global_deny_cannot_be_lifted_by_project(self):
        self.write_project({"policies": [workspace.policy("provider.use", "openai", "allow")]})
        before = self.project_file.read_bytes()
        self.assertEqual(self.run_project("set-model", "supervisor", "openai/test", "--acknowledge-billing")[0], 1)
        self.assertEqual(self.project_file.read_bytes(), before)
        config = workspace.read_json(self.global_file)
        config["policies"].append(workspace.policy("provider.use", "opencod?", "deny"))
        self.global_file.write_text(json.dumps(config))
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free")[0], 1)

    def test_hybrid_ack_required_and_project_override_shown(self):
        self.assertEqual(self.run_ws("profile", "hybrid-plus", "--supervisor-model", "openai/test", "--acknowledge-billing")[0], 0)
        self.assertEqual(self.run_project("set-model", "supervisor", "openai/test")[0], 1)
        self.assertEqual(self.run_project("set-model", "supervisor", "openai/test", "--acknowledge-billing")[0], 0)
        self.assertEqual(self.run_project("profile", "free-opencode")[0], 1)

    def test_refuse_home_and_symlink_on_project_install_and_routes(self):
        self.assertEqual(self.run_ws("init-project", str(Path.home()), "--dry-run")[0], 1)
        outside = self.root / "outside.json"
        outside.write_text("{}")
        self.project_file.symlink_to(outside)
        self.assertEqual(self.run_project("set-model", "tester", "opencode/safe")[0], 1)
        self.assertEqual(outside.read_text(), "{}")

    def test_project_optional_hybrid_keeps_global_free(self):
        self.assertEqual(self.run_ws("profile", "hybrid-plus", "--free-default")[0], 1)
        self.assertEqual(self.run_ws("profile", "local-ollama", "--free-default")[0], 1)
        self.assertEqual(self.run_ws("profile", "hybrid-plus", "--free-default", "--supervisor-model", "openai/test", "--acknowledge-billing")[0], 1)
        self.assertEqual(self.run_ws("profile", "hybrid-plus", "--free-default", "--acknowledge-billing")[0], 0)
        config = workspace.read_json(self.global_file)
        self.assertEqual(config["model"], "opencode/big-pickle")
        self.assertTrue(all(x["model"] == "opencode/big-pickle" for x in config["agents"].values()))
        self.assertEqual(workspace.provider_decision(config, "openai"), "allow")
        self.assertEqual(self.run_project("set-model", "supervisor", "openai/test", "--acknowledge-billing")[0], 0)
        self.assertEqual(self.run_ws("profile", "free-opencode")[0], 0)
        code, stdout, _ = self.run_project("models")
        self.assertEqual(code, 0)
        self.assertIn("DENIED by global JSON provider policy", stdout)

    def test_project_extension_upgrade_keeps_owner_files(self):
        (self.project / "AGENTS.md").write_text("owner instructions")
        self.project_file.write_text('{"model":"opencode/custom"}')
        self.assertEqual(self.run_ws("init-project", str(self.project), "--keep-project-files", "--replace")[0], 0)
        self.assertEqual((self.project / "AGENTS.md").read_text(), "owner instructions")
        self.assertEqual(self.project_file.read_text(), '{"model":"opencode/custom"}')
        self.assertTrue((self.project / ".opencode/commands/project-check.md").exists())

    def test_unknown_role_rejected_without_write(self):
        self.assertEqual(self.run_project("set-model", "typo", "opencode/test-free")[0], 1)
        self.assertFalse(self.project_file.exists())

    def test_jsonc_collision_or_ambiguous_location_never_writes(self):
        self.project_file.with_suffix(".jsonc").write_text("{}")
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free")[0], 1)
        self.assertFalse(self.project_file.exists())
        self.project_file.with_suffix(".jsonc").unlink()
        self.write_project({})
        dot = self.project / ".opencode"
        dot.mkdir()
        (dot / "opencode.json").write_text("{}")
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free")[0], 1)
        self.assertEqual(workspace.read_json(self.project_file), {})

    def test_nested_config_precedence_and_existing_location(self):
        ancestor = self.root / ".opencode"
        ancestor.mkdir()
        (ancestor / "opencode.json").write_text('{"agents":{"tester":{"model":"opencode/ancestor"}}}')
        self.write_project({"agents": {"tester": {"model": "opencode/direct"}}})
        code, stdout, _ = self.run_project("models")
        self.assertEqual(code, 0)
        self.assertIn("opencode/ancestor", stdout)
        self.assertNotIn("opencode/direct", stdout)
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free")[0], 1)
        self.project_file.unlink()
        self.assertEqual(self.run_project("set-model", "tester", "opencode/test-free")[0], 0)
        self.assertTrue((self.project / ".opencode/opencode.json").exists())
        self.assertFalse(self.project_file.exists())

    def test_profile_dry_run_does_not_change_config(self):
        before = self.global_file.read_bytes()
        self.assertEqual(self.run_ws("profile", "local-ollama", "--dry-run")[0], 0)
        self.assertEqual(self.global_file.read_bytes(), before)
        self.assertFalse((self.global_dir / ".workspace-backups").exists())

    def test_preflight_non_git_and_root(self):
        code, text, _ = self.run_project("preflight")
        self.assertEqual(code, 1)
        self.assertIn("BLOCKED", text)
        self.assertEqual(self.run_project("preflight", "--allow-no-git")[0], 0)
        self.assertEqual(self.run_ws("--project", str(Path.home()), "preflight", "--allow-no-git")[0], 1)
        self.assertEqual(self.run_ws("--project", "/", "preflight", "--allow-no-git")[0], 1)

    def test_preflight_git_root_and_dirty_state(self):
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        (self.project / "AGENTS.md").write_text("- Test: TODO\n")
        code, stdout, _ = self.run_project("preflight")
        self.assertEqual(code, 0)
        self.assertIn("DIRTY", stdout)
        self.assertIn("1 TODO", stdout)
        self.assertIn("no commit yet", stdout)
        nested = self.project / "nested"
        nested.mkdir()
        self.assertEqual(self.run_ws("--project", str(nested), "preflight")[0], 1)


class GateEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.report = self.root / "report.json"
        self.py = shlex.quote(sys.executable)

    def run_gate(self, *checks, extra=()):
        args = ["--cwd", str(self.root), "--report", str(self.report), *extra]
        for check in checks:
            args += ["--check", check]
        return output(gate.main, *args)

    def test_pass_report(self):
        self.assertEqual(self.run_gate(f'{self.py} -c "pass"')[0], 0)
        report = json.loads(self.report.read_text())
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["checks"][0]["exit_code"], 0)

    def test_failure_report_preserves_not_run(self):
        self.assertEqual(self.run_gate(f'{self.py} -c "raise SystemExit(7)"', f'{self.py} -c "pass"')[0], 1)
        report = json.loads(self.report.read_text())
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"][0]["exit_code"], 7)
        self.assertEqual(report["checks"][1]["status"], "NOT RUN")

    def test_command_not_found_is_blocked(self):
        self.assertEqual(self.run_gate("nonexistent-check-tool-8bdaad")[0], 1)
        report = json.loads(self.report.read_text())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(report["checks"][0]["exit_code"])

    def test_timeout_marks_blocked(self):
        self.assertEqual(self.run_gate(f'{self.py} -c "import time; time.sleep(3)"', extra=("--timeout", "1"))[0], 1)
        report = json.loads(self.report.read_text())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["checks"][0]["reason"], "TimeoutExpired")

    def test_existing_report_prevents_commands(self):
        self.report.write_text("keep")
        command = f'{self.py} -c "from pathlib import Path; Path(\'not-run\').touch()"'
        self.assertEqual(self.run_gate(command)[0], 1)
        self.assertFalse((self.root / "not-run").exists())
        self.assertEqual(self.report.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
