# Run the helpers

Set `SKILL` to the trusted installation directory. Keep the customer repository
as your working directory. The helpers use Python 3.10+ and the first
`conformance` on PATH. A virtual environment's CLI can run under a different
interpreter. No helper installs packages or modifies tracked files.

## Inspect without executing project commands

```sh
python3 -B "$SKILL/scripts/preflight.py"
python3 -B "$SKILL/scripts/assess_pr.py" --base "$BASE" --head "$HEAD_SHA"
```

Use a locally available target commit and the full expected PR head SHA.
The helpers use Git's merge base. Add `--exclude 'docs/*'` only for reviewed
non-rule paths. Repeat each exclusion consistently through verification.
Preflight lists contract IDs, paths and declared tool requirements. An empty
list means no contracts were discovered. Inspect `conformance plan --rule ID`
before executing any commands. With explicit authorization,
`python3 -B "$SKILL/scripts/preflight.py" --doctor ID` probes the declared
executables for that contract. Engine-specific inputs such as TLA2TOOLS_JAR
can still be missing.

| Assessment | Meaning |
| --- | --- |
| `blocked` | Address unmapped changes, removed coverage or missing reuse reasons. |
| `dirty` | The preview includes local changes. Validate on the committed revision. |
| `no_selection` | No declared contract was selected. Check the mapping and exclusions. |
| `needs_evidence` | A clean, nonempty selection still needs verification evidence. |

Blocked assessments and errors exit nonzero. A successful preview only reports
the selection. In read-only review, inspect existing artifacts and identify gaps
without launching verification or doctor.

## Check existing evidence

```sh
python3 -B "$SKILL/scripts/validate_evidence.py" "$ARTIFACTS/affected.json" --base "$BASE" --head "$HEAD_SHA"
python3 -B "$SKILL/scripts/validate_evidence.py" "$ARTIFACTS/verify.json" --rule "$ID"
```

The first command expects the JSON from `conformance affected --base BASE --verify --json`.
It rechecks the complete plan and the exact ordered set of results, then uses
`conformance report` on each contract. Missing results, stale hashes, a dirty
checkout or a different head fail validation. Keep artifacts outside the project
or under an ignored directory. If the expected SHA is omitted, the comparison
uses local HEAD. Confirm that this is the PR revision.

The second expects `conformance verify --rule ID --json`. Match the original
scope with `--rule`, `--contract`, or neither for all contracts. This format
contains input hashes but no Git revision, so the helper returns `head: null`.
Proof-only results are insufficient. A valid unsigned report cannot establish
who produced it, that execution took place, or that all dependencies were declared.
Review trusted CI provenance separately. If execution is authorized, rerun the
appropriate verification after correcting the cause of any mismatch.

## Interpreting a successful report

A matching digest covers only the bytes selected for hashing. Check inherited
build inputs and external tool versions separately. An empty doctor inventory
means no tool versions were checked. Run the actual prerequisites before relying
on the result.

Inspect each engine's `detail_checks` in the plan. For an opted-in engine the
report lists the names checked. Also inspect `requirements` from the receipt
and `requested_requirements` from the review. Other details are opaque. With older tools
that omit the list, verify support and check the raw outputs independently.
Reject an impossible value even if the receipt passes. Compare the signed or
trusted job provenance, raw proof logs and observed control effects. A valid
unsigned report cannot authenticate them.

## Enforce independent review requirements

Check `detail_options` in preflight or inspect command help before relying on
these flags. For either saved format the helper accepts `--strict-details` and
repeatable `--require-detail`. For example, if the proof reports a state count,
use its actual path and a reviewed minimum.

```sh
python3 -B "$SKILL/scripts/validate_evidence.py" "$ARTIFACTS/verify.json" \
  --rule "$ID" --strict-details --require-detail 'proof:/distinct/graph.safe>=1'
```

Report checks recorded requirements automatically. A producer could strip them
from unsigned evidence, so provide required conditions again from a trusted source.
For `verify --compare`, repeat the original expressions in the same order and
include strict mode if used. Older CLIs need an upgrade to support these checks.
