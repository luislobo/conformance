import json
from pathlib import Path
import shutil
import tempfile
import unittest

from conformance import check
from gate import run, validate_snapshot


class GateTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        shutil.copytree("examples/payment", self.root, dirs_exist_ok=True)
        self.matrix = self.root / "matrix.json"
        self.java = self.root / "Payment.java"
        config = json.loads(self.matrix.read_bytes())
        for cmd in config["adapters"].values():
            cmd[1] = str(self.root / "adapter.py")
        self.matrix.write_text(json.dumps(config))

    def test_scenarios_miss_future_version(self):
        self.java.write_text(self.java.read_text().replace("seen == current", "seen >= current"))
        self.assertEqual(check(self.matrix), (8, 3))
        with self.assertRaisesRegex(ValueError, "java_equivalent"):
            run(self.matrix)

    def test_stale_source(self):
        evidence = run(self.matrix)
        self.assertEqual(evidence['scenarios']['cases'], 8)
        validate_snapshot(self.matrix, evidence)
        self.java.write_text(self.java.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "Payment.java"):
            validate_snapshot(self.matrix, evidence)

    def test_missing_adapter(self):
        config = json.loads(self.matrix.read_bytes())
        del config["adapters"]["node"]
        self.matrix.write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, "adapter"):
            run(self.matrix)
