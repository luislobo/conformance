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
