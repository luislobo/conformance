"""Check mode selection and reuse and require the intended counterexample from each mutant."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def check(work, args, success, *messages):
    result = subprocess.run(args, cwd=work, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=60)
    if (result.returncode == 0) != success or not all(m in result.stdout for m in messages):
        raise ValueError(result.stdout[-1500:])
    return result.stdout


def state_counts(output, initial, distinct):
    starts = re.findall(r"^Finished computing initial states: (\d+) distinct states generated\b", output, re.M)
    totals = re.findall(r"^\d+ states generated, (\d+) distinct states found, (\d+) states left on queue\.", output, re.M)
    if starts != [str(initial)] or totals != [(str(distinct), "0")]:
        raise ValueError(f"unexpected TLC counts: {starts}, {totals}")
    return int(totals[0][0])


def check_model(work, tlc, name, initial, distinct, *markers):
    flags = ["-coverage", "1"] if markers else []
    output = check(work, [*tlc, *flags, name], True, "No error", *markers)
    return state_counts(output, initial, distinct)


def tools(work):
    jar = Path(os.environ["TLA2TOOLS_JAR"]).resolve()
    if hashlib.sha256(jar.read_bytes()).hexdigest() != (
            "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"):
        raise ValueError("expected TLA+ tools 1.7.4")
    check(work, ["lean", "--version"], True, "Lean (version 4.19.0,")
    lean = ["lean", "-DwarningAsError=true"]
    tlc = ["java", "-cp", str(jar), "tlc2.TLC", "-workers", "1"]
    return lean, tlc


def verify(work, mutation, details):
    lean, tlc = tools(work)
    for model in ("Reuse", "Mode"):
        for suffix in ("lean", "tla", "cfg"):
            name = f"{model}.{suffix}"
            shutil.copyfile(Path(__file__).with_name(name), work / name)
    if not mutation:
        check(work, [*lean, "Reuse.lean"], True, "'reuse_iff' does not depend on any axioms")
        details["distinct"] = {"Reuse": check_model(work, tlc, "Reuse", 8, 16)}
        check(work, [*lean, "Mode.lean"], True, "'strict_mode' does not depend on any axioms")
        details["distinct"]["Mode"] = check_model(work, tlc, "Mode", 4, 8)
        return ["reuse_iff", "Safe", "Complete", "strict_mode", "StrictReadOnly", "Dispatch"]
    source = work / "Reuse.lean"
    source.write_text(source.read_text().replace("else if reason then", "else if (reason || touched) then"))
    cfg = work / "Reuse.cfg"
    cfg.write_text(cfg.read_text().replace("SkipReason = FALSE", "SkipReason = TRUE"))
    check(work, [*lean, "Reuse.lean"], False, "tactic 'decide' proved", "disposition true false false", "is false")
    check(work, [*tlc, "Reuse"], False, "Invariant Safe is violated", 'phase = "reused"', "reason = FALSE")
    source = work / "Mode.lean"
    source.write_text(source.read_text().replace("if strict && verify", "if false"))
    cfg = work / "Mode.cfg"
    cfg.write_text(cfg.read_text().replace("AllowConflict = FALSE", "AllowConflict = TRUE"))
    check(work, [*lean, "Mode.lean"], False, "tactic 'decide' proved", "mode true true", "is false")
    check(work, [*tlc, "Mode"], False, "Invariant StrictReadOnly is violated",
          'phase = "execute"', "strict = TRUE", "verify = TRUE")
    return ["lean_missing_reason", "tlc_missing_reason", "lean_flag_conflict", "tlc_flag_conflict"]


if __name__ == "__main__":
    request = json.load(sys.stdin)
    details = {}
    with tempfile.TemporaryDirectory() as tmp:
        checks = verify(Path(tmp), request["engine"] == "mutation", details)
    if request["engine"] == "mutation":
        from implementation import reject
        reject(request["inputs"], "reuse", "affected.py",
               'return "reused" if reason else "needs_reuse"', 'return "reused"',
               "python", "100", "reused", "needs_reuse")
        checks.append("python_missing_reason")
    details["completed"] = len(checks)
    print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details=details)))
