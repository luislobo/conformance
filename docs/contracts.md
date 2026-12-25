# Verification contract v1

A project owns its expectations, adapters and proof claims. Put a `contract.json` or
`*.contract.json` beside its matrix, or under `.conformance/` with the other inputs.
The [JSON Schema](../schemas/contract-v1.json) describes the format. The runtime also checks
local files, duplicate keys, the CSV, references, and the declared adapter and rule sets.

```json
{
  "version": 1,
  "id": "logic.flip",
  "matrix": "matrix.json",
  "rules": ["invert"],
  "adapters": ["model", "implementation"],
  "inputs": ["model.py", "implementation.py"],
  "assumptions": ["Inputs are binary digits"]
}
```

Paths resolve from the contract directory. Keep files underneath it. The CSV path is
relative to the matrix. List every file affecting behavior in inputs, including source,
adapter code, proof files, dependencies and fixtures. The contract, matrix and CSV are
automatically hashed. Review the commands before execution. They inherit local permissions
and environment variables. Keep untrusted projects in isolated workspaces without secrets.
Discovery does not execute them.

An optional `tools` map declares version hints for doctor, for example
`{"python3":">=3.10","lean":"==4.19.0"}`. The engine owns any mandatory version or artifact checks.

## Before connecting an adapter

Use the [lifecycle](lifecycle.md) to choose independent expectations and a known
fault. Record the field that would reveal the fault and a nearby positive case.
Then map each observation to an adapter column or an engine detail. The runner
checks declared outcomes. It cannot decide whether the column represents the
owner's intended fact.

## Engine protocol

An optional `engines` map adds project commands. Each entry declares a unique name,
an argument array, the independent ordered list of required checks, and a human-readable
scope. For example, a proof engine could use this declaration.

```json
{"proof":{"command":["python3","audit.py"],"checks":["both_inputs"],"scope":"Two binary cases"}}
```

The runner invokes each command from the contract directory with one JSON request on
stdin. It includes a fresh `run` token, `contract` ID, `engine` name and `inputs` hashes.
The engine must actually run its checks. Return exactly these fields on stdout.

```json
{"run":"<received token>","status":"pass","checks":["both_inputs"],"details":{}}
```

Keep details deterministic and free of secrets. Write diagnostics to stderr and exit nonzero
if a check fails, cannot run or produces ambiguous results. The runner rejects a stale
token, mismatched checks, malformed output and a nonzero exit. Commands have 240 seconds.
The engine is trusted to report truthfully. The protocol cannot prove command honesty.

Verification executes the matrix first, then engines in name order with `mutation` last.
A dedicated proof run requires `proof` and runs it alone. A mutation run requires
`mutation` and runs the complete baseline too. Omit unsupported engines entirely.
Never silently skip a declared check. An arbitrary engine name adds no automatic proof claim.

## Optional engine detail checks

An engine can declare a nonempty `detail_checks` object alongside `command`,
`checks` and `scope`. For example, a mutation engine can require both positive
baseline coverage and a specific effect after injecting a fault.

```json
{
  "mutation": {
    "command": ["python3", "check_control.py"],
    "scope": "An isolated fault removes one path and preserves another.",
    "checks": ["path_loss"],
    "detail_checks": {
      "exploration": {"path": ["distinct", "graph.safe"], "minimum": 1},
      "baseline": {"path": ["before", "effects"], "equals": 1},
      "absent": {"path": ["after", "effects"], "equals": 0},
      "neighbor": {"path": ["after", "other_path"], "equals": true}
    }
  }
}
```

This engine's `details` could be
`{"distinct":{"graph.safe":42},"before":{"effects":1},"after":{"effects":0,"other_path":true}}`.

- Use a stable identifier for each check. All checks must hold. Each `path` is a
  nonempty list of literal, nonblank object keys starting at `details`. Dots are
  part of a key. Missing keys, arrays along the path and non-object parents fail.
- Choose exactly one operator. `equals` matches the value and type of an integer,
  string or boolean. `minimum` accepts integers at or above the bound. The CLI
  requires integer literals even when a schema library treats `1.0` as an integer.
  `false`, `0` and `0.0` are distinct.
- Fresh execution checks each engine before continuing. `report` validates the
  same conditions against the local declaration without executing commands. The
  skill uses that command for plain and PR evidence. Review the reported check
  names against `plan`. [CLI detail requirements](cli.md#check-engine-details)
  can add independent checks. Other fields remain opaque. Engines without a
  declaration work by default and fail under `--strict-details`.
- Existing v1 contracts continue to work. Older runners reject the optional field.
  Update pinned runners before adding it. Regenerate evidence after changing core
  files or the declaration because their hashes are part of the receipt.

Keep richer temporal, relational and domain assertions in the project engine.
Derive details from actual observations. Even a matching unsigned receipt cannot
establish that the checks ran, that the actor and order were correct or that an
unhashed input was unchanged. Retain raw traces and compare them independently.
See [choosing controls](../skills/conformance/references/claim-controls.md).
