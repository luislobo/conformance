"""Read contracts without importing or executing any project code."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re

if __package__:
    from . import conformance as runner
else:
    import conformance as runner

require = runner.require
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
REQUIRED = {"version", "id", "matrix", "rules", "adapters", "inputs", "assumptions"}


def read(path):
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=runner.unique)
    require(isinstance(value, dict), f"{path}: expected JSON object")
    return value


def identifier(name):
    require(isinstance(name, str) and ID.fullmatch(name), f"invalid identifier {name!r}")


def names(values, label):
    require(runner.strings(values) and len(values) == len(set(values)), f"invalid {label}")


def local(root, name):
    require(isinstance(name, str) and name.strip() and "\\" not in name and
            not Path(name).is_absolute() and ".." not in Path(name).parts,
            f"expected a relative file inside {root}: {name!r}")
    path = root / name
    require(path.resolve().is_relative_to(root.resolve()) and path.is_file(),
            f"missing or external input {path}")
    return path


@dataclass(frozen=True)
class Contract:
    path: Path
    data: dict
    matrix: Path
    files: tuple
    count: int

    @property
    def root(self):
        return self.path.parent

    @property
    def id(self):
        return self.data["id"]

    @property
    def engines(self):
        return self.data.get("engines", {})


def draft(matrix, contract_id, inputs, assumptions):
    identifier(contract_id)
    names(inputs, "inputs")
    names(assumptions, "assumptions")
    for name in inputs:
        local(matrix.parent, name)
    local(matrix.parent, read(matrix)["cases"])
    commands, cases, _ = runner.load(matrix)
    return {"version": 1, "id": contract_id, "matrix": matrix.name,
            "rules": sorted({c["rule"] for c in cases}), "adapters": sorted(commands),
            "inputs": inputs, "assumptions": assumptions}


def validate_detail_checks(engine, checks):
    require(isinstance(checks, dict) and checks, f"{engine}: expected nonempty detail_checks")
    for name, rule in checks.items():
        identifier(name)
        require(isinstance(rule, dict) and runner.strings(rule.get("path")) and (
            (set(rule) == {"path", "equals"} and type(rule["equals"]) in (bool, int, str)) or
            (set(rule) == {"path", "minimum"} and type(rule["minimum"]) is int)
        ), f"{engine}/{name}: invalid detail check")


def load(path):
    data = read(path)
    require(REQUIRED <= data.keys() <= REQUIRED | {"engines", "tools"},
            f"{path}: missing or unknown fields {sorted(REQUIRED - data.keys())} "
            f"{sorted(data.keys() - REQUIRED - {'engines', 'tools'})}")
    require(type(data["version"]) is int and data["version"] == 1, "unsupported contract version")
    identifier(data["id"])
    for key in ("rules", "adapters", "inputs", "assumptions"):
        names(data[key], key)
    engines = data.get("engines", {})
    require(isinstance(engines, dict), "invalid engines")
    for name, spec in engines.items():
        identifier(name)
        required = {"command", "checks", "scope"}
        require(isinstance(spec, dict) and required <= spec.keys() <= required | {"detail_checks"}
                and runner.strings(spec["command"]) and runner.strings([spec["scope"]]),
                f"invalid engine {name}")
        names(spec["checks"], "checks")
        if "detail_checks" in spec:
            validate_detail_checks(name, spec["detail_checks"])
    tools = data.get("tools", {})
    require(isinstance(tools, dict), "invalid tools")
    for name, version in tools.items():
        identifier(name)
        require(isinstance(version, str) and re.fullmatch(r"(>=|==)\d+(\.\d+)*", version),
                f"invalid tool version {version}")
    matrix = local(path.parent, data["matrix"])
    cases = local(matrix.parent, read(matrix)["cases"])
    commands, inputs, _ = runner.load(matrix)
    require(set(commands) == set(data["adapters"]), "matrix adapter set differs from contract")
    require({c["rule"] for c in inputs} == set(data["rules"]), "matrix rules differ from contract")
    files = (path, matrix, cases, *(local(path.parent, name) for name in data["inputs"]))
    return Contract(path, data, matrix, files, len(inputs))


def included(name):
    return (not name.startswith(".") or name == ".conformance") and name not in {
        "build", "dist", "node_modules", "__pycache__", "venv"}


def contract_path(path):
    return (path.name == "contract.json" or path.name.endswith(".contract.json")) and all(
        included(d) for d in path.parent.parts)


def inventory(directory):
    require(directory.is_dir(), f"missing directory {directory}")
    for root, dirs, files in os.walk(directory):
        dirs[:] = sorted(d for d in dirs if included(d))
        for file in sorted(files):
            if file in ("contract.json", "matrix.json") or file.endswith(".contract.json"):
                yield Path(root) / file


def discover(directory):
    items = [load(p) for p in inventory(directory) if p.name != "matrix.json"]
    require(len({c.id for c in items}) == len(items), "duplicate contract id")
    return sorted(items, key=lambda c: c.id)


def select(root, rule=None):
    items = [load(root)] if root.is_file() else discover(root)
    if rule:
        items = [c for c in items if c.id == rule or rule in c.data["rules"]]
        require(len(items) <= 1, f"ambiguous rule {rule}, provide --contract")
    require(items, f"no matching contracts in {root}")
    return items


def plan(c):
    return {"id": c.id, "path": str(c.path), "cases": c.count,
            "rules": c.data["rules"], "assumptions": c.data["assumptions"],
            "adapters": read(c.matrix)["adapters"], "engines": c.engines,
            "tools": c.data.get("tools", {}), "inputs": [str(p) for p in c.files]}
