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

    def hook(self, workspace=None, execution=0):
        root = workspace if workspace is not None else self.root
        result = subprocess.run(["node", str(HOOK)], input=json.dumps({
            "workspacePaths": [str(root)], "executionNum": execution,
        }), text=True, encoding="utf-8", capture_output=True, timeout=60, check=True)
        return json.loads(result.stdout)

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
        # Install the design test as tracked, not as an affected file.
        self.put("tools/test_check_design_tokens.py", "raise RuntimeError('external assets absent')\n")
        subprocess.run(["git", "add", "tools/test_check_design_tokens.py"], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "commit", "-qm", "fixture"], cwd=self.root, check=True, capture_output=True)
        result = self.hook()
        self.assertEqual(result["status"], "verified")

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
