"""Run the canonical charge proof or its four deliberate faults."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

import refinement


def mutations():
    killed = []
    for name, before, after, theorem in [
        ("Payment.java", "seen == current", "seen >= current", "java_equivalent"),
        ("Payment.java", "(amount <= (total - paid))", "((paid + amount) <= total)", "java_in_range"),
        ("payment.py", "amount > 0", "amount >= 0", "python_equivalent"),
        ("payment.mjs", "amount <= ", "amount < ", "node_equivalent"),
    ]:
        with tempfile.TemporaryDirectory() as work:
            directory = Path(work)
            for source in refinement.LANGUAGES.values():
                shutil.copyfile(source, directory / source)
            path = directory / name
            text = path.read_text()
            if text.count(before) != 1:
                raise ValueError(f"missing unique mutation target in {name}")
            path.write_text(text.replace(before, after))
            try:
                refinement.verify(directory)
            except ValueError as exc:
                if theorem not in str(exc).splitlines()[0].split(", "):
                    raise
                killed.append(theorem)
            else:
                raise ValueError(f"mutation survived: {theorem}")
    return killed


def prove(request):
    report = refinement.verify()
    files = request["inputs"]["files"]
    for source, digest in {**report["sources"], "Payment.lean": report["model"]}.items():
        if files[source] != digest:
            raise ValueError(f"wrong proof for {source}")
    return list(report["axioms"]), report


if __name__ == "__main__":
    request = json.load(sys.stdin)
    if request["engine"] == "proof":
        checks, details = prove(request)
    elif request["engine"] == "mutation":
        checks = mutations()
        details = {"killed": len(checks)}
    else:
        raise ValueError("unsupported engine")
    print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details=details)))
