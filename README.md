# Conformance

Use a project-owned contract to check several implementations against the same expected
observations. Add proof or mutation commands when a rule needs stronger evidence. The core
discovers contracts, runs commands and checks their receipts. Each project supplies the
meaning of its business rules.

[CLI guide](docs/cli.md) · [Author a contract](docs/contracts.md) · [Architecture](docs/architecture.md) ·
[Evidence levels](docs/levels.md) · [Roadmap](docs/roadmap.md) · [Project skill](skills/conformance/SKILL.md)

## Start with an existing project

Use Python 3.10 or newer. Install from this trusted checkout.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
conformance discover
conformance plan
```

From a customer workspace, use the installed command. If no contracts exist, run
`conformance init` to create an empty `.conformance/` directory. Prepare a matrix and
adapters, then use [draft](docs/cli.md#draft-from-an-existing-matrix) to generate a proposal.
Review and save it beside the matrix. Discovery requires no registry. No core edits are
needed to add a new rule with its own commands.

**Execution runs project code with your privileges.** Review the selected files and
commands first. Use synthetic data. Isolate third-party projects without credentials,
sensitive files or network access. A matching report cannot establish adapter honesty.

## Run the examples

The repository contains two independent contracts. Select one with `--rule` or run both
from the root. Install Lean 4.19.0 on PATH. Payment also needs JDK 11+ and Node.js 18+.
Intersection needs Java and [TLA+ tools 1.7.4](https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4).
Set `TLA2TOOLS_JAR` to the absolute path of its tla2tools.jar before running TLC.

```sh
conformance doctor
conformance verify --rule payment.authorization
conformance verify --rule intersection.stale-departure
mkdir -p .evidence
conformance verify --json > .evidence/contracts.json
conformance report .evidence/contracts.json
conformance verify --compare .evidence/contracts.json
```

Check each exit status before continuing. Each verification runs the full ordered matrix
and all declared engines. `prove` runs just the proof. `mutate` requires controls and a
passing baseline. For a single trace use `conformance check path/to/matrix.json`.

| Contract | Observations | Additional evidence |
| --- | --- | --- |
| [Payment](examples/payment/contract.json) | 8 cases in Java, Python and Node.js | Three conditional Lean refinement proofs and four mutations |
| [Intersection](examples/intersection/contract.json) | 11 steps in Python, TLC and a Lean harness | Two Lean departure lemmas and two observations of one faulty controller |

See [example walkthroughs](docs/examples.md) for exact assumptions, controls and limitations.
Use `conformance init DIRECTORY --example payment` or `--example intersection` to copy
a packaged example to a separate workspace. Neither example is installed by a plain init.

## Scenario protocol

A JSON matrix names its CSV file in `cases`, ordered IDs in `sequence`, output columns in
`outputs`, command arrays in `adapters` and one reference per rule and adapter in
`rules`. Each CSV row has unique `id`, a `rule`, inputs and expected outputs. Use nonempty
strings. Set `"cwd": "matrix"` so commands run beside the matrix even when launched elsewhere.

The runner sends each adapter a JSON object with a fresh `run` token and ordered `cases`
on stdin. Expected outputs are withheld. Return the token and `rows` with exactly `id`
and `actual` (a list of strings in output order). Send diagnostics to stderr. Missing,
stale, extra, duplicate, reordered and differing observations fail the run.
See the [adapter guide](docs/adapters.md).

## Development and CI

Run `python3 -m unittest discover -v` with all tools available. Without TLA2TOOLS_JAR
the TLC integration test is explicitly skipped. [CI](.github/workflows/verify.yml)
requires both examples. It checks a pinned Lean archive and TLA+ JAR, runs the suite,
then compares checkout results with an installed wheel in a fresh directory.
Successful runs retain evidence for 14 days. Run `bash scripts/ci.sh` with the package
installed to reproduce it. The script downloads and checks the JAR when unset.

The [project skill](skills/conformance/SKILL.md) is linked under `.agents/skills/`.
Ask `$conformance` to inspect the workspace, propose a contract and explain the evidence.
