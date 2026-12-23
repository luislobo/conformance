"""Domain-independent execution and reproducible evidence."""
import hashlib
import json
from pathlib import Path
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


def validate_details(engine, spec, details):
    require(isinstance(details, dict), f"{engine}: invalid details")
    for name, rule in spec.get("detail_checks", {}).items():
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


def run_engine(c, name, inputs):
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
    validate_details(name, spec, reply["details"])
    return {"scope": spec["scope"], "checks": reply["checks"], "details": reply["details"]}


def header(c, action):
    return {"version": 1, "id": c.id, "action": action, "rules": c.data["rules"],
            "assumptions": c.data["assumptions"], "inputs": snapshot(c)}


def execute(c, action="verify"):
    names = selected(c, action)
    data = header(c, action)
    require(contracts.load(c.path) == c, "contract changed since discovery")
    if action != "prove":
        count, total = runner.check(c.matrix, cwd=c.root)
        data["scenarios"] = {"cases": count, "adapters": total}
    data["engines"] = {name: run_engine(c, name, data["inputs"]) for name in names}
    validate(c, data)
    return data


def same_json(left, right):
    # Python equality conflates booleans, integers and floats.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def validate(c, data):
    action = data["action"]
    names = selected(c, action)
    expected = header(c, action)
    for group, files in expected["inputs"].items():
        for name, digest in files.items():
            require(data["inputs"][group].get(name) == digest, f"stale evidence for {name}")
    if action != "prove":
        expected["scenarios"] = {"cases": c.count, "adapters": len(c.data["adapters"])}
    expected["engines"] = {}
    for name in names:
        spec = c.engines[name]
        details = data["engines"][name]["details"]
        validate_details(name, spec, details)
        expected["engines"][name] = {"scope": spec["scope"], "checks": spec["checks"],
                                      "details": details}
    require(same_json(expected, data), f"{c.id}: invalid or stale report")
