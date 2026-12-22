"""Exercise the public command in disposable repositories with real Git history."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "cli.py"


class AffectedTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")
        self.home = self.root / ".conformance"
        self.home.mkdir()
        self.source = self.home / "source file.py"
        self.source.write_text("value = 1\n")
        (self.home / "adapter.py").write_text("""
import json, sys
from pathlib import Path
req = json.load(sys.stdin)
Path('ran').touch()
print(json.dumps(dict(run=req['run'], rows=[dict(id="one", actual=["yes"])])))
""")
        self.csv = self.home / "rows.csv"
        self.csv.write_text("id,rule,arg,result\none,allow,1,yes\n")
        self.matrix = self.home / "data.json"
        self.matrix.write_text(json.dumps(dict(cwd="matrix", cases="rows.csv", sequence=["one"],
            outputs=["result"], rules={"allow": {"a": "first", "b": "second"}},
            adapters={name: [sys.executable, "adapter.py"] for name in ("a", "b")})))
        self.path = self.home / "sample.contract.json"
        self.spec = dict(version=1, id="sample", rules=["allow"], assumptions=["test"],
                         inputs=["source file.py", "adapter.py"], adapters=["a", "b"], matrix="data.json")
        self.path.write_text(json.dumps(self.spec))
        self.commit("initial")
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def invoke(self, *args, ok=True, base=None):
        result = subprocess.run([sys.executable, "-B", CLI, "affected", "--json", "--base",
                                 base or self.base, *args], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_preview_selects_all_owners_without_execution(self):
        self.path.with_name("second.contract.json").write_text(json.dumps(self.spec | {"id": "also"}))
        self.source.write_text("value = 2")
        self.git("add", str(self.source))
        self.csv.write_text(self.csv.read_text() + "\n")
        plan = self.invoke()
        self.assertEqual([x["id"] for x in plan["affected"]], ["also", "sample"])
        self.assertIn(".conformance/source file.py", plan["changed"])
        self.assertIn(".conformance/rows.csv", plan["changed"])
        self.assertFalse((self.home / "ran").exists())
        self.assertIn("clean", self.invoke("--verify", ok=False)["error"])

    def test_strict_and_verify_are_exclusive_before_execution(self):
        self.source.write_text("value = 2")
        self.commit("refactor\n\nConformance-Reuse: sample Preserves input domain")
        self.assertFalse(self.invoke("--strict")["blocked"])
        self.assertFalse((self.home / "ran").exists())
        for flags in (("--strict", "--verify"), ("--verify", "--strict")):
            with self.subTest(flags=flags):
                error = self.invoke(*flags, ok=False)["error"]
                for flag in flags:
                    self.assertIn(flag, error)
                self.assertFalse((self.home / "ran").exists())
        self.assertEqual(self.invoke("--verify")["results"][0]["id"], "sample")
        self.assertTrue((self.home / "ran").exists())

    def test_staged_change_survives_worktree_revert(self):
        original = self.source.read_text()
        self.source.write_text("value = 2")
        self.git("add", str(self.source))
        self.source.write_text(original)
        preview = self.invoke()
        self.assertTrue(preview["dirty"])
        self.assertEqual(preview["changed"], [".conformance/source file.py"])
        self.assertEqual(preview["needs_reuse"], ["sample"])
        self.assertEqual(self.invoke("--strict", ok=False), preview)
        self.assertIn("clean", self.invoke("--verify", ok=False)["error"])

    def test_reuse_needs_reason_and_runs_selected_contract(self):
        shutil.copytree(self.home, self.root / "other")
        (self.root / "other/sample.contract.json").write_text(json.dumps(self.spec | {"id": "other"}))
        self.commit("independent contract")
        self.base = self.git("rev-parse", "HEAD")
        self.source.write_text("value = 2")
        self.commit("change source")
        self.assertEqual(self.invoke("--verify", ok=False)["needs_reuse"], ["sample"])
        self.assertFalse((self.home / "ran").exists())
        self.git("commit", "--allow-empty", "-qm", "Review\n\nConformance-Reuse: sample Same binary input domain")
        result = self.invoke("--verify")
        self.assertEqual([r["id"] for r in result["results"]], ["sample"])
        self.assertTrue((self.home / "ran").exists())
        self.assertFalse((self.root / "other/ran").exists())

    def test_unmapped_and_exclusions(self):
        self.assertEqual(self.invoke("--strict")["affected"], [])
        (self.root / "README.md").write_text("change")
        self.assertEqual(self.invoke("--strict", ok=False)["unmapped"], ["README.md"])
        self.assertEqual(self.invoke("--strict", "--exclude", "*.md")["excluded"], ["README.md"])
        self.source.write_text("changed")
        self.assertEqual(self.invoke("--exclude", "*")["needs_reuse"], ["sample"])

    def test_deleted_contract_and_dropped_input_fail_closed(self):
        self.path.unlink()
        self.assertEqual(self.invoke("--strict", ok=False)["removed"], ["sample"])
        self.path.write_text(json.dumps(self.spec | {"inputs": ["adapter.py"]}))
        self.assertIn(".conformance/source file.py", self.invoke("--strict", ok=False)["dropped"])

    def test_rename_and_nested_matrix_use_both_sides(self):
        sub = self.home / "nested"
        sub.mkdir()
        self.matrix.rename(sub / "matrix.json")
        self.csv.rename(sub / "rows.csv")
        self.path.write_text(json.dumps(self.spec | {"matrix": "nested/matrix.json"}))
        self.commit("relocate")
        self.assertEqual(self.invoke("--strict")["unmapped"], [])
        self.base = self.git("rev-parse", "HEAD")
        (sub / "rows.csv").write_text("id,rule,arg,result\none,allow,0,no\n")
        self.assertEqual(self.invoke()["affected"][0]["files"], [".conformance/nested/rows.csv"])

    def test_deleted_case_and_check_are_reported(self):
        self.csv.write_text(self.csv.read_text() + "two,allow,2,yes\n")
        matrix = json.loads(self.matrix.read_text())
        matrix["sequence"].append("two")
        self.matrix.write_text(json.dumps(matrix))
        engine = {"command": ["false"], "scope": "test", "checks": ["lemma"]}
        self.path.write_text(json.dumps(self.spec | {"engines": {"proof": engine}}))
        self.commit("cover both rows and a proof")
        self.base = self.git("rev-parse", "HEAD")
        self.git("restore", "--source=HEAD~1", "--", ".conformance")
        plan = self.invoke("--strict", ok=False)
        self.assertIn("sample/proof/lemma", plan["missing_checks"])
        self.assertIn("sample/cases/two", plan["missing_checks"])

    def test_ignored_inputs_cannot_complete_a_committed_contract(self):
        (self.root / ".gitignore").write_text("private.py\n")
        (self.home / "private.py").write_text("x = 2")
        self.spec["inputs"].append("private.py")
        self.path.write_text(json.dumps(self.spec))
        self.commit("untracked helper")
        self.assertIn("untracked inputs", self.invoke("--verify", ok=False)["error"])

    def test_reuse_is_specific_to_id_and_head(self):
        self.source.write_text("value = 2")
        self.commit("change\n\nConformance-Reuse: another Different contract")
        self.assertEqual(self.invoke("--strict", ok=False)["needs_reuse"], ["sample"])
        self.git("commit", "--allow-empty", "-qm", "review\n\nConformance-Reuse: sample Reasons")
        self.assertFalse(self.invoke("--strict")["blocked"])
        self.git("commit", "--allow-empty", "-qm", "later fix")
        self.assertEqual(self.invoke("--strict", ok=False)["needs_reuse"], ["sample"])

    def test_adapter_failure_and_invalid_base(self):
        self.assertIn("error", self.invoke(base="missing-ref", ok=False))
        self.csv.write_text(self.csv.read_text().replace("yes", "no"))
        self.commit("change expected result")
        self.assertIn("mismatch", self.invoke("--verify", ok=False)["error"])

    def test_divergent_base_uses_merge_base(self):
        self.git("checkout", "-qb", "upstream")
        (self.root / "other.txt").write_text("base only")
        self.commit("advance")
        self.git("checkout", "-q", self.base)
        self.assertEqual(self.invoke("--strict", base="upstream")["changed"], [])
