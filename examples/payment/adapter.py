"""Exercise the checked-in payment functions with exact, nonnegative signed-long inputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
FIELDS = ["total", "paid", "amount", "seen", "current"]


def exercise(language, values):
    if language == "python":
        # Always use the current bytes, even after a same-size edit within one second.
        namespace = {}
        path = ROOT / "payment.py"
        exec(compile(path.read_bytes(), str(path), "exec"), namespace)
        return [str(namespace["allow"](*row)).lower() for row in values]
    argv = [str(v) for row in values for v in row]
    with tempfile.TemporaryDirectory() as work:
        if language == "java":
            subprocess.run(["javac", "-proc:none", "-d", work, "Payment.java", "Probe.java"],
                           cwd=ROOT, check=True)
            cmd = ["java", "-cp", work, "Probe"]
        elif language == "node":
            cmd = ["node", "probe.mjs"]
        else:
            raise ValueError(language)
        return subprocess.check_output(cmd + argv, cwd=ROOT, text=True).splitlines()


if __name__ == "__main__":
    request = json.load(sys.stdin)
    cases = request["cases"]
    values = [[int(c[k]) for k in FIELDS] for c in cases]
    if any(not 0 <= x < 2**63 for row in values for x in row):
        raise ValueError("outside payment input domain")
    outputs = exercise(sys.argv[1], values)
    print(json.dumps(dict(run=request["run"], rows=[
        dict(id=c["id"], actual=[out]) for c, out in zip(cases, outputs, strict=True)])))
