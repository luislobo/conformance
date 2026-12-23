# CLI guide

From a trusted checkout run `python3 -m venv .venv`, activate it with
`. .venv/bin/activate`, then `python3 -m pip install .`. Use `-e .` for development.
Python 3.10+ is required. The CLI uses only the standard library at runtime.
The source entry point is `python3 cli.py`. Install the tools declared by each contract.

## Choose a scope

Discovery recursively finds `contract.json` and `*.contract.json`, including under
`.conformance/`. It skips other hidden directories, build outputs, node_modules and venv.
Run `conformance discover --json` for the inventory and `conformance plan` for commands,
assumptions, and files. Neither runs project code. A standalone matrix is discoverable
but requires a contract to participate in verification.

Use `--contract PATH` to select a file or a directory tree. Use `--rule ID` for one
contract ID or unique rule name. Rule selection checks the entire containing contract
to preserve predecessor rows. Without a selector all discovered contracts run in ID order.
Missing or ambiguous selection fails. Inspect and trust the directory before execution.

| Command | Behavior |
| --- | --- |
| [`affected --base REF`](pull-requests.md) | Inspect Git changes. Use --strict for a read-only gate or --verify for fresh scoped execution on a clean head. |
| `init [directory]` | Create an empty .conformance directory. Explicitly request a packaged example with --example NAME. Existing targets are preserved. |
| `doctor` | Check version hints for selected contracts by calling tools on PATH. |
| `check MATRIX` | Run one trusted matrix. Legacy commands inherit the caller directory. Contracts use the contract directory. Set cwd to matrix in the matrix JSON for portable commands relative to that file. |
| `prove [directory]` | Require and run only the proof engine on each selected contract. |
| `verify` | Require scenarios and every declared engine. Only L4 is accepted by --require-level. |
| `mutate` | Require mutation engines, run the baseline and then the controls. |
| `report FILE` | Compare input hashes, required checks and [declared details](contracts.md#optional-engine-detail-checks) with the selected contracts. Display an unsigned record without executing adapters. |

## Example

```sh
conformance init /tmp/charge-demo --example payment
cd /tmp/charge-demo
conformance plan
conformance doctor
conformance verify --json > run.json
conformance report run.json --format markdown
conformance verify --compare run.json
```

Use the same selection for all three evidence commands. The second verification reruns
the checks and requires the same JSON content. Object key order is ignored.
Versions and counts must be integers, and PR flags must be booleans. For
example, `true` cannot stand in for version `1`. Never redirect it into the reference file.
Inspect exit status before consuming stdout. Use `--json` for structured diagnostics.
Failed tool checks return an inventory and nonzero status. Other failures return an error.

## Migration from 0.1

Bare init no longer installs a business example. The old scenario format and script
entry points remain available. For existing demos create a fresh example with
`init --example payment` in a new directory, review and transfer your changes, and
regenerate evidence. The new envelope includes version and results per contract.
Reports from the previous hardcoded gate require their original revision for comparison.

## Draft from an existing matrix

```sh
conformance draft path/to/matrix.json --id logic.flip \
  --input model.py --input implementation.py --assume "Binary digits" --json
```

This prints a scenario-only proposal. It does not run commands or write files. Supply
inputs relative to the matrix, including adapters, source, dependencies and fixtures.
Review the proposed mapping and assumptions before saving as `contract.json` beside the
matrix. Only add proof or mutation engines with a real checker and required receipts.
