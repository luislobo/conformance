"""Compare trusted local adapters against an independent ordered scenario table."""
import argparse
import csv
import json
from pathlib import Path
import secrets
import subprocess


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(entries):
    result = {}
    for name, value in entries:
        require(name not in result, f"duplicate key {name}")
        result[name] = value
    return result


def strings(values):
    return isinstance(values, list) and values and all(
        isinstance(v, str) and v.strip() for v in values)


def _matrix(path):
    manifest = json.loads(path.read_text(), object_pairs_hook=unique)
    require(isinstance(manifest, dict), "expected manifest object")
    require(manifest.get("cwd", "caller") in ("caller", "matrix"), "invalid matrix cwd")
    commands = manifest.get("adapters")
    require(isinstance(commands, dict) and len(commands) >= 2 and
            all(strings(argv) for argv in commands.values()), "need two or more adapter commands")
    columns = manifest.get("outputs")
    require(strings(columns) and len(columns) == len(set(columns)) and
            not {"id", "rule"}.intersection(columns), "invalid outputs")
    with (path.parent / manifest["cases"]).open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames
        require(strings(header) and len(header) == len(set(header)) and
                {"id", "rule", *columns}.issubset(header), "invalid header")
        rows = list(reader)
    require(rows and all(None not in row and all(v and v.strip() for v in row.values())
                         for row in rows), "empty or malformed rows")
    ids = [row["id"] for row in rows]
    require(len(set(ids)) == len(ids) and ids == manifest["sequence"], "case sequence mismatch")
    rules = manifest["rules"]
    require(isinstance(rules, dict) and set(rules) == {r["rule"] for r in rows},
            "missing or unused rule")
    for name, refs in rules.items():
        require(isinstance(refs, dict) and refs.keys() == commands.keys() and
                strings(list(refs.values())), f"{name}: missing adapter reference")
    inputs = [{k: v for k, v in r.items() if k not in columns} for r in rows]
    answers = [{"id": r["id"], "actual": [r[c] for c in columns]} for r in rows]
    return commands, inputs, answers, manifest.get("cwd", "caller")


def load(path):
    return _matrix(path)[:3]


def check(path, *, cwd=None):
    commands, inputs, answers, base = _matrix(path)
    if base == "matrix":
        cwd = path.parent
    for name, argv in commands.items():
        token = secrets.token_hex(24)
        try:
            response = subprocess.run(argv, cwd=cwd, input=json.dumps(dict(run=token, cases=inputs)),
                                      text=True, stdout=subprocess.PIPE, timeout=240, check=True)
            data = json.loads(response.stdout, object_pairs_hook=unique)
            require(isinstance(data, dict) and data.get("run") == token, "stale or absent run")
            rows = data.get("rows")
            require(isinstance(rows, list) and len(rows) == len(answers), "wrong observation count")
            for expected, got in zip(answers, rows):
                require(got == expected, f"mismatch at {expected['id']}: {got!r} vs {expected!r}")
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
    return len(inputs), len(commands)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    args = cli.parse_args()
    try:
        count, adapters = check(args.manifest)
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as exc:
        cli.error(str(exc))
    print(f"PASS scenarios: {count} cases across {adapters} adapters")


if __name__ == "__main__":
    main()
