# Conformance

[CLI guide](docs/cli.md) · [Architecture and trust boundaries](docs/architecture.md) · [Verification levels](docs/levels.md) · [Roadmap](docs/roadmap.md)

Compare independent implementations and models on ordered scenarios. Requires Python 3.10+.

## Quick start

From the repository root, use Python 3.10+, JDK 11+, Node.js 18+ and Lean 4.19.0.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
conformance doctor
conformance verify --json
```

For generic scenario matrices only Python and the adapter dependencies are required.
The original script entry points are also supported.

Run `python3 conformance.py path/to/matrix.json` from the working directory expected by the adapters.
Run `python3 -m unittest discover -v` for tests.

Use only reviewed manifests and code with synthetic inputs. Commands run as you with inherited
environment and working directory. Use an isolated environment without credentials or network
access for third-party work.

## Scenario protocol

A JSON manifest contains a CSV path (`cases`, relative to the manifest), ordered case IDs
(`sequence`), expected column names (`outputs`), at least two named argument lists (`adapters`)
and a `rules` object mapping each rule to a reference per adapter. CSV inputs include `id` and
`rule`. Every cell is a nonempty string.

Each command receives one JSON object on stdin with a fresh `run` token and ordered `cases`
without expected columns. Return that token and `rows`, each containing `id` and `actual`
(an array of strings in output order). Use stderr for diagnostics. The runner rejects missing,
stale, reordered, duplicate or differing observations and adapter failures. A pass establishes
agreement on those cases only. References are descriptive. Review adapter independence, artifact
freshness and the actual entry points separately.

## Synthetic payment example

## Quick start

From the repository root, use Python 3.10+, JDK 11+, Node.js 18+ and Lean 4.19.0.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
conformance doctor
conformance verify --json
```

For generic scenario matrices only Python and the adapter dependencies are required.
The original script entry points are also supported.

Run `python3 conformance.py examples/payment/matrix.json` with a JDK (11+) and Node.js
(18+) on PATH. The three adapters exercise the local Java, Python and ECMAScript modules.
The rule admits a positive charge only for the current revision and within the remaining
balance. The input domain is five nonnegative signed 64-bit integers. Monetary values are
exact minor units. Python takes plain integers and Node takes BigInts. This demo assumes
the caller already validated and converted the inputs. No real payments or integrations run.

## Payment refinement prototype

Use Lean 4.19.0 via the pinned `lean-toolchain` with elan, a matching `lean` on PATH,
or the official binary unpacked under `.tools/lean-4.19.0-linux/`. Run
`python3 refinement.py` or supply a directory with all three example filenames.
The checker regenerates the proof on each run. It reads the three source files as ASCII
without importing or running them. It runs the trusted local Lean model and proof templates.
Keep the repository, tools and build environment trusted.

[Payment.lean](formal/Payment.lean) defines the independent authorization predicate,
input domain, arithmetic bounds, expression semantics and canonical renderers. The extractor
proposes a typed expression tree. Lean checks that rendering it reproduces the **entire**
input string, proves all Java intermediates fit signed 64-bit arithmetic (even in skipped
branches), and proves acceptance iff authorized for all inputs in the domain. The report
records hashes of source bytes, model and generated proof, the Lean version and axiom audits.
Only `propext`, `Quot.sound` and `Classical.choice` are allowed.

The accepted syntax is intentionally tiny. Preserve the example file wrappers, argument
order, spaces, UTF-8 ASCII subset, LF line endings and final newline. Fully parenthesize
binary terms (`+`, `-`), comparisons and conjunctions. Leaves are the five inputs or
zero (`0n` for Node). Use language-specific equality and conjunction. No method calls,
additional statements, conversions or dynamic features. A maximum of 120 expression
tokens applies. Unsupported forms fail closed.

The proof is conditional on the renderer and the defined subset matching the host languages,
the file-to-proof driver passing the actual bytes, correct input conversion, and the
compiler and runtimes. It does not cover arbitrary source, surrounding handlers, timing,
database reads or deployed binaries. Exact reproduction is stronger than trusting the
extractor's proposed tree alone. It cannot prove that a renderer models its host correctly.

## Combined gate

From this repository root, run the complete payment profile and reproduce its evidence.

```sh
mkdir -p .evidence
python3 gate.py > .evidence/payment.json
python3 gate.py --compare .evidence/payment.json
```

Check the exit status. Both commands execute all three adapters and regenerate the Lean
proofs. The second requires identical JSON evidence, including hashes of the matrix, inputs,
adapters and verification code. These are reproducibility checks in a trusted, stationary
workspace. The report is not signed and does not certify a deployment. The scenario
runner alone stays available to existing manifests without a proof profile.

Run `python3 -m unittest discover -v` for the full regression suite, including the mutation
that accepts a future revision. That change passes every example in the CSV and fails
the universal Java authorization theorem. Other controls cover arithmetic overflow, Python
zero amounts, Node exact balance and unsupported rounding conversions, mismatched source
wrappers, missing adapters and stale evidence.

For Java the decision semantics explicitly reduce every sum and difference modulo 2⁶⁴
and interpret the result as signed. Lean proves that, for any accepted expression tree
whose intermediates fit, this semantics agrees with exact integer arithmetic. The payment
proof discharges that condition for the actual Java expression over the entire domain.
Python integers and Node BigInts use exact arithmetic in the subset.

## Project skill

The [Conformance skill](skills/conformance/SKILL.md) is linked from
`.agents/skills/conformance` for repository discovery. In a compatible client, ask
`$conformance` to inspect the local matrix and explain the scope of the evidence.
The skill uses the same CLI as CI. No global installation is required.

## Continuous verification

The [GitHub Actions workflow](.github/workflows/verify.yml) runs on pushes to main,
pull requests and manual dispatch. It checks the Lean archive digest, installs the
Python package, runs the regression suite, compares source and installed results,
and tests the mutation controls. Successful runs retain the revision, tool inventory,
proof evidence, comparison outputs and control results as an artifact for 14 days.

To reproduce locally, install the wheel with `python3 -m pip install .` in an active
virtual environment, put Lean 4.19.0 on PATH, and run `bash scripts/ci.sh` from the
checkout root. Reports go to `build/evidence`. Use a clean checkout for revision evidence.
