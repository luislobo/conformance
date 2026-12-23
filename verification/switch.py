"""Finite two-input fixture for the repository's own CLI checks."""
import json
import sys


def invert(bit):
    return bit ^ 1


request = json.load(sys.stdin)
if request.get("engine") == "proof":
    values = [invert(i) for i in (0, 1)]
    if values != [1, 0]:
        raise ValueError("invalid truth table")
    reply = dict(status="pass", checks=["invert"],
                 details={"truth.table": {"visited": len(values), "last": values[-1]}})
else:
    operation = {"model": lambda x: 1 - x, "runtime": invert}[sys.argv[1]]
    reply = dict(rows=[dict(id=r["id"], actual=[str(operation(int(r["bit"])))])
                       for r in request["cases"]])
print(json.dumps(dict(run=request["run"], **reply)))
