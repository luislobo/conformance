"""Run the canonical charge proof or its four deliberate faults."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import refinement


def challenge_spec():
    """Check the same witnesses against the original and a weakened model alone."""
    model = refinement.FORMAL.read_text()
    guard = "i.current = i.seen"
    if model.count(guard) != 1:
        raise ValueError("expected a unique revision guard")
    weakened = model.replace(guard, "i.current ≤ i.seen")
    # Only the future decision should flip. Check both outcomes positively
    # so an unrelated Lean error can never count as a detected mutation.
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "Witness.lean"
        for spec, future in ((model, "¬ "), (weakened, "")):
            source.write_text(spec + f"""
example : authorized ⟨10000, 4000, 3000, 2, 2⟩ := by unfold authorized; decide
example : ¬ authorized ⟨10000, 4000, 3000, 1, 2⟩ := by unfold authorized; decide
example : {future}authorized ⟨10000, 4000, 3000, 3, 2⟩ := by unfold authorized; decide
""")
            subprocess.run([refinement.lean_command(), "-DwarningAsError=true", source],
                           check=True, stdout=sys.stderr, timeout=60)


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
        challenge_spec()
        details = {"killed": len(checks), "spec_future": True}
        checks.append("spec_future")
    else:
        raise ValueError("unsupported engine")
    print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details=details)))
