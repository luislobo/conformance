"""Compare skill decisions and real PR receipts with the executable Lean model."""
from copy import deepcopy
import json
import subprocess
import sys

from fixture import SCRIPTS, project


def alter(data, fault):
    results = data["results"]
    first = results[0]
    if fault == "ok":
        return None
    if fault in ("head", "base"):
        data[fault] = "0" * 40
    elif fault == "selection":
        data["affected"].pop()
    elif fault == "excluded":
        data["excluded"].append("unknown")
    elif fault == "typed-flag":
        data["dirty"] = 0
    elif fault in ("missing", "duplicate", "reordered"):
        if fault == "missing":
            results.pop()
        elif fault == "duplicate":
            results[1] = first
        else:
            results.reverse()
        return "missing, extra or out-of-order"
    elif fault == "proof-only":
        first["action"] = "prove"
        del first["scenarios"]
        return "expected full verify evidence"
    elif fault in ("missing-check", "case-count"):
        if fault == "missing-check":
            first["engines"]["proof"]["checks"] = []
        else:
            first["scenarios"]["cases"] = 2.0
        return "invalid or stale report"
    elif fault in ("file", "core"):
        group, name = ("files", "switch.py") if fault == "file" else ("core", "cli.py")
        first["inputs"][group][name] = "0" * 64
        return f"stale evidence for {name}"
    else:
        raise ValueError(fault)
    return "stale or different PR scope"


def validate(root, run, original, flags):
    saved = deepcopy(original)
    faults = [flag for flag in flags if flag != "ok"]
    fault, = faults or ["ok"]
    reason = alter(saved, fault)
    receipt = root.parent / "receipt.json"
    receipt.write_text(json.dumps(saved))
    process = run(sys.executable, "-B", SCRIPTS / "validate_evidence.py", receipt,
                  "--base", "HEAD^", "--head", original["head"], check=False)
    reply = json.loads(process.stdout)
    if process.returncode == 1 and reason and reason in reply.get("error", ""):
        return "reject"
    if (process.returncode == 0 and reply["head"] == original["head"]
            and reply["base"] == original["base"] and reply["cases"] == 4
            and [c["id"] for c in reply["contracts"]] == ["alpha", "beta"]):
        return "validated"
    raise ValueError((fault, reply))


request = json.load(sys.stdin)
cases = request["cases"]
flags = [tuple(r[k] for k in (("blocked", "dirty", "selected") if r["rule"] == "eligibility"
                              else ("revision", "scope", "complete", "fresh"))) for r in cases]
if sorted("".join(f) for f in flags if len(f) == 3) != [format(i, "03b") for i in range(8)]:
    raise ValueError("incomplete truth table")
if sys.argv[1] == "python":
    sys.path.insert(0, str(SCRIPTS))
    from assess_pr import classify
    with project() as (root, run):
        receipt = json.loads(run("conformance", "affected", "--base", "HEAD^", "--verify", "--json").stdout)
        answers = [classify(*(v == "1" for v in f)) if len(f) == 3 else validate(root, run, receipt, f)
                   for f in flags]
elif sys.argv[1] == "lean":
    bits = ["".join(f) if len(f) == 3 else "".join("1" if v == "ok" else "0" for v in f) for f in flags]
    output = subprocess.check_output(["lean", "-DwarningAsError=true", "--run", "Skill.lean", *bits],
                                     text=True)
    a, b, *answers = output.splitlines()
    if [a, b] != [f"'{name}_iff' does not depend on any axioms" for name in ("eligible", "evidence")]:
        raise ValueError((a, b))
else:
    raise ValueError("unknown adapter")
rows = [dict(id=row["id"], actual=[answer]) for row, answer in zip(cases, answers, strict=True)]
print(json.dumps(dict(run=request["run"], rows=rows)))
