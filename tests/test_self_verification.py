import unittest

from verification.implementation import check_failure, mutate


class SelfVerificationTest(unittest.TestCase):
    def test_mutation_requires_one_target(self):
        for source in ("gone", "guard guard"):
            with self.assertRaises(ValueError):
                mutate(source, "guard", "broken")
        self.assertEqual(mutate("a guard", "guard", "broken"), "a broken")

    def test_only_specific_counterexample_counts(self):
        error = "python: mismatch at head: {'id': 'head', 'actual': ['validated']} vs {'id': 'head', 'actual': ['reject']}"
        check_failure(1, {"error": error}, "python", "head", "validated", "reject")
        for code, message in [(0, error), (1, "adapter crashed"), (1, error.replace("head", "base")),
                              (1, error.replace("validated", "unrelated"))]:
            with self.assertRaises(ValueError):
                check_failure(code, {"error": message}, "python", "head", "validated", "reject")
