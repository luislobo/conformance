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
