"""Inspect and execute versioned verification contracts."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

if __package__:
    from . import affected, conformance, contracts, engines
else:
    import affected
    import conformance
    import contracts
    import engines

ROOT = Path(__file__).resolve().parent
require = conformance.require


def initialize(directory, example):
    if example is None:
        target = directory / ".conformance"
        target.mkdir(parents=True, exist_ok=False)
    else:
        contracts.identifier(example)
        source = ROOT / "examples" / example
        c = contracts.load(source / "contract.json")
        target = directory / "examples" / example
        target.mkdir(parents=True, exist_ok=False)
        for file in c.files:
            destination = target / file.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, destination)
    return {"created": str(target)}


def discover(directory):
    matrices = []
    for path in contracts.inventory(directory):
        if path.name == "matrix.json":
            commands, cases, _ = conformance.load(path)
            matrices.append({"path": str(path), "rules": sorted({c["rule"] for c in cases}),
                             "cases": len(cases), "adapters": sorted(commands)})
    return {"matrices": matrices, "contracts": [contracts.plan(c) for c in contracts.discover(directory)]}


def doctor(items):
    tools, issues = {}, []
    for c in items:
        for name, constraint in c.data.get("tools", {}).items():
            if name not in tools:
                try:
                    flag = "-version" if name in ("java", "javac") else "--version"
                    output = subprocess.check_output([name, flag], cwd=c.root, text=True,
                                                     stderr=subprocess.STDOUT, timeout=30)
                    tools[name] = output.strip().splitlines()[0] if output.strip() else ""
                except (OSError, subprocess.SubprocessError) as exc:
                    tools[name] = ""
                    issues.append(f"{name}: {exc}")
            match = re.search(r"\d+(?:\.\d+)*", tools[name])
            current = tuple(map(int, match[0].split("."))) if match else ()
            wanted = tuple(map(int, constraint[2:].split(".")))
            if (current != wanted if constraint.startswith("==") else current < wanted):
                issues.append(f"{c.id}: {name} {constraint}")
    return {"tools": tools, "missing_or_incompatible": issues}


def report(items, evidence, options=None):
    require(set(evidence) == {"version", "results"}
            and type(evidence["version"]) is int and evidence["version"] == 1
            and isinstance(evidence["results"], list), "invalid evidence format")
    results = evidence["results"]
    require(len(items) == len(results), "evidence scope differs from selected contracts")
    require(all(row.get("requirements") == results[0].get("requirements") for row in results),
            "inconsistent detail requirements across results")
    rows = []
    for c, result in zip(items, results, strict=True):
        engines.validate(c, result, options)
        rows.append({"id": c.id, "action": result["action"],
                     "cases": result.get("scenarios", {}).get("cases", 0),
                     "checks": {k: v["checks"] for k, v in result["engines"].items()},
                     "assumptions": result["assumptions"]})
        checked = {name: sorted(c.engines[name]["detail_checks"]) for name in result["engines"]
                   if "detail_checks" in c.engines[name]}
        if "requirements" in result:
            rows[-1]["requirements"] = result["requirements"]
        if options is not None:
            rows[-1]["requested_requirements"] = options
        if checked:
            rows[-1]["detail_checks"] = checked
    return {"contracts": rows, "cases": sum(r["cases"] for r in rows),
            "scope": "Unsigned evidence with matching local hashes. No checks rerun. "
                     "Engine details outside contract and CLI checks are opaque."}


def execute(args):
    options = None
    if getattr(args, "strict_details", False) or getattr(args, "require_detail", None):
        options = {"strict_details": args.strict_details, "require_detail": args.require_detail}
    if args.action == "affected":
        return affected.affected(args.base, args.exclude, args.verify, options)
    if args.action == "init":
        return initialize(args.directory, args.example)
    if args.action == "draft":
        return contracts.draft(args.manifest, args.id, args.input, args.assume)
    if args.action == "discover":
        return discover(args.directory)
    if args.action == "check":
        count, adapters = conformance.check(args.manifest)
        return {"cases": count, "adapters": adapters}
    items = contracts.select(args.contract or getattr(args, "directory", Path(".")), args.rule)
    if args.action == "plan":
        return {"contracts": [contracts.plan(c) for c in items]}
    if args.action == "doctor":
        return doctor(items)
    if args.action == "report":
        return report(items, contracts.read(args.evidence), options)
    if args.action == "verify":
        require(args.require_level == 4, f"cannot certify L{args.require_level}. Only L4 is a generic gate")
    result = {"version": 1, "results": engines.execute_many(items, args.action, options)}
    if args.action == "verify" and args.compare:
        require(engines.same_json(result, contracts.read(args.compare)), "evidence differs from fresh run")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    local = ROOT / ".tools/lean-4.19.0-linux/bin"
    if local.is_dir() and not shutil.which("lean"):
        os.environ["PATH"] = os.environ["PATH"] + os.pathsep + str(local)
    parser = Parser(description=__doc__, epilog="Use --json with any command for structured output.")
    actions = parser.add_subparsers(dest="action", required=True)
    for name, text in [
        ("init", "create an empty project directory or explicitly copy an example"),
        ("affected", "inspect Git changes and optionally verify affected contracts"),
        ("discover", "inspect contracts and matrices without executing commands"),
        ("draft", "propose a scenario contract from a matrix without running it"),
        ("plan", "preview selected commands, inputs and assumptions"),
        ("doctor", "check declared tool versions"),
        ("check", "run a trusted scenario matrix"),
        ("prove", "run the declared proof engines only"),
        ("verify", "run scenarios and all engines for the selected contracts"),
        ("mutate", "run verification and require declared mutation controls"),
        ("report", "validate local hashes and summarize saved evidence"),
    ]:
        cmd = actions.add_parser(name, help=text, description=text)
        if name not in ("affected", "init", "discover", "draft", "check"):
            cmd.add_argument("--contract", type=Path, help="contract file or discovery directory")
            cmd.add_argument("--rule", help="contract ID or unique rule name")
        if name in ("init", "discover", "prove"):
            cmd.add_argument("directory", nargs="?", type=Path, default=Path("."))
        if name in ("verify", "report", "prove", "mutate", "affected"):
            cmd.add_argument("--require-detail", action="append", default=[], metavar="EXPR",
                             help="add ENGINE:/key==JSON or ENGINE:/key>=INT (repeatable, affected needs --verify)")
            cmd.add_argument("--strict-details", action="store_true",
                             help="require declared detail_checks on every selected engine (affected needs --verify)")
        if name == "affected":
            cmd.add_argument("--base", required=True, help="Git ref to compare at the merge base")
            cmd.add_argument("--exclude", action="append", default=[], help="glob for unmapped paths only")
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument("--strict", action="store_true", help="fail on gaps without running commands")
            mode.add_argument("--verify", action="store_true", help="gate and verify the clean PR head")
        if name == "init":
            cmd.add_argument("--example", help="copy a named packaged example")
        if name == "draft":
            cmd.add_argument("--id", required=True)
            cmd.add_argument("--input", action="append", required=True)
            cmd.add_argument("--assume", action="append", required=True)
        if name in ("check", "draft"):
            cmd.add_argument("manifest", type=Path)
        if name == "verify":
            cmd.add_argument("--compare", type=Path)
            cmd.add_argument("--require-level", type=int, default=4)
        if name == "report":
            cmd.add_argument("evidence", type=Path)
            cmd.add_argument("--format", choices=["markdown", "json"], default="markdown")
    argv = sys.argv[1:] if argv is None else argv
    structured = "--json" in argv
    try:
        args = parser.parse_args([arg for arg in argv if arg != "--json"])
        structured |= getattr(args, "format", None) == "json"
        result = execute(args)
        if args.action == "report" and not structured:
            print("# Verification report")
            for row in result["contracts"]:
                print(f"\n## {row['id']} ({row['action']})\n\nRecorded {row['cases']} cases.")
                for engine, checks in row["checks"].items():
                    print(f"- {engine} — {', '.join(checks)}")
                for engine, checks in row.get("detail_checks", {}).items():
                    print(f"- {engine} detail checks — {', '.join(checks)}")
                for key in ("requirements", "requested_requirements"):
                    if key in row:
                        print(f"- {key} — {json.dumps(row[key], sort_keys=True)}")
                for assumption in row["assumptions"]:
                    print(f"- Assumes {assumption}")
            print("\n" + result["scope"])
        else:
            print(json.dumps(result, indent=2, sort_keys=True))
        if args.action == "affected" and (args.strict or args.verify) and result["blocked"]:
            return 1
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
