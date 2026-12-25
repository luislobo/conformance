import json
import os
from pathlib import Path
import subprocess
import unittest

import contracts
import engines
import conformance


class TutorialTest(unittest.TestCase):
    root = Path("examples/intersection")

    def test_stale_message_caught_before_advance(self):
        case = contracts.load(self.root / "contract.json")
        _, inputs, expected = conformance.load(case.matrix)
        self.assertEqual(case.count, 11)
        reply = subprocess.check_output(["python3", "-B", "adapter.py", "fault"],
                                        input=json.dumps(dict(run="test", cases=inputs)),
                                        text=True, cwd=self.root)
        rows = json.loads(reply)["rows"]
        self.assertEqual(rows[:6], expected[:6])
        self.assertEqual(expected[6]["actual"], ["AllRed", "2"])
        self.assertEqual(rows[6], {"id": "07", "actual": ["AllRed", "0"]})
        self.assertEqual(rows[7]["actual"], ["ConflictingGreen", "0"])
        self.assertEqual(expected[7]["actual"], ["AllRed", "2"])

    @unittest.skipUnless(os.environ.get("TLA2TOOLS_JAR"), "requires TLA2TOOLS_JAR")
    def test_replay_and_proofs(self):
        c = contracts.select(self.root, "departure")[0]
        result = engines.execute(c)
        self.assertEqual(result["scenarios"], {"cases": 11, "adapters": 3})
        self.assertEqual(result["engines"]["mutation"]["details"]["first_difference"], "07")
        self.assertEqual(len(result["engines"]["proof"]["checks"]), 2)
        mutation = result["engines"]["mutation"]
        self.assertIn("recorded-only-rule", mutation["checks"])
        self.assertEqual(mutation["details"]["unsafe_state"], 8)
        self.assertEqual(mutation["details"]["weak_rule_states"], 20)
        self.assertEqual(mutation["details"]["baseline_states"], 17)

    def test_weak_rule_cannot_pass_by_skipping_the_invariant(self):
        command = ["python3", "-B", "-c",
                   "from engine import weaken; print(weaken(input()))"]
        for line in ("", "=> recorded = Empty", "=> physical = Empty => physical = Empty"):
            with self.subTest(line=line):
                result = subprocess.run(command, cwd=self.root, input=line + "\n",
                                        text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("expected one physical occupancy clause", result.stderr)
