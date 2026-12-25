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

    def test_future_revision_is_rejected_by_scenarios_and_proof(self):
        self.java.write_text(self.java.read_text().replace("seen == current", "seen >= current"))
        with self.assertRaisesRegex(ValueError, "mismatch at future"):
            check(self.matrix)
        # The first eight cases missed this defect. Keep that regression reproducible.
        data = json.loads(self.matrix.read_text())
        data["sequence"].remove("future")
        self.matrix.write_text(json.dumps(data))
        cases = self.root / "cases.csv"
        cases.write_text("".join(row for row in cases.read_text().splitlines(True)
                                 if not row.startswith("future,")))
        self.assertEqual(check(self.matrix), (8, 3))
        with self.assertRaisesRegex(ValueError, "java_equivalent"):
            run(self.matrix)

    def test_stale_source(self):
        evidence = run(self.matrix)
        self.assertEqual(evidence['scenarios']['cases'], 9)
        self.assertTrue(evidence['engines']['mutation']['details']['spec_future'])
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
