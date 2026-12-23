"""Read-only PR coverage inspection."""
from _cli import cli, main, require


def classify(blocked, dirty, selected):
    if blocked:
        return "blocked"
    if dirty:
        return "dirty"
    return "needs_evidence" if selected else "no_selection"


def options(parser, required=True):
    parser.add_argument("--base", required=required, help="PR base SHA or local ref")
    parser.add_argument("--head", help="expected full PR head SHA")
    parser.add_argument("--exclude", action="append", default=[], help="reviewed non-rule glob")


def preview(args):
    exclusions = [f"--exclude={pattern}" for pattern in args.exclude]
    plan = cli("affected", f"--base={args.base}", *exclusions)
    require(isinstance(plan["affected"], list) and type(plan["blocked"]) is bool
            and type(plan["dirty"]) is bool and plan["base"] and plan["head"],
            "incompatible affected report")
    if args.head is not None:
        require(plan["head"] == args.head, "checkout differs from expected head")
    return plan


def status(plan):
    return classify(plan["blocked"], plan["dirty"], bool(plan["affected"]))


def assess(parser):
    """Inspect local Git coverage. This never runs adapters or certifies a PR."""
    options(parser)
    plan = preview(parser.parse_args())
    return dict(plan, status=status(plan))


if __name__ == "__main__":
    main(assess)
