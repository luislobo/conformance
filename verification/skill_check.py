"""Require the exact proof and a specific empty-selection counterexample."""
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
        check(work, [*lean, "Skill.lean"], True, "'eligible_iff' does not depend on any axioms")
        check(work, [*tlc, "Skill"], True, "32 distinct states generated", "68 distinct states found", "No error")
        return ["eligible_iff", "Eligible", "Current"]
    source = work / "Skill.lean"
    source.write_text(source.read_text().replace("if selected then", "if true then"))
    cfg = work / "Skill.cfg"
    cfg.write_text(cfg.read_text().replace("AllowEmpty = FALSE", "AllowEmpty = TRUE"))
    check(work, [*lean, "Skill.lean"], False, "tactic 'decide' proved", "assess false false false", "is false")
    check(work, [*tlc, "Skill"], False, "Invariant Eligible is violated",
          'phase = "needs_evidence"', "selected = FALSE")
    return ["lean_empty_selection", "tlc_empty_selection"]


request = json.load(sys.stdin)
with tempfile.TemporaryDirectory() as tmp:
    checks = verify(Path(tmp), request["engine"] == "mutation")
print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details={})))
