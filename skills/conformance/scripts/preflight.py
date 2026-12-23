"""Check the CLI interface and list prerequisites without running project commands."""
from _cli import cli, executable, main, require, run


def preflight(parser):
    """Inspect capabilities and declared requirements. Only --doctor runs tool probes."""
    parser.add_argument("--doctor", metavar="ID", help="probe tools for one reviewed contract")
    args = parser.parse_args()
    for command, options in {"affected": ["--base", "--exclude", "--strict", "--verify"],
                             "report": ["--rule", "--contract"], "doctor": ["--contract"],
                             "plan": ["--rule"], "verify": ["--rule"]}.items():
        probe = run(command, "--help")
        require(probe.returncode == 0 and all(opt in probe.stdout for opt in options),
                f"incompatible conformance CLI: update for {command} support")
    plans = cli("discover")["contracts"]
    result = {"cli": executable(), "contracts": [
        {"id": plan["id"], "path": plan["path"], "tools": plan["tools"]} for plan in plans
    ], "doctor": None}
    if args.doctor is not None:
        paths = {plan["id"]: plan["path"] for plan in plans}
        require(args.doctor in paths, "expected a discovered contract ID")
        result["doctor"] = cli("doctor", "--contract=" + paths[args.doctor])
    return result


if __name__ == "__main__":
    main(preflight)
