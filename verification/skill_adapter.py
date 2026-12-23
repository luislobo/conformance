"""Compare the installed skill's classification logic with the Lean model."""
import json
from pathlib import Path
import subprocess
import sys

request = json.load(sys.stdin)
cases = request["cases"]
flags = ["".join(row[k] for k in ("blocked", "dirty", "selected")) for row in cases]
if sorted(flags) != [format(i, "03b") for i in range(8)]:
    raise ValueError("incomplete truth table")
if sys.argv[1] == "python":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/conformance/scripts"))
    from assess_pr import classify
    answers = [classify(*(v == "1" for v in bits)) for bits in flags]
elif sys.argv[1] == "lean":
    output = subprocess.check_output(["lean", "-DwarningAsError=true", "--run", "Skill.lean", *flags],
                                     text=True)
    audit, *answers = output.splitlines()
    if audit != "'eligible_iff' does not depend on any axioms":
        raise ValueError(audit)
else:
    raise ValueError("unknown adapter")
rows = [dict(id=row["id"], actual=[answer]) for row, answer in zip(cases, answers, strict=True)]
print(json.dumps(dict(run=request["run"], rows=rows)))
