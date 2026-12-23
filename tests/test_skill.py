"""Exercise a copied skill from an unrelated project with a CLI on PATH."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SkillTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.project = self.home / "customer project"
        self.project.mkdir()
        self.skill = self.home / "copied skill"
        shutil.copytree(ROOT / "skills/conformance", self.skill)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.cli = self.bin / "conformance"
        self.cli.write_text(f'#!{sys.executable}\nimport os, sys\n'
                            f'os.execv(sys.executable, [sys.executable, "-B", {str(ROOT / "cli.py")!r}, *sys.argv[1:]])\n')
        self.cli.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ["PATH"])
        self.receipt = self.home / "evidence.json"

    def call(self, *args, ok=True):
        r = subprocess.run(args, cwd=self.project, env=self.env, text=True, capture_output=True)
        self.assertEqual(r.returncode == 0, ok, r.stderr + r.stdout)
        return r.stdout.strip()

    def helper(self, name, *args, ok=True):
        path = self.skill / "scripts" / (name + ".py")
        return json.loads(self.call(sys.executable, "-B", path, *args, ok=ok))

    def git(self, *args):
        return self.call("git", *args)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def fixture(self):
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        for filename in ("contract.json", "matrix.json", "cases.csv"):
            stem, suffix = filename.split(".")
            shutil.copyfile(self.skill / "assets" / f"{stem}-template.{suffix}", self.project / filename)
        self.contract = self.project / "contract.json"
        spec = json.loads(self.contract.read_text())
        spec["id"] = "demo"
        self.contract.write_text(json.dumps(spec))
        for filename, expression in (("model.py", 'int(c["input"]) > 0'),
                                     ("runtime.py", 'c["input"] == "1"')):
            (self.project / filename).write_text(f"""
import json, sys
from pathlib import Path
Path({str(self.home / "ran")!r}).touch()
req = json.load(sys.stdin)
rows = [dict(id=c["id"], actual=[str({expression}).lower()]) for c in req["cases"]]
print(json.dumps(dict(run=req["run"], rows=rows)))
""")
        self.commit("baseline")
        self.base = self.git("rev-parse", "HEAD")
        self.flags = ("--base", self.base)

    def saved(self):
        self.fixture()
        self.contract.write_text(self.contract.read_text() + "\n")
        self.commit("update contract")
        data = json.loads(self.call("conformance", "affected", *self.flags, "--verify", "--json"))
        (self.home / "ran").unlink()
        self.receipt.write_text(json.dumps(data))
        return data

    def test_preflight_missing_incompatible_and_empty(self):
        info = self.helper("preflight")
        self.assertEqual(info["contracts"], [])
        self.assertTrue(info["detail_options"])
        self.cli.write_text("#!/bin/sh\necho old\n")
        self.assertIn("incompatible", self.helper("preflight", ok=False)["error"])
        self.env["PATH"] = str(self.bin)
        self.cli.unlink()
        self.assertIn("conformance", self.helper("preflight", ok=False)["error"])
        self.assertEqual(list(self.project.iterdir()), [])

    def test_only_explicit_doctor_probes_declared_tool(self):
        self.fixture()
        spec = json.loads(self.contract.read_text())
        spec["tools"] = {"probe": ">=2"}
        self.contract.write_text(json.dumps(spec))
        probe = self.bin / "probe"
        probe.write_text('#!/bin/sh\ntouch probed\necho "probe 1"\n')
        probe.chmod(0o755)
        self.assertEqual(self.helper("preflight")["contracts"][0]["tools"], spec["tools"])
        self.assertFalse((self.project / "probed").exists())
        self.assertIn("probe", str(self.helper("preflight", "--doctor", "demo", ok=False)))
        self.assertTrue((self.project / "probed").exists())
        self.assertFalse((self.home / "ran").exists())

    def test_doctor_uses_exact_id_despite_another_contracts_rule_alias(self):
        self.fixture()
        original = json.loads(self.contract.read_text())
        (self.project / "other.contract.json").write_text(json.dumps(original | {"id": "decision"}))
        self.assertEqual(self.helper("preflight", "--doctor", "decision")["doctor"]["missing_or_incompatible"], [])
        self.helper("preflight", "--doctor", "absent", ok=False)
        self.assertFalse((self.home / "ran").exists())

    def test_multi_contract_receipt_requires_exact_order_and_full_actions(self):
        self.fixture()
        original = json.loads(self.contract.read_text())
        self.contract.write_text(self.contract.read_text() + "\n")
        (self.project / "next.contract.json").write_text(json.dumps(original | {"id": "decision"}))
        self.commit("two affected contracts")
        data = json.loads(self.call("conformance", "affected", *self.flags, "--verify", "--json"))
        self.receipt.write_text(json.dumps(data))
        output = self.helper("validate_evidence", self.receipt, *self.flags)
        self.assertEqual([c["id"] for c in output["contracts"]], ["decision", "demo"])
        data["results"].reverse()
        self.receipt.write_text(json.dumps(data))
        self.helper("validate_evidence", self.receipt, *self.flags, ok=False)
        self.helper("validate_evidence", self.receipt, *self.flags, "--rule", "demo", ok=False)
        self.helper("validate_evidence", self.receipt, "--head", self.base, ok=False)

    def test_read_only_assessment_and_exclusions(self):
        self.fixture()
        self.assertEqual(self.helper("assess_pr", *self.flags)["status"], "no_selection")
        (self.project / "notes.txt").touch()
        gap = self.helper("assess_pr", *self.flags, ok=False)
        self.assertEqual(gap["unmapped"], ["notes.txt"])
        self.assertEqual(gap["status"], "blocked")
        self.assertEqual(self.helper("assess_pr", *self.flags, "--exclude", "*.txt")["status"], "dirty")
        self.call(sys.executable, self.skill / "scripts/assess_pr.py", *self.flags, "--verify", ok=False)
        self.assertFalse((self.home / "ran").exists())

    def test_templates_and_pr_evidence(self):
        data = self.saved()
        head = self.git("rev-parse", "HEAD")
        self.assertEqual(self.helper("assess_pr", *self.flags, "--head", head)["status"], "needs_evidence")
        self.assertEqual(self.helper("validate_evidence", self.receipt, *self.flags)["head"], head)
        self.assertIn("error", self.helper("assess_pr", *self.flags, "--head", self.base, ok=False))
        for change in ({"results": []}, {"results": data["results"] * 2},
                       {"head": self.base}, {"base": head}, {"affected": []}, {"dirty": True}):
            with self.subTest(change=list(change)):
                self.receipt.write_text(json.dumps(data | change))
                self.assertIn("error", self.helper("validate_evidence", self.receipt, *self.flags, ok=False))
        self.receipt.write_text(json.dumps(data))
        self.git("commit", "--allow-empty", "-qm", "new head")
        self.helper("validate_evidence", self.receipt, *self.flags, ok=False)
        self.assertFalse((self.home / "ran").exists())

    def test_pr_evidence_rechecks_each_digest_and_rejects_dirty_tree(self):
        data = self.saved()
        self.receipt.write_text(json.dumps(data).replace('"head":', '"head":"bad","head":'))
        self.helper("validate_evidence", self.receipt, *self.flags, ok=False)
        data["results"][0]["inputs"]["files"]["runtime.py"] = "stale"
        self.receipt.write_text(json.dumps(data))
        self.assertIn("stale", self.helper("validate_evidence", self.receipt, *self.flags, ok=False)["error"])
        (self.project / "cases.csv").touch()
        self.contract.write_text(self.contract.read_text() + " ")
        self.assertIn("dirty", self.helper("validate_evidence", self.receipt, *self.flags, ok=False)["error"])
        self.assertFalse((self.home / "ran").exists())

    def test_pr_scope_rejects_integer_in_place_of_boolean(self):
        data = self.saved()
        for field in ("dirty", "blocked"):
            with self.subTest(field=field):
                self.receipt.write_text(json.dumps(data | {field: 0}))
                self.assertIn("scope", self.helper("validate_evidence", self.receipt,
                                                   *self.flags, ok=False)["error"])

    def test_report_rejects_coerced_numbers(self):
        self.fixture()
        evidence = json.loads(self.call("conformance", "verify", "--json"))
        for obj, field, bad in [(evidence, "version", True), (evidence["results"][0], "version", True),
                                (evidence["results"][0]["scenarios"], "cases", 2.0)]:
            with self.subTest(field=field):
                original = obj[field]
                obj[field] = bad
                self.receipt.write_text(json.dumps(evidence))
                self.helper("validate_evidence", self.receipt, ok=False)
                error = self.call("conformance", "verify", "--compare", self.receipt, "--json", ok=False)
                self.assertIn("differs", json.loads(error)["error"])
                obj[field] = original

    def test_empty_pr_evidence_has_no_coverage(self):
        self.fixture()
        self.receipt.write_text(self.call("conformance", "affected", *self.flags, "--verify", "--json"))
        self.assertIn("no_selection", self.helper("validate_evidence", self.receipt, *self.flags, ok=False)["error"])

    def test_plain_evidence_requires_full_verification_and_current_inputs(self):
        self.fixture()
        data = json.loads(self.call("conformance", "verify", "--json"))
        self.receipt.write_text(json.dumps(data))
        report = self.helper("validate_evidence", self.receipt, "--rule", "demo")
        self.assertEqual(report["cases"], 2)
        self.assertIsNone(report["head"])
        data["results"][0]["action"] = "prove"
        del data["results"][0]["scenarios"]
        self.receipt.write_text(json.dumps(data))
        self.helper("validate_evidence", self.receipt, ok=False)
        self.receipt.write_text(self.call("conformance", "verify", "--json"))
        (self.project / "model.py").write_text("raise SystemExit(1)")
        self.assertIn("stale", self.helper("validate_evidence", self.receipt, ok=False)["error"])
