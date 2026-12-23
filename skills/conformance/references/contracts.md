# Author a contract

Choose a small rule with an independent oracle. Look for stable identifiers, exact units,
transition ordering, exceptions, replay semantics and trusted external facts. Inspect
the implementation to map inputs, not to derive the expected answers from its output.

For a starting layout, copy the [contract](../assets/contract-template.json),
[matrix](../assets/matrix-template.json) and [cases](../assets/cases-template.csv)
into a new directory as `contract.json`, `matrix.json` and `cases.csv`. These are
placeholders. Replace the ID, assumptions, references, inputs and expected values.
Supply the two adapters or change their command arrays and declared filenames to
the actual language and paths. Never claim coverage from the example values.

1. Use `conformance init` only if the project needs an empty `.conformance/` directory.
   Keep a matrix, CSV, adapters and contract together. A contract next to production
   sources can also refer to descendants. Avoid copying a function to a synthetic folder
   and transferring the resulting claims to its original callers.
2. Build a matrix with at least two independent commands. Pin the required sequence and
   list each rule's reference per adapter. Use `"cwd":"matrix"` for portable commands.
3. Generate a proposal with an explicit stable ID, all input files and justified assumptions.

```sh
conformance draft path/to/matrix.json --id checkout.balance \
  --input policy.py --input adapter.py --input model.py \
  --assume "Callers convert amounts to integer cents" --json
```

Review the output before writing `contract.json` next to the matrix. A v1 proposal has
`version`, `id`, `matrix`, `rules`, `adapters`, `inputs` and `assumptions`. Inputs resolve
from the contract directory. Include helper modules and proof dependencies. The CSV,
matrix and contract are already included in the evidence. Inventory upstream callers
that provide trusted facts. Keep proprietary artifacts in their owning repository.

4. If applicable, add named `engines`. Each entry has `command` (argument list),
   `checks` (independently reviewed ordered names), and `scope`. A proof engine must check
   its actual theorem and axioms. A mutation engine must require the intended failure,
   with the original rule passing first. Keep temporary faults isolated.
5. Engine stdin is one JSON object with `run`, `contract`, `engine` and `inputs`.
   Return exactly `run` (echo the token), `status` ("pass"), `checks` (observed names)
   and `details` (deterministic object) on stdout. Fail with nonzero exit and stderr
   when evidence is unavailable. Never echo expected checks as a substitute for checking.
6. Inspect `plan --rule ID`, run the positive case and demonstrate an independently
   chosen negative control. If a rule cannot use existing engines, add a project-owned
   command and document its assumptions before proposing any generic API change.

## Inputs and prerequisites

Trace each real caller through inherited configuration, parent build descriptors,
shared sources, registrations, generated inputs, lockfiles and checker scripts.
Include all behavior-affecting repository files. Place the contract at a common
ancestor when necessary. Pin external tools and artifacts and verify their digests
inside the engine. Record external dependencies the CLI cannot hash. Declare the
actual tool versions in `tools` where supported. Confirm the compiler, runtime,
checker JAR, plugins, service prerequisites and environment used. A passing
`doctor` checks only declared executable version hints.

## Check details that affect acceptance

In a supported CLI, each engine can declare a nonempty `detail_checks` map.

```json
{
  "command": ["python3", "check.py"],
  "scope": "A fault removes one required path while its neighbor remains reachable.",
  "checks": ["path_control"],
  "detail_checks": {
    "explored": {"path": ["counts", "graph.safe"], "minimum": 1},
    "lost": {"path": ["fault", "witnesses"], "equals": 0},
    "neighbor": {"path": ["fault", "alternative"], "equals": true}
  }
}
```

Paths traverse object keys relative to `details`. Dots are literal. Use `equals`
for a string, Boolean or integer and `minimum` for an inclusive integer bound.
Missing paths, wrong types and mismatches fail fresh runs and saved reports.
Details outside contract and CLI checks remain opaque. A marker such as `lost` supplements the actual
counterexample. Require the engine to derive it from the observed trace.
Older CLIs reject the new field. Upgrade the runner before opting in, review
the plan and regenerate receipts. An unmodified contract needs no migration.

## Add CLI checks

For a one-off investigation, use the engine name and the actual observed keys.
For the mutation engine above, run the following with the reviewed contract ID.

```sh
conformance verify --rule "$ID" --strict-details \
  --require-detail 'mutation:/counts/graph.safe>=1' \
  --require-detail 'mutation:/fault/witnesses==0' \
  --require-detail 'mutation:/fault/alternative==true'
```

Use `==` with JSON booleans, integers or quoted strings such as `'mutation:/case=="flip"'`.
Use `>=` with integers. Paths contain nonblank object keys. Escape slash with `~1`
and tilde with `~0`. Dots are literal. Use a contract for keys containing comparison
operators. Conditions accumulate, even on the same path.

Use these options on `verify`, `mutate`, `prove` (proof only), `affected --verify`
or `report`. Every selected contract must include the requested engine.
`--strict-details` rejects scenario-only selections and any selected engine
without declared checks. Review the meaning of those checks independently.
Keep lasting rules in the contract alongside the implementation.
