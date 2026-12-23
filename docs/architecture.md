# Architecture and trust boundaries

A contract connects a rule to observable behavior and optionally to stronger checks.
The same installed core processes every domain. The package ships examples as data
so the CLI can copy them on explicit request.

```mermaid
flowchart LR
  D[Discovery] --> C[Validated contracts]
  C --> P[Plan and input hashes]
  P --> R[Scenario runner]
  R --> A[Project adapters]
  A --> M[Ordered comparison]
  M --> E[Project proof and control commands]
  E --> V[Validate receipts and recheck hashes]
  V --> J[Versioned evidence]
```

| Component | Responsibility |
| --- | --- |
| [affected.py](../affected.py) | Map Git changes to declarations, compare base and current obligations, and gate scoped verification. |
| [contracts.py](../contracts.py) | Find declarations, validate v1 fields, check contained paths and matrix coverage, select contracts and draft proposals. |
| [conformance.py](../conformance.py) | Run independent scenario commands with fresh tokens and compare ordered results with the expected CSV. |
| [engines.py](../engines.py) | Run optional commands, require exact check receipts, hash inputs and validate evidence. |
| [cli.py](../cli.py) | Select and plan checks, copy explicit examples, aggregate reports and compare fresh runs. |
| Project files | Define semantics, witnesses, commands, language-specific checks, assumptions and controls. |

## Extension boundaries

[Contract v1](contracts.md) uses subprocesses with JSON stdin and stdout. Any language
can produce a response. No registration, imports into core, new CLI option or global
plugin installation is required. Add a new command under the project and declare its
scope and required names. A name does not imply a proof. A verifier is responsible for
the correspondence of checked artifacts to real code, its own trust base and its exit
status. Command authors should check exact tool versions where relevant.

## Evidence v1

Each successful invocation records the action, contract ID, rules, assumptions, input
hashes, scenario counts when applicable, and a map of engine scopes, checks and details.
Results are sorted by contract ID. Tokens are checked on receipt and omitted from the
saved JSON for repeatability. Results from prove contain no scenario counts. For full
coverage use verify and preserve its exit status.

The core hashes the declaration, matrix, CSV, declared files and runner modules before
execution and checks them again afterward. Keep a stationary workspace. Review dependencies
that a declaration omitted. Neither snapshots nor tokens protect against deliberate
misreporting or transient edits. Reports are unsigned. Report validates hashes and expected
structure, including [declared detail checks](contracts.md#optional-engine-detail-checks).
[CLI requirements](cli.md#check-engine-details) are an optional per-result object
with a `strict_details` boolean and ordered `require_detail` strings. The runner
checks the entire selection first, then validates each reply before starting the
next engine. Report applies contract checks, recorded options and current review
options independently. Combining them by name could discard a stricter rule.
Other engine details are opaque. A fresh verify --compare runs everything again. Keep the checkout revision,
tool inventory, assumptions and check logs with the evidence. Never put secrets in details.

## Acceptance test for independence

[The external rule test](../tests/test_contracts.py) builds a new binary-switch contract
in a temporary directory, runs it with and without a custom engine, then rejects stale
and incomplete evidence. The [distribution test](../scripts/ci.sh) recreates both
examples from the installed package and compares evidence against the checkout. New
examples should require only project files and tests. Update core only for a reusable
protocol capability with independent tests.

## Skill integration

The [skill helpers](../skills/conformance/references/helpers.md) use the CLI on
PATH. Importing the package would tie every host to the CLI's Python environment.
In a clean interpreter the package can be absent while the executable works.
Keeping the CLI separate also keeps the installed skill small and lets a project
pin its own CLI. The tradeoff is a subprocess per check and a dependency on the
CLI interface. Preflight checks the required commands and flags.

The CLI owns discovery, Git mapping, tool probes and hash validation. The skill
checks the scope of an unsigned PR report against a new preview and sends each
receipt to the CLI by exact contract path. It checks the plan again before
returning. Use a stationary checkout and a trusted CLI. This comparison cannot
detect transient edits or demonstrate that a tool actually ran.

## Repository self-checks

Run `conformance verify --strict-details` from the repository root with the [CI prerequisites](../scripts/ci.sh).
Use `--rule conformance.skill`, `--rule conformance.compatibility` or
`--rule conformance.impact` to isolate a failure. The three contracts run from
source. Only the two examples ship in the package.

The [skill contract](../skill.contract.json) checks all eight combinations of
blocked, dirty and selected. Lean proves the acceptance condition for revision,
scope, completeness and freshness. TLC checks the two decisions together across
128 initial states. A separate model checks declared, present, typed and matching
detail flags over 16 initial states. Lean proves the same acceptance condition.
The policy model explores 32 initial combinations and 64 distinct states.
Inspection leads to acceptance only when the contract, saved checks and reviewer
checks all pass and strict mode has its declaration. Lean proves both directions.
TLC and Lean reject a version that ignores saved checks. The skill receipt counts
completed proof checks and mutation controls, with exact counts in the contract.
All three repository proof engines record the observed distinct state counts.
They require the expected initial and final counts and an empty TLC queue.
The control receipts count the expected failures after checking each diagnostic.
The adapter supplies the model flags from a finite set of receipt edits. To exercise the real validator, the Python adapter commits
two contracts in a temporary Git project, collects a full PR report, then
changes one field at a time. The validator must accept the original and reject
each violating edit for the expected reason. An inclusive boundary and a change to
an undeclared detail must still pass. The cases include changed refs,
different selections, incomplete or reordered results, proof-only runs, stale
hashes and incorrectly typed values. The integration tests also check read-only
operation and missing prerequisites.

The [compatibility contract](../compatibility.contract.json) runs `gate.py` and
`refinement.py` alongside `verify` and `prove`. A scenario mismatch must fail
the full gate while the independent proof still passes. Both commands must
reject an unknown rule. The expected rows and an executable Lean model check
the observed operations. TLC explores all combinations of the three model flags.

The [mutation driver](../verification/implementation.py) copies declared files
to a temporary directory, changes exactly one source location and runs only
the matrix to avoid recursive verification. It requires the expected adapter,
case and observed difference. A missing target, crash or unrelated failure fails
the check. CI exercises a missing reuse reason, empty selection, skipped PR
scope comparison, skipped detail type, saved requirement and strict declaration checks,
and both misrouted compatibility commands. Update the
mutation targets with any refactor that moves those decisions.

The models assume correct flag extraction. The scenarios sample Git and CLI
behavior, and the finite fixture checks both inputs of a binary operation.
These checks cannot establish complete coverage or authenticate saved evidence.
