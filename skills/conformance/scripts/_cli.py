"""Shared JSON interface to the installed Conformance CLI. Keep the caller's cwd."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, f"duplicate key {key}")
        data[key] = value
    return data


def decode(text):
    data = json.loads(text, object_pairs_hook=unique)
    require(isinstance(data, dict), "expected a JSON object")
    return data


def executable():
    path = shutil.which("conformance")
    require(path, "install the conformance CLI and add it to PATH")
    return str(Path(path).absolute())


def run(*args):
    return subprocess.run([executable(), *args], text=True, capture_output=True,
                          stdin=subprocess.DEVNULL, timeout=120)


def cli(*args):
    result = run(*args, "--json")
    require(result.stdout, result.stderr.strip() or "no CLI output")
    data = decode(result.stdout)
    require(result.returncode == 0, data.get("error") or data.get("missing_or_incompatible")
            or result.stderr.strip() or "CLI failed")
    require("error" not in data, data.get("error"))
    return data


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(action):
    try:
        data = action(Parser(description=action.__doc__, allow_abbrev=False))
        code = int(data.get("blocked", False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        data, code = {"error": str(exc)}, 1
    print(json.dumps(data, indent=2, sort_keys=True))
    sys.exit(code)
