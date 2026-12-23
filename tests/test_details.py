"""Exercise the public protocol in a real project with an isolated CLI on PATH."""
from contextlib import ExitStack
from copy import deepcopy
import json
import sys
import unittest

from verification.fixture import project, SCRIPTS


class DetailChecks(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root, self.run_cli = stack.enter_context(project())
        self.path = self.root / "alpha.contract.json"
        self.spec = json.loads(self.path.read_text())
        self.proof = self.spec["engines"]["proof"]
        self.proof["detail_checks"] = {
            "visited": {"path": ["metrics", "graph.safe"], "minimum": 1},
            "complete": {"path": ["finished"], "equals": True},
        }
        self.spec["engines"]["mutation"] = {
            "command": ["python3", "-B", "switch.py"], "checks": ["fault"], "scope": "one flipped bit",
            "detail_checks": {"absent": {"path": ["observed"], "equals": 0},
                              "case": {"path": ["case"], "equals": "flip"}},
        }
        self.worker = self.root / "switch.py"
        self.write_worker()
        self.save()

    def write_worker(self, count=1, observed=0):
        self.worker.write_text(f"""
import json, sys
from pathlib import Path
r = json.load(sys.stdin)
Path('..', r.get("engine", "adapter") + ".ran").touch()
if 'cases' in r:
    rows = [dict(id=c['id'], actual=[str(1-int(c['bit']))]) for c in r['cases']]
    result = dict(rows=rows)
elif r['engine'] == 'proof':
    result = dict(status='pass', checks=['invert'], details={{'metrics': {{'graph.safe': {count}}}, 'finished': True}})
else:
    result = dict(status='pass', checks=['fault'], details=dict(observed={observed}, case='flip'))
print(json.dumps(dict(run=r['run'], **result)))
""")

    def save(self):
        self.path.write_text(json.dumps(self.spec))

    def invoke(self, *args, ok=True):
        proc = self.run_cli(*args, check=False)
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def command(self, action, *args, ok=True):
        return self.invoke("conformance", action, "--rule", "alpha", "--json", *args, ok=ok)

    def test_declared_checks_are_enforced_before_accepting_engine_output(self):
        for command in ("verify", "mutate", "prove"):
            with self.subTest(command=command):
                self.write_worker(count=2)
                self.command(command)
                self.write_worker(count=0)
                self.assertIn("proof/visited", self.command(command, ok=False)["error"])
        self.write_worker(observed=1)
        self.command("prove")
        self.assertIn("mutation/absent", self.command("verify", ok=False)["error"])

    def test_plain_evidence_is_checked_without_running_commands(self):
        receipt = self.root.parent / "plain.json"
        data = self.command("verify")
        receipt.write_text(json.dumps(data))
        marker = self.root.parent / "proof.ran"
        marker.unlink()
        report = self.command("report", receipt)
        self.assertFalse(marker.exists())
        self.assertEqual(set(report["contracts"][0]["detail_checks"]["proof"]), {"visited", "complete"})
        for name, patch, key in [
            ("proof", {"metrics": {"graph.safe": 0}}, "visited"),
            ("proof", {"metrics": {"graph.safe": True}}, "visited"),
            ("proof", {"metrics": {"graph.safe": 1.0}}, "visited"),
            ("proof", {"metrics": {"graph": {"safe": 1}}}, "visited"),
            ("proof", {"metrics": None}, "visited"),
            ("proof", {"finished": 1}, "complete"),
            ("mutation", {"observed": False}, "absent"),
            ("mutation", {"observed": 0.0}, "absent"),
            ("mutation", {"observed": 1}, "absent"),
            ("mutation", {"case": "other"}, "case"),
        ]:
            with self.subTest(patch=patch):
                edited = deepcopy(data)
                edited["results"][0]["engines"][name]["details"].update(patch)
                receipt.write_text(json.dumps(edited))
                self.assertIn(f"{name}/{key}", self.command("report", receipt, ok=False)["error"])

    def test_failed_baseline_stops_before_mutation(self):
        self.write_worker(count=0)
        self.assertIn("proof/visited", self.command("mutate", ok=False)["error"])
        self.assertFalse((self.root.parent / "mutation.ran").exists())

    def test_legacy_details_remain_opaque(self):
        for engine in self.spec["engines"].values():
            del engine["detail_checks"]
        self.save()
        data = self.command("verify")
        data["results"][0]["engines"]["proof"]["details"] = {"arbitrary": [False, 0]}
        receipt = self.root.parent / "plain.json"
        receipt.write_text(json.dumps(data))
        self.assertIn("opaque", self.command("report", receipt)["scope"])

    def test_invalid_detail_declarations_fail_during_planning(self):
        for invalid in [None, [], {}, {"bad name": {"path": ["a"], "equals": True}},
                        {"x": None}, {"x": {"path": [], "equals": 0}},
                        {"x": {"path": ["a"], "minimum": False}},
                        {"x": {"path": ["a"], "equals": 0.0}},
                        {"x": {"path": ["a"], "minimum": 1, "equals": 1}},
                        {"x": {"path": ["a"], "unknown": 1}}, {"x": {"path": [" "], "equals": "a"}},
                        {"x": {"path": "a", "equals": 1}}, {"x": {"path": ["a"], "equals": []}}]:
            with self.subTest(invalid=invalid):
                self.proof["detail_checks"] = invalid
                self.save()
                self.command("plan", ok=False)

    def test_affected_receipt_and_dropped_obligations(self):
        self.run_cli("git", "add", ".")
        self.run_cli("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "checks")
        flags = ("--base", "HEAD~2")
        data = self.invoke("conformance", "affected", *flags, "--verify", "--json")
        path = self.root.parent / "pr.json"
        path.write_text(json.dumps(data))
        args = (sys.executable, "-B", SCRIPTS / "validate_evidence.py", path, *flags, "--head", data["head"])
        self.invoke(*args)
        for engine, key in (("proof", "visited"), ("mutation", "absent")):
            edited = deepcopy(data)
            details = edited["results"][0]["engines"][engine]["details"]
            if engine == "proof":
                details["metrics"]["graph.safe"] = 0
            else:
                details["observed"] = 1
            path.write_text(json.dumps(edited))
            self.assertIn(f"{engine}/{key}", self.invoke(*args, ok=False)["error"])
        del self.proof["detail_checks"]["visited"]
        self.save()
        result = self.invoke("conformance", "affected", "--base", "HEAD", "--strict", "--json", ok=False)
        self.assertIn("alpha/proof/detail_checks/visited", result["missing_checks"])
