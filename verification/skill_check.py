"""Require the exact proof and specific eligibility and scope counterexamples."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

from check import check, tools


def verify(work, mutation):
    lean, tlc = tools(work)
    for suffix in ("lean", "tla", "cfg"):
        name = "Skill." + suffix
        shutil.copyfile(Path(__file__).with_name(name), work / name)
    if not mutation:
        check(work, [*lean, "Skill.lean"], True, "'eligible_iff' does not depend on any axioms",
              "'evidence_iff' does not depend on any axioms")
        check(work, [*tlc, "Skill"], True, "128 distinct states generated", "272 distinct states found", "No error")
        return ["eligible_iff", "Eligible", "Current", "evidence_iff", "ValidAccepted"]
    source = work / "Skill.lean"
    source.write_text(source.read_text().replace("if selected then", "if true then"))
    cfg = work / "Skill.cfg"
    cfg.write_text(cfg.read_text().replace("AllowEmpty = FALSE", "AllowEmpty = TRUE"))
    check(work, [*lean, "Skill.lean"], False, "tactic 'decide' proved", "assess false false false", "is false")
    check(work, [*tlc, "Skill"], False, "Invariant Eligible is violated",
          'phase = "needs_evidence"', "selected = FALSE")
    source.write_text(Path(__file__).with_name(source.name).read_text().replace("revision && scope", "revision"))
    cfg.write_text(Path(__file__).with_name(cfg.name).read_text().replace("SkipScope = FALSE", "SkipScope = TRUE"))
    check(work, [*lean, "Skill.lean"], False, "tactic 'decide' proved", "evidence true false true true", "is false")
    check(work, [*tlc, "Skill"], False, "Invariant Current is violated",
          'phase = "validated"', "scope = FALSE")
    return ["lean_empty_selection", "tlc_empty_selection", "lean_skip_scope", "tlc_skip_scope"]


request = json.load(sys.stdin)
with tempfile.TemporaryDirectory() as tmp:
    checks = verify(Path(tmp), request["engine"] == "mutation")
if request["engine"] == "mutation":
    from implementation import reject
    reject(request["inputs"], "skill", "skills/conformance/scripts/assess_pr.py",
           'return "needs_evidence" if selected else "no_selection"', 'return "needs_evidence"',
           "python", "000", "needs_evidence", "no_selection")
    reject(request["inputs"], "skill", "skills/conformance/scripts/validate_evidence.py",
           "json.dumps(saved, sort_keys=True) == json.dumps(plan, sort_keys=True)", "True",
           "python", "head", "validated", "reject")
    checks.extend(["python_empty_selection", "python_skip_scope"])
print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details={})))
