"""Run the reviewed payment matrix and its three source-bound Lean proofs."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

if __package__:
    from . import conformance, refinement
else:
    import conformance
    import refinement


def snapshot(matrix):
    inputs = {"matrix.json": matrix, **{name: matrix.parent / name for name in (
        "cases.csv", "adapter.py", "Probe.java", "probe.mjs", *refinement.LANGUAGES.values())}}
    inputs.update({name: refinement.ROOT / name for name in (
        "formal/Payment.lean", "lean-toolchain", "gate.py", "conformance.py", "refinement.py")})
    return {name: refinement.digest(path.read_bytes()) for name, path in inputs.items()}


def validate_snapshot(matrix, evidence):
    actual = snapshot(matrix)
    for name, digest in actual.items():
        conformance.require(evidence["inputs"].get(name) == digest, f"stale evidence for {name}")
    proof = evidence["proof"]
    for name in refinement.LANGUAGES.values():
        conformance.require(proof["sources"][name] == actual[name], f"wrong proof for {name}")
    conformance.require(proof["model"] == actual["formal/Payment.lean"], "wrong model")


def run(matrix):
    before = snapshot(matrix)
    config = json.loads(matrix.read_text(), object_pairs_hook=conformance.unique)
    conformance.require(isinstance(config, dict) and config.get("cases") == "cases.csv" and
                        config.get("outputs") == ["allowed"] and
                        list(config.get("rules", {})) == ["charge"], "expected payment matrix")
    adapters = config.get("adapters")
    conformance.require(isinstance(adapters, dict) and
                        set(adapters) == set(refinement.LANGUAGES), "missing payment adapter")
    for name, cmd in adapters.items():
        conformance.require(conformance.strings(cmd) and len(cmd) == 3 and cmd[0] == "python3"
                            and Path(cmd[1]).resolve() == (matrix.parent / "adapter.py").resolve()
                            and cmd[2] == name, f"unexpected {name} adapter")
    count, total = conformance.check(matrix)
    result = {"profile": "payment-v1", "inputs": before,
              "scenarios": {"cases": count, "adapters": total},
              "proof": refinement.verify(matrix.parent)}
    validate_snapshot(matrix, result)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--compare", type=Path, help="rerun and require the same evidence")
    args = cli.parse_args()
    try:
        result = run(refinement.EXAMPLE / "matrix.json")
        if args.compare:
            previous = json.loads(args.compare.read_text(), object_pairs_hook=conformance.unique)
            conformance.require(previous == result, "evidence differs from this run")
    except (OSError, KeyError, TypeError, ValueError, csv.Error, subprocess.SubprocessError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
    print("PASS payment-v1: scenarios and restricted source proofs", file=sys.stderr)


if __name__ == "__main__":
    main()
