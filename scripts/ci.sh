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
TLA2TOOLS_JAR="$(realpath "$TLA2TOOLS_JAR")"
export TLA2TOOLS_JAR
echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  $TLA2TOOLS_JAR" | sha256sum --check
helpers="$PWD/skills/conformance/scripts"
python3 -B "$helpers/preflight.py" > "$out/preflight.json"
conformance doctor --json | tee "$out/tools.json"
python3 -m unittest discover -v
if [[ -n "${PR_BASE:-}" ]]; then
  test "$(git rev-parse HEAD)" = "$PR_HEAD"
  scope=(--base "$PR_BASE" --exclude 'docs/*' --exclude 'skills/*' --exclude 'tests/*'
         --exclude README.md --exclude LICENSE --exclude .gitignore
         --exclude .github/workflows/verify.yml --exclude scripts/ci.sh --exclude pyproject.toml)
  python3 -B "$helpers/assess_pr.py" "${scope[@]}" --head "$PR_HEAD" > "$out/assessment.json"
  # A documentation-only change may select no contracts. Keep its assessment only.
  selection=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])' < "$out/assessment.json")
  if [[ "$selection" == no_selection ]]; then
    conformance affected "${scope[@]}" --verify --json > "$out/affected.json"
  else
    conformance affected "${scope[@]}" --verify --strict-details --json | tee "$out/affected.json"
    python3 -B "$helpers/validate_evidence.py" "$out/affected.json" --strict-details "${scope[@]}" --head "$PR_HEAD" > "$out/validated.json"
  fi
fi
# The repository's own rules are checked from source. Only the examples ship as data.
python3 cli.py verify --strict-details --rule conformance.impact --json > "$out/impact.json"
python3 cli.py verify --strict-details --rule conformance.compatibility --json > "$out/compatibility.json"
python3 -B "$helpers/validate_evidence.py" "$out/compatibility.json" --strict-details --rule conformance.compatibility > "$out/compatibility-report.json"
python3 cli.py verify --strict-details --rule conformance.skill --json > "$out/skill.json"
python3 -B "$helpers/validate_evidence.py" "$out/skill.json" --rule conformance.skill --strict-details \
  --require-detail 'proof:/distinct/Policy==64' --require-detail 'mutation:/completed>=1' > "$out/skill-report.json"
python3 cli.py verify --strict-details --contract examples --json > "$out/contracts.json"
conformance report --strict-details --contract examples "$out/contracts.json" > "$out/summary.md"
test -f .agents/skills/conformance/SKILL.md
cd "$work"
conformance init --example payment
conformance init --example intersection
conformance discover --json > "$out/discovered.json"
conformance verify --strict-details --compare "$out/contracts.json" --json > "$out/installed.json"
python3 -B "$helpers/validate_evidence.py" "$out/installed.json" --strict-details > "$out/example-report.json"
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
