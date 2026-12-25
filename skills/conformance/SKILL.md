---
name: conformance
description: Check Conformance CLI prerequisites, assess PR coverage, validate saved evidence, discover and draft project contracts, build independent scenario adapters, run Conformance CLI checks and review proof, mutation and trace evidence. Use for the Conformance protocol and its coverage claims, not generic theorem proving.
---

# Conformance

Work from the project root. Resolve `$SKILL` to the directory containing this file.
Use a trusted `conformance` on PATH and Python 3.10+. Run helpers from the skill,
keeping the project as the working directory. They print JSON. Keep business rules in the consuming project.

## Start with the claim

Ask **what evidence would fail if the claimed behavior were wrong?** Use
[claim-specific controls](references/claim-controls.md) for safety, eligibility,
ordered recovery, concurrency, progress and integration. Identify the exact
counterexample or missing witness and a nearby success that must survive.
Challenge the specification itself as well as the code.
Separate model facts, implementation observations and the mapping between them.
Review inherited dependencies, actual tool prerequisites and raw engine output.
Put lasting observations in each engine's `detail_checks`. Use `--strict-details`
to require declarations on every selected engine and repeat `--require-detail`
for [additional checks](references/contracts.md#add-cli-checks). Reassert important
checks from a trusted source when reviewing unsigned evidence. Other details are opaque.

## Choose a helper

- [Preflight](scripts/preflight.py) checks CLI capabilities and lists declared tools.
  Run `python3 -B "$SKILL/scripts/preflight.py"` first. Only use `--doctor ID` after
  reviewing the named contract and authorizing its tool probes.
- [Assess a PR](scripts/assess_pr.py) with `--base BASE --head HEAD_SHA`. Inspect the
  complete diff, exclusions and status. This cannot certify readiness.
- [Validate saved evidence](scripts/validate_evidence.py) with `FILE --base BASE --head HEAD_SHA`
  for a PR or `FILE --rule ID` for a scoped verify run. Use the same reviewed exclusions.
  See [helper examples and recovery](references/helpers.md) for both formats.

If a helper is unavailable, inspect the contract and diff manually. Use the CLI
directly for supported checks or use a trusted source checkout with
`python3 /path/to/conformance/cli.py`. Report missing evidence.

## Same-PR requirement

For behavior, invariant, transition or implementation correspondence changes,
include applicable contracts, matrices, expected cases, adapters, checker sources,
Lean 4 proofs, TLA+ specifications and regression tests in the same PR as the code.
Show the expected failure before a fix. Reuse sufficient coverage with a specific
rationale and a fresh run on the final head. Repeat after review fixes.
Block completion for missing or stale required coverage. Only explicit owner
approval can defer it. Record the scope, risk and follow-up. Keep generated
evidence in CI artifacts. See [PR checks](references/proofs.md).

## Choose the task

- **Find coverage** with `conformance discover --json`. Read `conformance plan --json`
  before execution. Identify the contract ID, entry points, adapters, assumptions and
  declared engines. Discovery finds files, not hidden business requirements.
- **Add coverage** using [contract authoring](references/contracts.md). If discovery is
  empty, inspect independent specifications, tests, incidents and the actual handler.
  Name the decision, input domain, observable result and required effects. Propose a
  contract and identify any unresolved business choices. Never initialize a sample to
  claim coverage of a different project.
- **Design a matrix** with [scenarios and adapters](references/scenarios.md). For an
  existing matrix, use `draft` and review the proposal before saving.
- **Run and review** with [proofs and evidence](references/proofs.md). Select one ID with
  `--rule ID` or one file with `--contract PATH`. Without a selector, verification runs
  every discovered contract. An unregistered matrix needs `check PATH` or a new contract.

## Execution boundary

Review executable commands and their source first. Never run project commands during read-only PR review. Adapters and engines run as the
current user with inherited environment. Use synthetic inputs and isolate untrusted
projects from credentials, sensitive files and network access. Inspection alone does not
authorize execution of arbitrary customer commands.

Report the rule, revision, actual checks, expected negative controls, failures and
assumptions separately. Distinguish finite scenario agreement, a proof about a model and
conditional refinement. A missing tool, unexplained failure or unsupported operation leaves
the corresponding claim open. Keep the reviewed specification independent of the implementation.
