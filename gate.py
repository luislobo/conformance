"""Compatibility entry point for the combined verification gate."""
import sys

if __package__:
    from . import contracts, engines
else:
    import contracts
    import engines


def contract_for(matrix):
    matches = [c for c in contracts.discover(matrix.parent) if c.matrix.resolve() == matrix.resolve()]
    contracts.require(len(matches) == 1, f"expected one contract for {matrix}")
    return matches[0]


def run(matrix):
    return engines.execute(contract_for(matrix))


def validate_snapshot(matrix, evidence):
    engines.validate(contract_for(matrix), evidence)


if __name__ == "__main__":
    from cli import main
    sys.exit(main(["verify", *sys.argv[1:], "--json"]))
