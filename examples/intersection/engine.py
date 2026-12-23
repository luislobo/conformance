"""Check the original tutorial theorems and its intentional movement-only defect."""
import csv
import json
import re
import subprocess
import sys

from adapter import MODEL, observe


def prove():
    version = subprocess.check_output(["lean", "--version"], text=True).strip()
    if not version.startswith("Lean (version 4.19.0,"):
        raise ValueError("expected Lean 4.19.0")
    result = subprocess.check_output(["lean", "-DwarningAsError=true", MODEL], text=True, timeout=60)
    audit = {}
    for name in ("stale_departure_preserves_occupant", "matching_departure_clears_occupant"):
        match = re.search(rf"^'StaleDeparture\.{name}' depends on axioms: \[([^\]]+)\]$", result, re.M)
        if not match or match[1] != "propext":
            raise ValueError(f"missing or unexpected axiom audit for {name}")
        audit[name] = [match[1]]
    return list(audit), {"axioms": audit, "lean": version, "audited": len(audit)}


def mutate():
    with open("trace.csv", newline="") as stream:
        cases = [{k: row[k] for k in ("id", "event", "vehicle")} for row in csv.DictReader(stream)]
    good = observe("python", cases)
    bad = observe("fault", cases)
    if good[:6] != bad[:6] or [row["id"] for row in bad[6:8]] != ["07", "08"]:
        raise ValueError("unexpected trace prefix")
    if [row["actual"] for row in good[6:8]] != [["AllRed", "2"], ["AllRed", "2"]]:
        raise ValueError("baseline must retain vehicle 2 and block advance")
    if [row["actual"] for row in bad[6:8]] != [["AllRed", "0"], ["ConflictingGreen", "0"]]:
        raise ValueError("movement-only control failed to reproduce")
    return ["stale-release-07", "early-advance-08"], {
        "first_difference": bad[6]["id"], "baseline_phase": good[7]["actual"][0],
        "fault_phase": bad[7]["actual"][0],
    }


if __name__ == "__main__":
    request = json.load(sys.stdin)
    checks, details = {"proof": prove, "mutation": mutate}[request["engine"]]()
    print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details=details)))
