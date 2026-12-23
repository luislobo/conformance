"""Domain-independent execution and reproducible evidence."""
import hashlib
from itertools import chain
import json
from pathlib import Path
import re
import secrets
import subprocess

if __package__:
    from . import conformance as runner, contracts
else:
    import conformance as runner
    import contracts

require = runner.require


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(c):
    files = {str(p.relative_to(c.root)): hash_file(p) for p in c.files}
    core = {name: hash_file(Path(__file__).with_name(name)) for name in
            ("contracts.py", "engines.py", "conformance.py", "cli.py", "affected.py")}
    return {"files": files, "core": core}


def selected(c, action):
    if action == "prove":
        require("proof" in c.engines, f"{c.id}: no proof engine")
        return ["proof"]
    require(action in ("verify", "mutate"), "unsupported verification action")
    if action == "mutate":
        require("mutation" in c.engines, f"{c.id}: no mutation engine")
    return sorted(c.engines, key=lambda name: (name == "mutation", name))


def parse_requirement(expression, label):
    require(isinstance(expression, str), f"{label}: expected a --require-detail string")
    engine, _, tail = expression.partition(":")
    contracts.identifier(engine)
    parts = re.split(r"(==|>=)", tail, maxsplit=1)
    require(len(parts) == 3 and parts[0].startswith("/") and not re.search(r"~(?![01])", parts[0]),
            f"{label}: expected ENGINE:/key==JSON or ENGINE:/key>=INT")
    pointer, operator, literal = parts
    path = [key.replace("~1", "/").replace("~0", "~") for key in pointer[1:].split("/")]
    try:
        value = json.loads(literal)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{label}: expected a JSON scalar") from exc
    rule = {"path": path, "equals" if operator == "==" else "minimum": value}
    contracts.validate_detail_checks(engine, {label: rule})
    return engine, rule


def policy_checks(c, names, options):
    """Validate untrusted saved options exactly like fresh CLI options."""
    require(isinstance(options, dict) and set(options) == {"strict_details", "require_detail"}
            and type(options["strict_details"]) is bool and isinstance(options["require_detail"], list)
            and (options["strict_details"] or options["require_detail"]), "invalid detail requirements")
    if options["strict_details"]:
        require(names, f"{c.id}: --strict-details requires at least one engine")
        for name in names:
            require(c.engines[name].get("detail_checks"),
                    f"{c.id}/{name}: --strict-details requires declared detail_checks")
    extra = {}
    for index, expression in enumerate(options["require_detail"], 1):
        label = f"cli-{index}"
        engine, rule = parse_requirement(expression, label)
        require(engine in names, f"{c.id}: {engine} is not selected for {label}")
        extra.setdefault(engine, {})[label] = rule
    return extra


def validate_details(engine, spec, details, *additional):
    require(isinstance(details, dict), f"{engine}: invalid details")
    # A name collision must never replace an existing check.
    groups = (spec.get("detail_checks", {}), *additional)
    for name, rule in chain.from_iterable(group.items() for group in groups):
        value = details
        for key in rule["path"]:
            require(isinstance(value, dict) and key in value, f"{engine}/{name}: missing detail")
            value = value[key]
        if "minimum" in rule:
            passed = type(value) is int and value >= rule["minimum"]
        else:
            target = rule["equals"]
            passed = type(value) is type(target) and value == target
        require(passed, f"{engine}/{name}: detail check failed")


def run_engine(c, name, inputs, extra):
    spec = c.engines[name]
    token = secrets.token_hex(24)
    request = {"run": token, "contract": c.id, "engine": name, "inputs": inputs}
    proc = subprocess.run(spec["command"], cwd=c.root, input=json.dumps(request),
                          text=True, capture_output=True, timeout=240)
    require(proc.returncode == 0, f"{c.id}/{name} failed: {proc.stderr[-3000:]}")
    reply = json.loads(proc.stdout, object_pairs_hook=runner.unique)
    require(isinstance(reply, dict) and reply.get("run") == token, f"{name}: stale receipt")
    require(set(reply) == {"run", "status", "checks", "details"} and
            reply["status"] == "pass" and reply["checks"] == spec["checks"],
            f"{name}: failed or incomplete checks")
    validate_details(name, spec, reply["details"], extra)
    return {"scope": spec["scope"], "checks": reply["checks"], "details": reply["details"]}


def header(c, action):
    return {"version": 1, "id": c.id, "action": action, "rules": c.data["rules"],
            "assumptions": c.data["assumptions"], "inputs": snapshot(c)}


def execute_many(items, action, options):
    # Check scope across the whole selection before starting the first adapter.
    require(items or options is None, "detail requirements need a selected contract")
    plans = []
    for c in items:
        names = selected(c, action)
        extra = policy_checks(c, names, options) if options is not None else {}
        plans.append((c, names, extra))
    return [execute_plan(c, action, names, extra, options) for c, names, extra in plans]


def execute(c, action="verify"):
    return execute_many([c], action, None)[0]


def execute_plan(c, action, names, extra, options):
    data = header(c, action)
    require(contracts.load(c.path) == c, "contract changed since discovery")
    if action != "prove":
        count, total = runner.check(c.matrix, cwd=c.root)
        data["scenarios"] = {"cases": count, "adapters": total}
    if options is not None:
        data["requirements"] = options
    data["engines"] = {name: run_engine(c, name, data["inputs"], extra.get(name, {})) for name in names}
    validate(c, data)
    return data


def same_json(left, right):
    # Python equality conflates booleans, integers and floats.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def validate(c, data, requested=None):
    action = data["action"]
    names = selected(c, action)
    expected = header(c, action)
    for group, files in expected["inputs"].items():
        for name, digest in files.items():
            require(data["inputs"][group].get(name) == digest, f"stale evidence for {name}")
    if action != "prove":
        expected["scenarios"] = {"cases": c.count, "adapters": len(c.data["adapters"])}
    saved_checks = {}
    if "requirements" in data:
        saved_checks = policy_checks(c, names, data["requirements"])
        expected["requirements"] = data["requirements"]
    requested_checks = policy_checks(c, names, requested) if requested is not None else {}
    expected["engines"] = {}
    for name in names:
        spec = c.engines[name]
        details = data["engines"][name]["details"]
        validate_details(name, spec, details, saved_checks.get(name, {}), requested_checks.get(name, {}))
        expected["engines"][name] = {"scope": spec["scope"], "checks": spec["checks"],
                                      "details": details}
    require(same_json(expected, data), f"{c.id}: invalid or stale report")
