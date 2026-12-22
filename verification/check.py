"""Check the reuse decision and require the intended counterexample from each mutant."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def check(work, args, success, *messages):
    result = subprocess.run(args, cwd=work, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=60)
    if (result.returncode == 0) != success or not all(m in result.stdout for m in messages):
        raise ValueError(result.stdout[-1500:])


def verify(work, mutation):
    jar = Path(os.environ["TLA2TOOLS_JAR"]).resolve()
    if hashlib.sha256(jar.read_bytes()).hexdigest() != (
            "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"):
        raise ValueError("expected TLA+ tools 1.7.4")
    check(work, ["lean", "--version"], True, "Lean (version 4.19.0,")
    for suffix in ("lean", "tla", "cfg"):
        shutil.copyfile(Path(__file__).with_name("Reuse." + suffix), work / ("Reuse." + suffix))
    lean = ["lean", "-DwarningAsError=true", "Reuse.lean"]
    tlc = ["java", "-cp", str(jar), "tlc2.TLC", "-workers", "1", "Reuse"]
    if not mutation:
        check(work, lean, True, "'reuse_iff' does not depend on any axioms")
        check(work, tlc, True, "8 distinct states generated", "16 distinct states found", "No error")
        return ["reuse_iff", "Safe", "Complete"]
    source = work / "Reuse.lean"
    source.write_text(source.read_text().replace("else if reason then", "else if (reason || touched) then"))
    cfg = work / "Reuse.cfg"
    cfg.write_text(cfg.read_text().replace("SkipReason = FALSE", "SkipReason = TRUE"))
    check(work, lean, False, "tactic 'decide' proved", "disposition true false false", "is false")
    check(work, tlc, False, "Invariant Safe is violated", 'phase = "reused"', "reason = FALSE")
    return ["lean_missing_reason", "tlc_missing_reason"]


request = json.load(sys.stdin)
with tempfile.TemporaryDirectory() as tmp:
    checks = verify(Path(tmp), request["engine"] == "mutation")
print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details={})))
