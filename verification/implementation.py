"""Require each temporary source fault to produce its own scenario counterexample."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def mutate(source, before, after):
    if source.count(before) != 1 or before == after:
        raise ValueError(f"expected one mutation target: {before!r}")
    return source.replace(before, after)


def check_failure(code, reply, adapter, case, observed, expected):
    got = dict(id=case, actual=[observed])
    want = dict(id=case, actual=[expected])
    message = f"{adapter}: mismatch at {case}: {got!r} vs {want!r}"
    if code != 1 or reply != {"error": message}:
        raise ValueError(f"expected {message}, got exit {code} with {reply}")


def reject(inputs, matrix, path, before, after, *counterexample):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in inputs["files"]:
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError(f"invalid input path: {name}")
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        source = work / path
        source.write_text(mutate(source.read_text(), before, after))
        # Check only the scenarios so the mutation engine never calls itself.
        proc = subprocess.run([sys.executable, "-B", "cli.py", "check", f"verification/{matrix}.json",
                               "--json"], cwd=work, capture_output=True, text=True, timeout=90)
        check_failure(proc.returncode, json.loads(proc.stdout), *counterexample)
