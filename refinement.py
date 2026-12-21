"""Generate and check certificates for the restricted payment expression language."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / "examples/payment"
FORMAL = ROOT / "formal/Payment.lean"
LANGUAGES = {"java": "Payment.java", "python": "payment.py", "node": "payment.mjs"}
OPS = {"==": "eq", "===": "eq", ">": "gt", ">=": "ge", "<": "lt", "<=": "le"}
ATOMS = {"total", "paid", "amount", "seen", "current", "0", "0n"}
TOKEN = re.compile(r"===|==|&&|>=|<=|[()<>+-]|[a-zA-Z0-9_]+")


def extract(source):
    """Suggest a typed tree. Lean must reconstruct the complete original file from it."""
    match = re.search(r"\breturn ([^;\n]+)", source)
    if not match:
        raise ValueError("unsupported function")
    expression = match[1]
    tokens = TOKEN.findall(expression)
    if "".join(tokens) != expression.replace(" ", "") or len(tokens) > 120:
        raise ValueError("unsupported expression")
    stream = iter(tokens)

    def parse():
        token = next(stream, None)
        if token in ATOMS:
            return "term", "." + ("zero" if token in ("0", "0n") else token)
        if token != "(":
            raise ValueError(f"unsupported token {token!r}")
        left_type, left = parse()
        op = next(stream, None)
        right_type, right = parse()
        if next(stream, None) != ")" or left_type != right_type:
            raise ValueError("unsupported grouping or operand types")
        if left_type == "term":
            if op in OPS:
                return "rule", f"(.cmp .{OPS[op]} {left} {right})"
            if op in ("+", "-"):
                return "term", f"(.{'add' if op == '+' else 'sub'} {left} {right})"
        if left_type == "rule" and op in ("&&", "and"):
            return "rule", f"(.both {left} {right})"
        raise ValueError(f"unsupported operator {op!r}")

    kind, tree = parse()
    if kind != "rule" or next(stream, None) is not None:
        raise ValueError("unsupported return expression")
    return tree


def certificate(lang, data):
    source = data.decode("ascii")
    if not re.fullmatch(r"[ -~\n]+", source):
        raise ValueError("unsupported source encoding")
    tree = extract(source)
    proof = f"""
def {lang}_rule : Rule := {tree}
def {lang}_text : String := {json.dumps(source)}

theorem {lang}_source : render .{lang} {lang}_rule = {lang}_text := by rfl

theorem {lang}_equivalent (i : Input) (_h : domain i) :
    accepts i {lang}_rule ↔ authorized i := by
  simp [{lang}_rule, accepts, compareInts, value, authorized]
  <;> omega
"""
    safety = "by intro h; contradiction"
    equivalence = lang + "_equivalent"
    if lang == "java":
        proof += """
theorem java_in_range (i : Input) (h : domain i) : inRange i java_rule := by
  simp [domain, valid] at h
  simp [java_rule, inRange, safe, value, fits]
  <;> omega
"""
        safety = "fun _ => java_in_range"
        equivalence = ("fun i h => (java_agrees i java_rule (java_in_range i h)).trans "
                       "(java_equivalent i h)")
    return proof + f"""
theorem {lang}_refines : Refines .{lang} {lang}_text :=
  ⟨{lang}_rule, {lang}_source, {safety}, {equivalence}⟩
#print axioms {lang}_refines
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def lean_command():
    local = ROOT / ".tools/lean-4.19.0-linux/bin/lean"
    return str(local) if local.exists() else "lean"


def verify(project=EXAMPLE):
    lean = lean_command()
    version = subprocess.check_output([lean, "--version"], text=True, cwd=ROOT).strip()
    if not version.startswith("Lean (version 4.19.0,"):
        raise ValueError(f"expected Lean 4.19.0, got {version}")
    sources = {file: (project / file).read_bytes() for file in LANGUAGES.values()}
    contract = FORMAL.read_bytes()
    model = contract.decode()
    for lang, file in LANGUAGES.items():
        model += certificate(lang, sources[file])
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "Check.lean"
        path.write_text(model)
        result = subprocess.run([lean, "-DwarningAsError=true", str(path)], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, timeout=60)
    if result.returncode:
        failures = []
        for number in re.findall(r"Check.lean:(\d+):\d+: error:", result.stdout):
            previous = model.splitlines()[:int(number)]
            failures.append(next((s.split()[1] for s in reversed(previous)
                                  if s.startswith("theorem ")), "model"))
        raise ValueError(", ".join(failures) + "\n" + result.stdout)
    audits = {}
    for lang in LANGUAGES:
        name = lang + "_refines"
        line = re.search(rf"^'{name}' depends on axioms: \[([^\]]+)\]$", result.stdout, re.M)
        if not line:
            raise ValueError(f"missing axiom audit for {name}: {result.stdout}")
        axioms = sorted(x.strip() for x in line[1].split(","))
        if set(axioms) - {"propext", "Classical.choice", "Quot.sound"}:
            raise ValueError(f"unexpected axioms for {name}: {axioms}")
        audits[name] = axioms
    if FORMAL.read_bytes() != contract or any((project/k).read_bytes() != v for k, v in sources.items()):
        raise ValueError("changed inputs during verification")
    return {"status": "proved-under-subset-semantics", "lean": version, "axioms": audits,
            "sources": {k: digest(v) for k, v in sources.items()},
            "model": digest(contract), "certificate": digest(model.encode())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", nargs="?", type=Path, default=EXAMPLE)
    try:
        print(json.dumps(verify(cli.parse_args().directory), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        cli.error(str(exc))
