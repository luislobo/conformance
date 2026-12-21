#!/usr/bin/env bash
# From a clean checkout with the installed wheel and pinned Lean on PATH.
set -euo pipefail
out="$PWD/build/evidence"
mkdir -p "$out"
git rev-parse HEAD > "$out/revision.txt"
conformance doctor --json | tee "$out/tools.json"
python3 -m unittest discover -v
python3 gate.py > "$out/payment.json"
conformance verify --compare "$out/payment.json" --json > "$out/recheck.json"
cmp "$out/payment.json" "$out/recheck.json"
conformance report "$out/payment.json" > "$out/summary.md"
conformance mutate --json | tee "$out/mutations.json"
test -f .agents/skills/conformance/SKILL.md
work=$(mktemp -d)
cd "$work"
conformance init
conformance discover --json
conformance verify --compare "$out/payment.json" --json > "$out/installed.json"
