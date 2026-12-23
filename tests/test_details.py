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

    def test_cli_requirements_round_trip_and_compare(self):
        specs = ["proof:/metrics/graph.safe>=1", "proof:/finished==true",
                 'mutation:/case=="flip"', "mutation:/observed==0"]
        flags = ["--strict-details", *(f"--require-detail={s}" for s in specs)]
        options = {"strict_details": True, "require_detail": specs}
        saved = self.command("verify", *flags)
        self.assertEqual(saved["results"][0]["requirements"], options)
        path = self.root.parent / "saved.json"
        path.write_text(json.dumps(saved))
        self.assertEqual(saved, self.command("verify", *flags, "--compare", path))
        self.assertIn("differs", self.command("verify", "--compare", path, ok=False)["error"])
        self.assertEqual(self.command("report", path)["contracts"][0]["requirements"], options)
        report = self.run_cli("conformance", "report", path, "--rule", "alpha").stdout
        self.assertIn("proof:/finished==true", report)
        self.assertIn("strict_details", report)
        self.command("mutate", *flags)
        self.command("prove", "--strict-details", "--require-detail", specs[0])

    def test_cli_cannot_weaken_or_replace_any_check(self):
        self.write_worker(count=0)
        self.assertIn("proof/visited", self.command("verify", "--require-detail",
                                                   "proof:/metrics/graph.safe>=0", ok=False)["error"])
        self.write_worker()
        for pair in [(2, 1), (1, 2)]:
            error = self.command("verify", *(f"--require-detail=proof:/metrics/graph.safe>={i}"
                                             for i in pair), ok=False)["error"]
            self.assertIn("proof/cli-", error)
        self.assertFalse((self.root.parent / "mutation.ran").exists())

    def test_cli_preflight_fails_before_commands(self):
        for expr in ["", "proof:/==1", "proof:/a//b==1", "proof:/a~2==2", "proof:a==2", "proof:/a=2",
                     "proof:/a>=true", "proof:/a==null", "proof:/a==1.0", "proof:/a==[]",
                     "proof:/a==unquoted", "proof:/a==1==2", "proof:/a>=", "missing:/x==0"]:
            with self.subTest(expr=expr):
                self.command("verify", "--require-detail", expr, ok=False)
        self.command("prove", "--require-detail", "mutation:/case==1", ok=False)
        for flag in ["--strict-details", "--require-detail=mutation:/observed==0"]:
            self.assertIn("beta", self.invoke("conformance", "verify", flag, "--json", ok=False)["error"])
        del self.spec["engines"]["mutation"]["detail_checks"]
        self.save()
        self.assertIn("mutation", self.command("verify", "--strict-details", "--require-detail",
                                               "mutation:/observed==0", ok=False)["error"])
        del self.spec["engines"]
        self.save()
        self.command("verify", "--strict-details", ok=False)
        self.assertFalse(list(self.root.parent.glob("*.ran")))

    def test_report_checks_saved_and_independent_requirements(self):
        del self.proof["detail_checks"]
        self.save()
        expr = "proof:/metrics/graph.safe==1"
        saved = self.command("verify", "--require-detail", expr)
        row = saved["results"][0]
        details = row["engines"]["proof"]["details"]
        details["a/b~c"] = "a==b>=c"
        path = self.root.parent / "result.json"
        path.write_text(json.dumps(saved))
        for marker in self.root.parent.glob("*.ran"):
            marker.unlink()
        extra = 'proof:/a~1b~0c=="a==b>=c"'
        report = self.command("report", path, "--require-detail", extra)["contracts"][0]
        self.assertEqual(report["requested_requirements"]["require_detail"], [extra])
        args = (sys.executable, "-B", SCRIPTS / "validate_evidence.py", path, "--rule", "alpha")
        self.invoke(*args, "--strict-details", ok=False)
        self.invoke(*args, "--require-detail", "proof:/absent==1", ok=False)
        for value in (True, 1.0, 2, None):
            details["metrics"]["graph.safe"] = value
            path.write_text(json.dumps(saved))
            self.assertIn("proof/cli-1", self.command("report", path, "--require-detail", extra, ok=False)["error"])
        del row["requirements"]
        path.write_text(json.dumps(saved))
        self.command("report", path)
        self.invoke(*args, "--require-detail", expr, ok=False)
        self.assertFalse(list(self.root.parent.glob("*.ran")))

    def test_malformed_or_inapplicable_saved_options_fail_closed(self):
        saved = self.command("verify")
        row = saved["results"][0]
        self.assertNotIn("requirements", row)
        path = self.root.parent / "saved.json"
        for policy in [None, [], {}, {"strict_details": True},
                       dict(strict_details=1, require_detail=[]), dict(strict_details=False, require_detail=[]),
                       dict(strict_details=True, require_detail=[], extra=True),
                       dict(strict_details=True, require_detail="bad"),
                       dict(strict_details=False, require_detail=[False]),
                       dict(strict_details=False, require_detail=["bad"]),
                       dict(strict_details=False, require_detail=["missing:/x==1"])]:
            with self.subTest(policy=policy):
                row["requirements"] = policy
                path.write_text(json.dumps(saved))
                self.command("report", path, ok=False)

    def test_affected_detail_flags_and_helper(self):
        self.run_cli("git", "add", ".")
        self.run_cli("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "checks")
        base = ("conformance", "affected", "--json", "--base")
        req = "--require-detail=proof:/metrics/graph.safe==1"
        self.invoke(*base, "HEAD~2", "--strict", req, ok=False)
        self.invoke(*base, "HEAD~2", "--strict-details", ok=False)
        self.invoke(*base, "HEAD", "--verify", req, ok=False)
        self.invoke(*base, "HEAD~2", "--verify", "--strict-details", ok=False)
        self.assertFalse(list(self.root.parent.glob("*.ran")))
        data = self.invoke(*base, "HEAD~2", "--verify", req)
        path = self.root.parent / "pr.json"
        path.write_text(json.dumps(data))
        args = (sys.executable, "-B", SCRIPTS / "validate_evidence.py", path, "--base", "HEAD~2")
        self.invoke(*args, req)
        edited = deepcopy(data)
        del edited["results"][1]["requirements"]
        path.write_text(json.dumps(edited))
        self.assertIn("inconsistent", self.invoke(*args, ok=False)["error"])
        path.write_text(json.dumps(dict(version=1, results=edited["results"])))
        self.assertIn("inconsistent", self.invoke("conformance", "report", path, "--json", ok=False)["error"])
        path.write_text(json.dumps(data))
        self.invoke(*args, "--strict-details", ok=False)
        self.invoke(*args, "--require-detail=proof:/metrics/graph.safe>=2", ok=False)
        data["results"][1]["engines"]["proof"]["details"]["metrics"]["graph.safe"] = 2
        path.write_text(json.dumps(data))
        self.assertIn("proof/cli-1", self.invoke(*args, ok=False)["error"])

    def test_strict_replay_and_proof_only_selection(self):
        del self.spec["engines"]["mutation"]["detail_checks"]
        self.save()
        path = self.root.parent / "saved.json"
        proof = self.command("prove", "--strict-details")
        path.write_text(json.dumps(proof))
        self.command("report", path, "--strict-details")
        data = self.command("verify")
        data["results"][0]["requirements"] = proof["results"][0]["requirements"]
        path.write_text(json.dumps(data))
        self.assertIn("mutation", self.command("report", path, ok=False)["error"])
