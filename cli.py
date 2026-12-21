"""Run scenario checks or the restricted payment-v1 profile in the current workspace."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

if __package__:
    from . import conformance, gate, refinement
else:
    import conformance
    import gate
    import refinement


PROFILE = Path("examples/payment")
MATRIX = PROFILE / "matrix.json"
FILES = ("matrix.json", "cases.csv", "adapter.py", "Probe.java", "probe.mjs",
         *refinement.LANGUAGES.values())


def initialize(directory):
    target = directory / PROFILE
    target.mkdir(parents=True, exist_ok=False)
    for name in FILES:
        shutil.copyfile(refinement.EXAMPLE / name, target / name)
    return {"created": str(target / "matrix.json")}


def discover(directory):
    """Inspect configuration only, never evaluate adapter commands."""
    conformance.require(directory.is_dir(), f"missing directory {directory}")
    found = []
    for root, dirs, files in os.walk(directory):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in
                         {"build", "dist", "node_modules", "__pycache__"})
        if "matrix.json" in files:
            path = Path(root) / "matrix.json"
            commands, cases, _ = conformance.load(path)
            found.append({"path": str(path), "rules": sorted({row["rule"] for row in cases}),
                          "cases": len(cases), "adapters": sorted(commands)})
    return {"matrices": found}


def doctor():
    tools, issues = {}, []
    for name, command, minimum in [
        ("python3", ["python3", "--version"], (3, 10)),
        ("java", ["java", "-version"], (11,)),
        ("javac", ["javac", "-version"], (11,)),
        ("node", ["node", "--version"], (18,)),
        ("lean", [refinement.lean_command(), "--version"], (4, 19, 0)),
    ]:
        try:
            output = subprocess.check_output(command, cwd=refinement.ROOT, text=True,
                                             stderr=subprocess.STDOUT, timeout=30)
            tools[name] = output.strip().splitlines()[0] if output.strip() else ""
            numbers = re.search(r"\d+(?:\.\d+)*", tools[name])
            version = tuple(map(int, numbers[0].split("."))) if numbers else ()
            if (version != minimum if name == "lean" else version < minimum):
                issues.append(name)
        except (OSError, subprocess.SubprocessError) as exc:
            tools[name] = str(exc)
            issues.append(name)
    return {"tools": tools, "missing_or_incompatible": issues}


def mutate():
    gate.run(MATRIX)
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
                shutil.copyfile(PROFILE / source, directory / source)
            path = directory / name
            text = path.read_text()
            conformance.require(text.count(before) == 1, f"missing unique mutation target in {name}")
            path.write_text(text.replace(before, after))
            try:
                refinement.verify(directory)
            except ValueError as exc:
                if theorem not in str(exc).splitlines()[0].split(", "):
                    raise
                killed.append(theorem)
            else:
                raise ValueError(f"mutation survived: {theorem}")
    return {"rejected": killed}


def read_evidence(path):
    data = json.loads(path.read_bytes(), object_pairs_hook=conformance.unique)
    conformance.require(isinstance(data, dict) and data.get("profile") == "payment-v1",
                        "expected payment-v1 evidence")
    return data


def execute(args):
    if args.action == "doctor":
        return doctor()
    if args.action == "init":
        return initialize(args.directory)
    if args.action == "discover":
        return discover(args.directory)
    if args.action == "check":
        count, adapters = conformance.check(args.manifest)
        return {"cases": count, "adapters": adapters}
    if args.action == "prove":
        return refinement.verify(args.directory)
    if args.action == "verify":
        conformance.require(args.rule == "charge", "payment-v1 only supports rule charge")
        conformance.require(args.require_level == 4,
                            f"cannot certify L{args.require_level}. Only L4 and conditional subset proofs available")
        data = gate.run(MATRIX)
        if args.compare:
            conformance.require(data == read_evidence(args.compare), "evidence differs from fresh run")
        return data
    if args.action == "mutate":
        return mutate()
    data = read_evidence(args.evidence)
    gate.validate_snapshot(MATRIX, data)
    return {"profile": data["profile"], "cases": data["scenarios"]["cases"],
            "adapters": data["scenarios"]["adapters"], "recorded": data["proof"]["status"],
            "scope": "Unsigned report with matching local hashes. No checks rerun."}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = Parser(description=__doc__, epilog="Use --json with any command for structured output.")
    actions = parser.add_subparsers(dest="action", required=True)
    for name, help_text in [
        ("init", "create a synthetic examples/payment workspace without overwriting"),
        ("doctor", "check runtime and proof prerequisites"),
        ("discover", "inspect matrix.json files without executing adapters"),
        ("check", "run a trusted scenario manifest"),
        ("prove", "check three canonical payment sources with Lean"),
        ("verify", "run the combined payment-v1 gate"),
        ("mutate", "require rejection of four payment mutations in temporary copies"),
        ("report", "summarize a saved payment report and check local hashes"),
    ]:
        cmd = actions.add_parser(name, help=help_text, description=help_text)
        if name in ("init", "discover", "prove"):
            cmd.add_argument("directory", nargs="?", type=Path,
                             default=PROFILE if name == "prove" else Path("."))
        if name == "check":
            cmd.add_argument("manifest", type=Path)
        if name == "verify":
            cmd.add_argument("--rule", default="charge")
            cmd.add_argument("--compare", type=Path)
            cmd.add_argument("--require-level", type=int, default=4)
        if name == "report":
            cmd.add_argument("evidence", type=Path)
            cmd.add_argument("--format", choices=["markdown", "json"], default="markdown")
    argv = sys.argv[1:]
    structured = "--json" in argv
    try:
        args = parser.parse_args([arg for arg in argv if arg != "--json"])
        structured |= getattr(args, "format", None) == "json"
        result = execute(args)
        if args.action == "report" and not structured:
            print("# Payment verification\n")
            print(f"Recorded {result['cases']} cases across {result['adapters']} adapters.")
            print(f"\nProof status: {result['recorded']}.\n\n{result['scope']}")
        else:
            print(json.dumps(result, indent=2, sort_keys=True))
        return 1 if result.get("missing_or_incompatible") else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, csv.Error,
            subprocess.SubprocessError) as exc:
        if structured:
            print(json.dumps({"error": str(exc)}))
        else:
            print(f"conformance: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
