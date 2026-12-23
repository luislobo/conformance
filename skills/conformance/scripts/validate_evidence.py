"""Inspect saved verify or affected --verify JSON without running the verification commands."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from _cli import cli, decode, main, require
from assess_pr import options, preview, status


def report(path, *selection):
    data = cli("report", str(path.absolute()), *selection)
    require(data["contracts"] and all(row["action"] == "verify" for row in data["contracts"]),
            "expected full verify evidence")
    return data


def detail_flags(args):
    flags = ["--strict-details"] if args.strict_details else []
    return flags + ["--require-detail=" + expr for expr in args.require_detail]


def validate_pr(args, saved):
    plan = preview(args)
    require(status(plan) == "needs_evidence", f"cannot validate PR: {status(plan)}")
    results = saved.pop("results", None)
    require(json.dumps(saved, sort_keys=True) == json.dumps(plan, sort_keys=True),
            "stale or different PR scope, base or head")
    ids = [row["id"] for row in plan["affected"]]
    require(isinstance(results, list) and [row["id"] for row in results] == ids,
            "missing, extra or out-of-order contract results")
    require(all(row.get("requirements") == results[0].get("requirements") for row in results),
            "inconsistent detail requirements across PR results")
    paths = {row["id"]: row["path"] for row in cli("plan")["contracts"]}
    rows = []
    # The CLI report command reads v1 evidence. Select exact paths to avoid rule aliases.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "result.json"
        for result in results:
            path.write_text(json.dumps({"version": 1, "results": [result]}), encoding="utf-8")
            rows.extend(report(path, "--contract=" + paths[result["id"]], *detail_flags(args))["contracts"])
    require(preview(args) == plan, "checkout changed during validation")
    return {"head": plan["head"], "base": plan["base"], "contracts": rows,
            "cases": sum(row["cases"] for row in rows),
            "scope": "Unsigned results match the local PR selection and inputs. No checks rerun. "
                     "Engine details outside contract and CLI checks are opaque."}


def validate(parser):
    """Match saved evidence to local inputs. Use --base for affected --verify evidence."""
    parser.add_argument("evidence", type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--rule")
    selection.add_argument("--contract")
    parser.add_argument("--require-detail", action="append", default=[], help="extra CLI detail check (repeatable)")
    parser.add_argument("--strict-details", action="store_true", help="require declared engine detail checks")
    options(parser, required=False)
    args = parser.parse_args()
    if args.base is not None:
        require(args.rule is None and args.contract is None, "PR scope comes from --base")
        return validate_pr(args, decode(args.evidence.read_text(encoding="utf-8")))
    require(args.head is None and not args.exclude, "--head and --exclude require --base")
    flags = []
    if args.rule is not None:
        require(args.rule.strip(), "empty rule")
        flags = ["--rule", args.rule]
    if args.contract is not None:
        require(args.contract.strip(), "empty contract")
        flags = ["--contract", args.contract]
    return dict(report(args.evidence, *flags, *detail_flags(args)), head=None)


if __name__ == "__main__":
    main(validate)
