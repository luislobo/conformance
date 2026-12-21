import unittest
from pathlib import Path
import tempfile
import shutil

from examples.payment import refinement


class RefinementTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        shutil.copytree("examples/payment", self.project, dirs_exist_ok=True)

    def change(self, name, old, new):
        path = self.project / name
        data = path.read_text()
        self.assertEqual(data.count(old), 1)
        path.write_text(data.replace(old, new))

    def test_verified(self):
        report = refinement.verify(self.project)
        self.assertEqual(set(report["sources"]), {"Payment.java", "payment.py", "payment.mjs"})
        self.assertEqual(report["status"], "proved-under-subset-semantics")

    def test_wrong_revision(self):
        self.change("Payment.java", "seen == current", "seen >= current")
        with self.assertRaisesRegex(ValueError, "java_equivalent"):
            refinement.verify(self.project)

    def test_overflow(self):
        self.change("Payment.java", "(amount <= (total - paid))", "((paid + amount) <= total)")
        with self.assertRaisesRegex(ValueError, "java_in_range"):
            refinement.verify(self.project)

    def test_rounding_unsupported(self):
        self.change("payment.mjs", "amount > 0n", "Number(amount) > 0")
        with self.assertRaisesRegex(ValueError, "unsupported"):
            refinement.verify(self.project)

    def test_unmatched_source(self):
        self.change("payment.py", "seen, current):", "current, seen):")
        with self.assertRaisesRegex(ValueError, "python_source"):
            refinement.verify(self.project)

    def test_python_boundary(self):
        self.change("payment.py", "amount > 0", "amount >= 0")
        with self.assertRaisesRegex(ValueError, "python_equivalent"):
            refinement.verify(self.project)

    def test_node_boundary(self):
        self.change("payment.mjs", "amount <= ", "amount < ")
        with self.assertRaisesRegex(ValueError, "node_equivalent"):
            refinement.verify(self.project)
