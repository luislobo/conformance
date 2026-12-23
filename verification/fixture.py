"""Exercise the source CLI in an isolated project with two real contracts."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/conformance/scripts"


@contextmanager
def project(*, check_details=False):
    with TemporaryDirectory() as tmp:
        home = Path(tmp)
        root = home / "project"
        root.mkdir()
        cli = home / "conformance"
        command = shlex.join([sys.executable, "-B", str(ROOT / "cli.py")])
        cli.write_text(f'#!/bin/sh\nexec {command} "$@"\n')
        cli.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["PATH"] = str(home) + os.pathsep + env["PATH"]

        def run(*args, check=True):
            return subprocess.run(args, cwd=root, env=env, text=True, capture_output=True,
                                  check=check, timeout=30)

        git = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
               "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        run(*git, "init", "-q")
        run(*git, "commit", "--allow-empty", "-qm", "baseline")
        shutil.copyfile(Path(__file__).with_name("switch.py"), root / "switch.py")
        (root / "cases.csv").write_text("id,rule,bit,value\nzero,invert,0,1\none,invert,1,0\n")
        adapters = {name: ["python3", "-B", "switch.py", name] for name in ("model", "runtime")}
        matrix = dict(cwd="matrix", cases="cases.csv", sequence=["zero", "one"], outputs=["value"],
                      rules={"invert": {"model": "subtraction", "runtime": "xor"}}, adapters=adapters)
        (root / "matrix.json").write_text(json.dumps(matrix))
        proof = dict(command=["python3", "-B", "switch.py"], checks=["invert"], scope="Both bits")
        for name in ("alpha", "beta"):
            engine = proof.copy()
            if check_details and name == "alpha":
                engine["detail_checks"] = {
                    "visit": {"path": ["truth.table", "visited"], "minimum": 1},
                    "result": {"path": ["truth.table", "last"], "equals": 0},
                }
            spec = dict(version=1, id=name, matrix="matrix.json", rules=["invert"],
                        adapters=list(adapters), inputs=["switch.py"], assumptions=["Binary input"],
                        engines={"proof": engine})
            (root / f"{name}.contract.json").write_text(json.dumps(spec))
        run(*git, "add", ".")
        run(*git, "commit", "-qm", "add contracts")
        yield root, run
