"""Observe the tutorial controller and models without access to the answer columns."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

TUTORIAL = Path(__file__).resolve().parent / "tutorial"
MODEL = TUTORIAL / "models/lean/StaleDeparture.lean"
TLC_SHA = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"


def native(steps, faulty):
    sys.path.insert(0, str(TUTORIAL))
    from examples.replay import MovementOnly
    from examples.stale_departure import Controller

    c = MovementOnly() if faulty else Controller()
    for op, vehicle in steps:
        if op == "Enter" and not c.enter_eastbound(vehicle):
            raise ValueError("unexpected refusal to enter")
        if op == "Receive":
            c.receive_eastbound_departure(vehicle)
        if op == "Close":
            c.close()
        if op == "Try":
            c.advance()
        yield c.phase.value, str(c.eastbound_occupant or 0)


def tlc_jar():
    jar = Path(os.environ["TLA2TOOLS_JAR"]).resolve()
    if hashlib.sha256(jar.read_bytes()).hexdigest() != TLC_SHA:
        raise ValueError("expected TLA+ tools 1.7.4")
    return jar


def tlc(steps):
    jar = tlc_jar()
    events = ", ".join('<<"%s", %d>>' % pair for pair in steps)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        for file in ("Replay.tla", "StaleDeparture.tla"):
            shutil.copyfile(TUTORIAL / "models/tla" / file, root / file)
        probe = Path("Probe.template").read_text().replace("@EVENTS@", events)
        (root / "Probe.tla").write_text(probe)
        (root / "Probe.cfg").write_text(
            'SPECIFICATION Run\nCONSTANT Fault = "none"\nCONSTANT Events <- Input\n'
            'INVARIANT Observed\nINVARIANT NoConflictingGreenWithOccupant\n')
        text = subprocess.check_output(
            ["java", "-Xmx512m", "-cp", str(jar), "tlc2.TLC", "-workers", "1",
             "-metadir", "states", "Probe.tla"], text=True, cwd=root, timeout=90)
    rows = re.findall(r'<<"OBS", (\d+), "(\w+)", (\d+)>>', text)
    if [int(row[0]) for row in rows] != list(range(1, len(steps) + 1)):
        raise ValueError("incomplete or reordered TLC observations")
    return [(phase, slot) for _, phase, slot in rows]


def lean(steps):
    commands = ",".join('("%s",%d)' % pair for pair in steps)
    harness = Path("Exercise.template").read_text().replace("@EVENTS@", commands)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "Exercise.lean"
        source.write_text(MODEL.read_text() + harness)
        result = subprocess.check_output(["lean", "-DwarningAsError=true", "--run", source],
                                         text=True, timeout=60)
    return re.findall(r'^OBS (\w+) (\d+)$', result, re.M)


def observe(mode, cases):
    steps = [(c["event"], int(c["vehicle"])) for c in cases]
    for op, vehicle in steps:
        if op not in {"Init", "Enter", "Receive", "Try", "Leave", "Close"} or vehicle not in range(3):
            raise ValueError("invalid lesson 6 event")
    if mode in ("python", "fault"):
        output = native(steps, mode == "fault")
    else:
        output = {"tlc": tlc, "lean": lean}[mode](steps)
    return [dict(id=c["id"], actual=list(row)) for c, row in zip(cases, output, strict=True)]


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(json.dumps(dict(run=request["run"], rows=observe(sys.argv[1], request["cases"]))))
