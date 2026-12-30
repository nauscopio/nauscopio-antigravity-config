"""Offline Stop hook regression fixtures; never modify a real project."""
from pathlib import Path
import json
import os
import sys
import shutil
import subprocess
import tempfile
import unittest

HOOK = Path(__file__).resolve().parents[1] / ".agents/hooks/stop-check.mjs"

@unittest.skipUnless(shutil.which("node") and shutil.which("git") and shutil.which("python"), "Node, Git and Python required")
class StopHookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)

    def put(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def suite(self, name, fail=False, prefix=""):
        self.put(prefix + "tools/test_" + name + ".py", "import unittest\nclass Fixture(unittest.TestCase):\n def test_case(self): self.assertTrue(" + ("False" if fail else "True") + ")\n")

    def background_files(self, *paths):
        # Only the temporary fixture. Leave the selected test inputs visible to Git.
        with (self.root / ".git/info/exclude").open("a", encoding="utf-8") as out:
            for name in paths:
                self.assertTrue((self.root / name).is_file())
                out.write("\n/" + name + "\n")

    def assert_changes(self, *paths):
        status = subprocess.check_output(
            ["git", "--no-optional-locks", "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."],
            cwd=self.root)
        self.assertCountEqual(status.decode().rstrip("\0").split("\0"), ["?? " + p for p in paths])

    def hook(self, workspace=None, execution=0, node_args=()):
        root = workspace if workspace is not None else self.root
        result = subprocess.run(["node", *node_args, str(HOOK)], input=json.dumps({
            "workspacePaths": [str(root)], "executionNum": execution,
        }), text=True, encoding="utf-8", capture_output=True, timeout=60, check=True)
        return json.loads(result.stdout)

    def test_unittest_timeout_ms(self):
        self.suite("validate_local")
        # Observe the actual call without delaying or replacing the Python suite.
        self.put("trace.cjs", """
const cp = require("node:child_process");
const spawn = cp.spawnSync;
cp.spawnSync = (command, args, options) => {
  if (command === "python" && args.includes("unittest")) {
    require("node:fs").appendFileSync(require("node:path").join(__dirname, "timeouts.jsonl"), JSON.stringify(options.timeout) + "\\n");
  }
  return spawn(command, args, options);
};
require("node:module").syncBuiltinESMExports();
""")
        result = self.hook(node_args=("--require", str(self.root / "trace.cjs")))
        self.assertEqual(result["status"], "verified")
        lines = (self.root / "timeouts.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(line) for line in lines], [60000])

    def test_ine_failure_is_reported(self):
        self.put("tools/check_ine_series.py", "# fixture")
        self.suite("check_ine_series", True)
        self.suite("validate_local")
        result = self.hook()
        self.assertEqual(result["decision"], "continue")
        self.assertIn("test_check_ine_series.py", result["reason"])

    def test_design_suite_failure_is_not_accepted(self):
        self.put("tools/check_design_tokens.py", "raise SystemExit(0)\n")
        self.suite("check_design_tokens", True)
        self.suite("validate_local")
        result = self.hook()
        self.assertEqual(result["decision"], "continue")
        self.assertIn("test_check_design_tokens.py", result["reason"])

    def test_retry_limit_is_incomplete(self):
        self.assertEqual(self.hook(execution=3)["status"], "incomplete")

    def test_missing_suite_is_not_success(self):
        self.put("tools/check_design_tokens.py", "raise SystemExit(0)\n")
        result = self.hook()
        self.assertEqual(result["decision"], "continue")
        self.assertIn("Required suite unavailable", result["reason"])

    def test_nested_workspace_detects_failure(self):
        self.suite("validate_local", True, prefix="nested/")
        self.put("nested/tools/validate_local.py", "# fixture\n")
        result = self.hook(workspace=self.root / "nested")
        self.assertEqual(result["decision"], "continue")
        self.assertIn("test_validate_local.py", result["reason"])

    def test_success_and_no_applicable_checks_differ(self):
        self.put("README.md", "fixture")
        self.assertEqual(self.hook()["status"], "not_applicable")
        self.suite("validate_local")
        self.assertEqual(self.hook()["status"], "verified")

    def test_unrelated_tools_do_not_require_design_sources(self):
        self.put("tools/validate_local.py", "# fixture\n")
        self.suite("validate_local")
        self.suite("blogger")
        self.put("tools/test_check_design_tokens.py", "raise RuntimeError('external assets absent')\n")
        self.background_files("tools/test_check_design_tokens.py")
        self.assert_changes("tools/validate_local.py", "tools/test_validate_local.py", "tools/test_blogger.py")
        result = self.hook()
        self.assertEqual(result["status"], "verified")

    def test_reg36_analyzer_alone_selects_blogger(self):
        self.put("tools/validate_local.py", "# fixture")
        self.suite("validate_local")
        self.suite("blogger", fail=True)
        self.background_files("tools/validate_local.py", "tools/test_validate_local.py", "tools/test_blogger.py")
        for rel in ("tools/reg36.mjs", "tools/vendor/acorn-8.19.2/acorn.mjs"):
            with self.subTest(path=rel):
                self.put(rel, "// fixture")
                self.assert_changes(rel)
                result = self.hook()
                self.assertEqual(result["decision"], "continue", result)
                self.assertIn("test_blogger.py", result["reason"])
                (self.root / rel).unlink()

    def test_design_document_requires_actual_checker(self):
        self.put("DESIGN.md", "# fixture")
        self.put("tools/check_design_tokens.py", "raise SystemExit(2)\n")
        self.suite("check_design_tokens")
        result = self.hook()
        self.assertEqual(result["decision"], "continue")
        self.assertIn("Design verification failed or incomplete", result["reason"])

    def test_config_rule_requires_actual_sync_checker(self):
        self.put(".agents/rules/nauscopio-debug-mirrors.md", "# fixture")
        self.put("tools/check_config_sync.py", "raise SystemExit(2)\n")
        self.suite("check_config_sync")
        result = self.hook()
        self.assertEqual(result["decision"], "continue")
        self.assertIn("Config sync verification failed or incomplete", result["reason"])

    def test_removed_workshop_entry_keeps_candidate_checks(self):
        self.put("entrada-original.md", "fixture")
        subprocess.run(["git", "add", "entrada-original.md"], cwd=self.root, check=True)
        (self.root / "entrada-original.md").unlink()
        self.put("tools/check_config_sync.py", "import sys\nraise SystemExit(2 if '--candidate' in sys.argv else 0)\n")
        self.suite("check_config_sync")
        result = self.hook()
        self.assertIn("Config sync verification failed or incomplete", result.get("reason", ""))

    def expect_config_args(self, *args):
        # Fail only for the expected arguments. Verify Stop forwards this exact failure.
        self.put("tools/check_config_sync.py",
                 f"import sys\nraise SystemExit(2 if sys.argv[1:] == {list(args)!r} else 0)\n")
        self.suite("check_config_sync")
        self.background_files("tools/check_config_sync.py", "tools/test_check_config_sync.py")

    def assert_config_failure(self):
        result = self.hook()
        self.assertEqual(result["decision"], "continue", result)
        self.assertIn("Config sync verification failed or incomplete (exit=2)", result.get("reason", ""))

    def test_workshop_proposal_alone_triggers_checks(self):
        self.expect_config_args("--candidate", "--integrity", "entrada-propuesta.md")
        self.put("entrada-propuesta.md", "fixture")
        self.assert_changes("entrada-propuesta.md")
        self.assert_config_failure()

    def test_agents_alone_checks_entry_without_git_integrity(self):
        self.expect_config_args("--entry-only", "AGENTS.md")
        self.put("AGENTS.md", "# malformed")
        self.assert_changes("AGENTS.md")
        self.assert_config_failure()

    def test_agents_and_proposal_are_both_checked(self):
        self.expect_config_args("--candidate", "--integrity", "entrada-propuesta.md", "--entry-only", "AGENTS.md")
        self.put("AGENTS.md", "# malformed")
        self.put("entrada-propuesta.md", "fixture")
        self.assert_changes("AGENTS.md", "entrada-propuesta.md")
        self.assert_config_failure()

    def test_removed_proposal_still_requests_integrity(self):
        name = "entrada-propuesta.md"
        self.put(name, "fixture")
        subprocess.run(["git", "add", name], cwd=self.root, check=True, capture_output=True)
        (self.root / name).unlink()
        self.expect_config_args("--candidate", "--integrity", name)
        self.assert_config_failure()

    def test_sanitized_config_warnings(self):
        self.put("AGENTS.md", "# fixture")
        self.suite("check_config_sync")
        for status in (0, 1):
            self.put("tools/check_config_sync.py",
                     "print('AVISO: Stop deshabilitado en el descriptor archivado')\n"
                     "print('AVISO: CANARY_PRIVATE')\n"
                     f"raise SystemExit({status})\n")
            result = self.hook()
            self.assertEqual(result["decision"], "continue" if status else "stop")
            message = result.get("reason", result.get("note", ""))
            self.assertIn("Stop deshabilitado", message)
            self.assertNotIn("CANARY_PRIVATE", json.dumps(result))

    def test_config_rule_passes_when_sync_checker_passes(self):
        self.put("AGENTS.md", "# fixture")
        self.put("tools/check_config_sync.py", "raise SystemExit(0)\n")
        self.suite("check_config_sync")
        result = self.hook()
        self.assertEqual(result["decision"], "stop")
        self.assertEqual(result["status"], "verified")


class EntornoWindows(unittest.TestCase):
    def test_entorno_despues_de_validar_js(self):
        # Reproduce la variable vacía sin depender de un nombre o de una ruta de usuario.
        program = """
import os, sys, subprocess, unittest
from tools.test_validate_local import ValidateLocalTests
test = ValidateLocalTests('test_module_y_no_ejecucion_js_y_salidas_sin_acceso')
r = unittest.TestResult()
test.run(r)
if not r.wasSuccessful() or r.skipped:
    sys.exit(3)
child = 'import os,sys;sys.exit(0 if os.getenv("NAUSCOPIO_EMPTY_PROBE") == "" else 4)'
sys.exit(subprocess.run([sys.executable,'-B','-c',child]).returncode)
"""
        env = dict(os.environ, NAUSCOPIO_EMPTY_PROBE="")
        result = subprocess.run([sys.executable, "-B", "-c", program], env=env, cwd=Path(__file__).resolve().parents[1],
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, "El proceso hijo debe conservar la variable vacía")


if __name__ == "__main__":
    unittest.main()
