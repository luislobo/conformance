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
