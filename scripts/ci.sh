#!/usr/bin/env bash
# Run with the installed package, Java, Node and Lean on PATH.
set -euo pipefail
out="$PWD/build/evidence"
work=$(mktemp -d)
mkdir -p "$out"
git rev-parse HEAD > "$out/revision.txt"
if [[ -z "${TLA2TOOLS_JAR:-}" ]]; then
  export TLA2TOOLS_JAR="$work/tla2tools.jar"
  curl --fail --silent --show-error --location --retry 3 \
    https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar \
    --output "$TLA2TOOLS_JAR"
fi
export TLA2TOOLS_JAR="$(realpath "$TLA2TOOLS_JAR")"
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  $TLA2TOOLS_JAR" | sha256sum --check
conformance doctor --json | tee "$out/tools.json"
python3 -m unittest discover -v
if [[ -n "${PR_BASE:-}" ]]; then
  test "$(git rev-parse HEAD)" = "$PR_HEAD"
  conformance affected --base "$PR_BASE" --verify --json \
    --exclude 'docs/*' --exclude 'skills/*' --exclude 'tests/*' \
    --exclude README.md --exclude LICENSE --exclude .gitignore \
    --exclude .github/workflows/verify.yml --exclude scripts/ci.sh \
    --exclude pyproject.toml | tee "$out/affected.json"
fi
# The repository's own rule is checked from source. Only the examples ship as data.
python3 cli.py verify --rule conformance.impact --json > "$out/impact.json"
python3 cli.py verify --contract examples --json > "$out/contracts.json"
conformance report --contract examples "$out/contracts.json" > "$out/summary.md"
test -f .agents/skills/conformance/SKILL.md
cd "$work"
conformance init --example payment
conformance init --example intersection
conformance discover --json > "$out/discovered.json"
conformance verify --compare "$out/contracts.json" --json > "$out/installed.json"
cmp "$out/contracts.json" "$out/installed.json"
python3 - "$out/installed.json" <<'PY'
import json
import sys
from pathlib import Path

results = json.loads(Path(sys.argv[1]).read_text())["results"]
expected = {"intersection.stale-departure": (11, 2, 2), "payment.authorization": (8, 3, 4)}
observed = {r["id"]: (r["scenarios"]["cases"], len(r["engines"]["proof"]["checks"]),
                      len(r["engines"]["mutation"]["checks"])) for r in results}
if observed != expected or any(r["scenarios"]["adapters"] != 3 for r in results):
    sys.exit(f"Unexpected contract coverage: {observed}")
print("Source and installed verification agree", observed)
PY
