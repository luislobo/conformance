"""Check dispatch and require counterexamples from misrouted commands."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from check import check, tools
from implementation import mutate, reject


def verify(work, mutation):
    lean, tlc = tools(work)
    for suffix in ("lean", "tla", "cfg"):
        name = "Compatibility." + suffix
        shutil.copyfile(Path(__file__).with_name(name), work / name)
    if not mutation:
        check(work, [*lean, "Compatibility.lean"], True, "'dispatch_iff' does not depend on any axioms")
        check(work, [*tlc, "Compatibility"], True, "8 distinct states generated", "16 distinct states found", "No error")
        return ["dispatch_iff", "Operation"]
    source = work / "Compatibility.lean"
    source.write_text(mutate(source.read_text(), "if !gate", "if gate"))
    cfg = work / "Compatibility.cfg"
    cfg.write_text(mutate(cfg.read_text(), "Swap = FALSE", "Swap = TRUE"))
    check(work, [*lean, "Compatibility.lean"], False, "tactic 'decide' proved", "dispatch false true false", "is false")
    check(work, [*tlc, "Compatibility"], False, "Invariant Operation is violated", "known = TRUE")
    return ["lean_swapped", "tlc_swapped"]


request = json.load(sys.stdin)
with TemporaryDirectory() as tmp:
    checks = verify(Path(tmp), request["engine"] == "mutation")
if request["engine"] == "mutation":
    reject(request["inputs"], "compatibility", "gate.py", '"verify"', '"prove"',
           "legacy", "gate-ok", "prove", "verify")
    reject(request["inputs"], "compatibility", "refinement.py", '"prove"', '"verify"',
           "legacy", "refinement-ok", "verify", "prove")
    checks.extend(["gate_skips_scenarios", "refinement_runs_scenarios"])
print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details={})))
