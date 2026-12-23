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
structure, while verify --compare runs everything again. Keep the checkout revision,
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

The [skill contract](../skill.contract.json) compares the Python classifier to
Lean across eight input combinations. A blocked or dirty plan and an empty
selection are ineligible. TLC adds two Boolean inputs for a matching plan and
complete results. A counterexample with an empty selection must fail both
negative controls. The [integration tests](../tests/test_skill.py) check the
CLI boundary, including missing prerequisites, duplicate or stale evidence,
and read-only operation.
