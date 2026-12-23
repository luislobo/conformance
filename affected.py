"""Plan PR coverage from Git and contract declarations without running project commands."""
from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import re
import subprocess

if __package__:
    from . import contracts, engines
else:
    import contracts
    import engines

require = contracts.require


def disposition(touched, updated, reason):
    if not touched:
        return "unaffected"
    if updated:
        return "updated"
    return "reused" if reason else "needs_reuse"


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True)
    require(result.returncode == 0, result.stderr.decode(errors="replace").strip() or
            f"git {args[0]} failed (fetch the base and its history)")
    return result.stdout


def paths(*args):
    return {os.fsdecode(p) for p in git(*args).split(b"\0") if p}


def revision(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def previous(base):
    """Read old ownership even when a PR deletes the declaration or a dependency."""
    def read(path):
        return json.loads(git("cat-file", "blob", f"{base}:{path}"),
                          object_pairs_hook=contracts.runner.unique)

    result = {}
    for name in sorted(paths("ls-tree", "-rz", "--name-only", base)):
        path = Path(name)
        if not contracts.contract_path(path):
            continue
        data = read(path)
        key = data["id"]
        contracts.identifier(key)
        require(key not in result, f"duplicate base contract {key}")
        matrix = path.parent / data["matrix"]
        manifest = read(matrix)
        csv = matrix.parent / manifest["cases"]
        files = {name, str(matrix), str(csv), *(str(path.parent / p) for p in data["inputs"])}
        result[key] = (obligations(data, manifest), files)
    return result


def obligations(data, manifest):
    items = {f"{field}/{name}" for field in ("rules", "adapters") for name in data[field]}
    items.update(f"cases/{row}" for row in manifest["sequence"])
    for engine, spec in data.get("engines", {}).items():
        items.update(f"{engine}/{check}" for check in spec["checks"])
        items.update(f"{engine}/detail_checks/{key}" for key in spec.get("detail_checks", {}))
    return items


def reuse_notes(head):
    # Read data only. No shell expansion or Git trailer commands.
    body = git("show", "--no-notes", "-s", "--format=%B", head).decode(errors="replace")
    return dict(re.findall(r"(?m)^Conformance-Reuse:[ \t]+(\S+)[ \t]+(\S[^\n]*)$", body))


def diff_paths(base):
    # A working-tree edit can undo a staged change without removing it from the index.
    args = ("--no-ext-diff", "--no-textconv", "--no-renames", "--name-only", "-z", base, "--")
    return paths("diff", *args) | paths("diff", "--cached", *args)


def affected(ref, exclusions, verify, options=None):
    require(verify or options is None, "affected detail requirements need --verify")
    require(not git("rev-parse", "--show-prefix").strip(), "run affected at the Git root")
    head = revision("HEAD")
    base = git("merge-base", revision(ref), head).decode().strip()
    untracked = paths("ls-files", "--others", "--exclude-standard", "-z")
    dirty = bool(untracked or diff_paths(head))
    if verify:
        require(not dirty, "verification requires a clean checkout of the committed PR head")

    changed = diff_paths(base) | untracked
    tracked = paths("ls-files", "-z")
    old = previous(base)
    current = {c.id: c for c in contracts.discover(Path("."))}
    reasons = reuse_notes(head)
    rows, selected, dropped, missing = [], [], set(), []
    unmapped = changed.copy()
    for key, c in current.items():
        prior, before = old.get(key, (None, set()))
        files = {str(p) for p in c.files}
        for p in c.files:
            require(p.resolve() == p.absolute(), f"symlinked contract input: {p}")
        if verify:
            require(files <= tracked, f"{key}: untracked inputs {sorted(files - tracked)}")
        touched = (files | before) & changed
        unmapped -= touched
        if prior:
            dropped.update((before - files) & tracked)
            still_required = obligations(c.data, contracts.read(c.matrix))
            missing.extend(f"{key}/{item}" for item in sorted(prior - still_required))
        # The declaration, matrix and expected rows are the verification specification.
        updated = bool(touched.intersection(map(str, c.files[:3])))
        state = disposition(bool(touched), updated, bool(reasons.get(key)))
        if state != "unaffected":
            selected.append(c)
            rows.append(dict(id=key, files=sorted(touched), disposition=state,
                             reason=reasons.get(key) if state == "reused" else None))

    excluded = {name for name in unmapped if any(fnmatchcase(name, pat) for pat in exclusions)}
    report = dict(base=base, head=head, dirty=dirty, changed=sorted(changed), affected=rows,
                  removed=sorted(old.keys() - current.keys()), dropped=sorted(dropped),
                  missing_checks=missing, excluded=sorted(excluded), unmapped=sorted(unmapped - excluded),
                  needs_reuse=[r["id"] for r in rows if r["disposition"] == "needs_reuse"])
    report["blocked"] = any(report[k] for k in
                            ("removed", "dropped", "missing_checks", "unmapped", "needs_reuse"))
    if verify and not report["blocked"]:
        report["results"] = engines.execute_many(selected, "verify", options)
        require(revision("HEAD") == head and not diff_paths(head), "checkout changed during verification")
    return report
