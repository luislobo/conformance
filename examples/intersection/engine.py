"""Check the original tutorial theorems and its intentional movement-only defect."""
import csv
import json
import re
import subprocess
import sys

from pathlib import Path
from tempfile import TemporaryDirectory

from adapter import MODEL, TUTORIAL, observe, tlc_jar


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


def weaken(source):
    clause = "=> physical = Empty"
    if source.count(clause) != 1:
        raise ValueError("expected one physical occupancy clause")
    return source.replace(clause, "=> recorded = Empty")


def explore(source, fault):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "StaleDeparture.tla").write_text(source)
        (root / "StaleDeparture.cfg").write_text(
            f'SPECIFICATION Spec\nCONSTANT Fault = "{fault}"\n'
            'INVARIANT NoConflictingGreenWithOccupant\n')
        run = subprocess.run(
            ["java", "-Xmx512m", "-cp", str(tlc_jar()), "tlc2.TLC", "-workers", "1",
             "-metadir", "states", "-coverage", "1", "StaleDeparture.tla"],
            cwd=root, text=True, capture_output=True, timeout=90)
    if run.returncode == 12 and "Invariant NoConflictingGreenWithOccupant is violated." in run.stdout:
        return "unsafe", run.stdout
    states = re.findall(r"^(\d+) states generated, (\d+) distinct states found, 0 states left on queue\.$",
                        run.stdout, re.M)
    if (run.returncode or len(states) != 1 or "No error has been found." not in run.stdout
            or not re.search(r"^<NoConflictingGreenWithOccupant line [^\n]+>\n +line [^\n]+: [1-9]",
                             run.stdout, re.M)):
        raise ValueError("incomplete occupancy exploration: " + (run.stdout + run.stderr)[-1100:])
    return "complete", int(states[0][1])


def challenge():
    source = (TUTORIAL / "models/tla/StaleDeparture.tla").read_text()
    baseline = explore(source, "none")
    status, trace = explore(source, "movementOnly")
    if baseline != ("complete", 17) or status != "unsafe":
        raise ValueError("expected the fault only on the movement-only controller")
    states = re.split(r"^State \d+: ", trace, flags=re.M)[1:]
    if len(states) != 8:
        raise ValueError("expected the eight-state counterexample")
    for state, event, phase in ((states[6], "ReceiveDeparture", "AllRed"),
                                (states[7], "Advance", "ConflictingGreen")):
        fields = dict(re.findall(r"^/\\ (\w+) = (.+)$", state, re.M))
        if not state.startswith("<" + event + " ") or fields != dict(
                departure="1", recorded="0", physical="2", nextId="3", phase=f'"{phase}"'):
            raise ValueError("expected vehicle 2 to remain after the stale departure")
    weak = explore(weaken(source), "movementOnly")
    if weak != ("complete", 20):
        raise ValueError("expected the recorded-only rule to mask the same fault")
    return dict(baseline_states=baseline[1], unsafe_state=len(states), weak_rule_states=weak[1])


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
    if good[-1] != {"id": "11", "actual": ["ConflictingGreen", "0"]}:
        raise ValueError("matching release must allow progress at step 11")
    return ["stale-release-07", "early-advance-08", "recorded-only-rule"], {
        **challenge(),
        "first_difference": bad[6]["id"], "baseline_phase": good[7]["actual"][0],
        "fault_phase": bad[7]["actual"][0],
    }


if __name__ == "__main__":
    request = json.load(sys.stdin)
    checks, details = {"proof": prove, "mutation": mutate}[request["engine"]]()
    print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details=details)))
