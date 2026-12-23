from pathlib import Path
import unittest

import contracts
import engines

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

    def test_repository_engines_have_strict_coverage(self):
        items = contracts.select(Path("."))
        self.assertTrue({"conformance.compatibility", "conformance.impact", "conformance.skill",
                         "payment.authorization", "intersection.stale-departure"} <= {c.id for c in items})
        for c in items:
            with self.subTest(contract=c.id):
                options = dict(strict_details=True, require_detail=[])
                engines.policy_checks(c, engines.selected(c, "verify"), options)
                for name, spec in c.engines.items():
                    with self.assertRaisesRegex(ValueError, "missing detail"):
                        engines.validate_details(name, spec, {})

    def test_tlc_counts_are_exact_and_unambiguous(self):
        from verification.check import state_counts
        report = ("Finished computing initial states: 8 distinct states generated at 12:00\n"
                  "24 states generated, 16 distinct states found, 0 states left on queue.\n")
        self.assertEqual(state_counts(report, 8, 16), 16)
        for bad in (report.replace("8 distinct", "18 distinct"), report.replace("16 distinct", "116 distinct"),
                    report * 2, "", report.replace("0 states left", "3 states left")):
            with self.assertRaisesRegex(ValueError, "TLC counts"):
                state_counts(bad, 8, 16)
