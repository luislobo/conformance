import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "cli.py"


class CLITest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.matrix = self.project / "examples/payment/matrix.json"

    def invoke(self, *args, ok=True):
        result = subprocess.run([sys.executable, CLI, *args, "--json"], cwd=self.project,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def test_init_and_discover(self):
        self.assertEqual(self.invoke("discover")["matrices"], [])
        self.invoke("init")
        self.assertEqual(self.invoke("discover")["matrices"][0]["rules"], ["charge"])
        self.matrix.write_text("user edits")
        self.invoke("init", ok=False)
        self.assertEqual(self.matrix.read_text(), "user edits")

    def test_no_implicit_demo_or_level_upgrade(self):
        self.invoke("verify", ok=False)
        self.invoke("init")
        self.assertIn("L6", self.invoke("verify", "--require-level", "6", ok=False)["error"])
        self.invoke("verify", "--rule", "unrelated", ok=False)

    def test_instantiated_profile_and_evidence(self):
        self.invoke("init")
        self.assertEqual(self.invoke("check", self.matrix)["cases"], 8)
        data = self.invoke("verify", "--rule", "charge", "--require-level", "4")
        report = self.project / "run.json"
        report.write_text(json.dumps(data))
        self.assertEqual(self.invoke("report", report)["cases"], 8)
        path = self.matrix.parent / "payment.py"
        path.write_text(path.read_text() + "\n")
        self.assertIn("stale", self.invoke("report", report, ok=False)["error"])

    def test_invalid_arguments(self):
        self.invoke("check", ok=False)
        self.invoke("check", "missing.json", ok=False)

    def test_doctor(self):
        self.assertIn("4.19.0", self.invoke("doctor")["tools"]["lean"])
