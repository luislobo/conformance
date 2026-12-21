"""Compatibility entry point for contract proof checks."""
import sys

if __name__ == "__main__":
    from cli import main
    sys.exit(main(["prove", *sys.argv[1:], "--json"]))
