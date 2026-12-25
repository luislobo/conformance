# Conformance

[![Verification](https://github.com/luislobo/conformance/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/luislobo/conformance/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Conformance is a Python CLI for checking whether different implementations of a
rule produce the expected results. Give it a sequence of inputs, expected
observations, and a command for each implementation. It reports the first
mismatch and can run proof and mutation checks defined by your project.

For example, should a payment of 6,000 succeed against a balance of 6,000?
The [payment example](examples/payment/cases.csv) checks this boundary in Java,
Python, and Node.js. A deliberately faulty implementation accepts a future
revision. The original eight examples missed it. The ninth case and Lean now catch it independently.

[CLI guide](docs/cli.md) · [Write a contract](docs/contracts.md) ·
[Adapters](docs/adapters.md) · [Examples](docs/examples.md) ·
[Evidence levels](docs/levels.md) · [Architecture](docs/architecture.md) ·
[Roadmap](docs/roadmap.md)

## Start with one disputed outcome

[Follow the crossing from promise to evidence](docs/lifecycle.md). A delayed
message clears the wrong vehicle. The implementation is unsafe, yet a weaker
safety check passes. Predict the first disagreement before opening the receipt.

## Quick start

You need Python 3.10 or newer. The CLI uses the Python standard library at runtime.
The commands below use a POSIX shell.

```sh
git clone https://github.com/luislobo/conformance.git
cd conformance
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
conformance discover
conformance plan --rule payment.authorization
```

Discovery and planning inspect files without running project commands.
**Adapters and engines run with your permissions.** Review the commands and their
source before executing them. Isolate untrusted projects from credentials,
sensitive files, and network access.

### Run a first check

With JDK 11+ and Node.js 18+ on your PATH, run the three payment adapters.
This command only checks the scenarios. You can try it before installing Lean.

```sh
conformance check examples/payment/matrix.json --json
```

A successful run prints the adapter and case counts.

```json
{
  "adapters": 3,
  "cases": 9
}
```

A mismatch returns a nonzero exit status. The runner compares each adapter
with the expected values in the CSV, so a shared mistake can still be detected.

## Check a pull request

Keep applicable verification sources in the same PR as the implementation.
Preview the impact from the Git root before executing any project commands.

```sh
conformance affected --base origin/main --json
```

Use [the PR guide](docs/pull-requests.md) to enforce coverage in CI, explain
reuse of existing checks and review the evidence after changes.

## Run the full verification

Both examples use **Lean 4.19.0**. Put that version of `lean` on your PATH.
Each contract runs its scenarios and every declared proof and mutation check.

| Contract | Scenario coverage | Additional checks |
| --- | --- | --- |
| [Payment](examples/payment/contract.json) | 9 cases in Java, Python, and Node.js | 3 conditional refinement proofs and 5 mutations |
| [Intersection](examples/intersection/contract.json) | 11 steps in Python, TLC, and a Lean harness | 2 Lean lemmas, 2 fault observations and a weakened safety rule |

To verify payment alone, use the same JDK and Node.js installation as above.

```sh
conformance doctor --rule payment.authorization
conformance verify --rule payment.authorization
```

For the intersection, download `tla2tools.jar` from
[TLA+ tools 1.7.4](https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4).
Set the path below to the downloaded file. The example checks that a late
departure message for vehicle 1 leaves vehicle 2 in the intersection.

```sh
export TLA2TOOLS_JAR=/absolute/path/to/tla2tools.jar
conformance doctor --rule intersection.stale-departure
conformance verify --rule intersection.stale-departure
```

### Save and replay evidence

From the repository root, omit the rule selector to run both examples and
the repository's [contract selection](impact.contract.json), [skill evidence](skill.contract.json)
and [compatibility commands](compatibility.contract.json) checks. The
[self-checks](docs/architecture.md#repository-self-checks) require specific failures
when temporary copies of the implementation are changed.
Check each command’s exit status before continuing.

```sh
mkdir -p .evidence
conformance verify --json > .evidence/contracts.json
conformance report .evidence/contracts.json
conformance verify --compare .evidence/contracts.json
```

`report` checks the saved evidence against local input hashes. `verify --compare`
reruns the checks and compares the results. The evidence is unsigned and relies
on the adapters and proof drivers accurately reporting what they checked.
[Optional detail checks](docs/contracts.md#optional-engine-detail-checks) validate
declared observations on execution and replay. For the skill contract, add a one-off requirement with
`--require-detail 'proof:/distinct/Policy>=1'`. Use `--strict-details` to
require declarations on every selected engine. [See CLI examples and limits](docs/cli.md#check-engine-details).
Fields outside those checks remain opaque.
[Choose a control](skills/conformance/references/claim-controls.md) that would fail
if the behavior you claim were wrong.

**What a pass means.** Scenario agreement covers the supplied cases. The payment
proof covers a restricted expression language under explicit assumptions about
translation and execution. The intersection lemmas cover departure identity,
with the harness supplying the other transitions. Neither example proves an
entire application correct. See the [assumptions and limits](docs/examples.md).

## Use Conformance in your own project

Run `conformance discover` from your project root. The CLI finds `contract.json`
and `*.contract.json` files automatically. No domain profile or registry is required.

1. Run `conformance init` to create an empty `.conformance/` directory if needed.
2. Write a scenario matrix, independent expected outputs, and adapters for the
   implementations you want to compare.
3. Use [conformance draft](docs/cli.md#draft-from-an-existing-matrix) to propose
   a contract. Review the inputs and assumptions, then save it beside the matrix.
4. Inspect `conformance plan`, check prerequisites with `conformance doctor`,
   and run `conformance verify`. Select one contract with `--rule ID`.

To start from a working example in a separate directory, use
`conformance init DIRECTORY --example payment` or replace `payment` with
`intersection`. Plain `init` leaves domain choices to your project.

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
requires both examples and both repository verification contracts. It checks a pinned Lean archive and TLA+ JAR, runs the suite,
then compares checkout results with an installed wheel in a fresh directory.
Successful runs retain evidence for 14 days. Run `bash scripts/ci.sh` with the package
installed to reproduce it. The script downloads and checks the JAR when unset.

## Use the skill

The [project skill](skills/conformance/SKILL.md) is linked under `.agents/skills/`.
For a global installation, install the entire `skills/conformance` directory in your
host's skill directory and put the CLI on PATH. The Python package and skill can
live in different environments. The helpers use the installed CLI's JSON interface
so project code, CI and the skill share one definition of coverage.

Ask `$conformance` to inspect the workspace, propose a contract or check PR evidence.
See [helper commands](skills/conformance/references/helpers.md) and
[starter files](skills/conformance/references/contracts.md).

## License

[MIT](LICENSE) © 2026 Luis Lobo. The intersection example includes excerpts from
[Intersection Verification](examples/intersection/UPSTREAM.md) with their source revision and credits.
