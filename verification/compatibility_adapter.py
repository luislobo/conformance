"""Compare the legacy commands with the corresponding CLI operations."""
import json
import subprocess
import sys

from fixture import ROOT, project


def observe(run, row):
    entry = row["entry"]
    mode = {"gate": "verify", "refinement": "prove"}[entry]
    command = {"legacy": [sys.executable, "-B", ROOT / (entry + ".py")],
               "cli": ["conformance", mode, "--json"]}[sys.argv[1]]
    selector = "absent" if row["condition"] == "missing" else "alpha"
    proc = run(*command, "--rule", selector, check=False)
    reply = json.loads(proc.stdout)
    if proc.returncode == 1:
        if "no matching contracts" in reply["error"]:
            return "unknown"
        if "model: mismatch at zero:" in reply["error"]:
            return "rejected"
    if proc.returncode == 0:
        result, = reply["results"]
        action = result["action"]
        expected = {"verify": {"cases": 2, "adapters": 2}, "prove": None}
        if (result["id"] == selector and result.get("scenarios") == expected[action]
                and result["engines"]["proof"]["checks"] == ["invert"]):
            return action
    raise ValueError(reply)


request = json.load(sys.stdin)
cases = request["cases"]
if sys.argv[1] == "lean":
    bits = ["".join("1" if value else "0" for value in (
        row["entry"] == "gate", row["condition"] != "missing", row["condition"] != "mismatch"))
        for row in cases]
    output = subprocess.check_output(["lean", "-DwarningAsError=true", "--run", "Compatibility.lean", *bits],
                                     text=True)
    audit, *answers = output.splitlines()
    if audit != "'dispatch_iff' does not depend on any axioms":
        raise ValueError(audit)
else:
    answers = []
    with project() as (root, run):
        path = root / "cases.csv"
        original = path.read_text()
        for row in cases:
            broken = row["condition"] == "mismatch"
            path.write_text(original.replace("invert,0,1", "invert,0,0") if broken else original)
            answers.append(observe(run, row))
rows = [dict(id=row["id"], actual=[answer]) for row, answer in zip(cases, answers, strict=True)]
print(json.dumps(dict(run=request["run"], rows=rows)))
