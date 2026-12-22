---
name: conformance
description: Check same-PR verification coverage, discover and draft project contracts, build independent scenario adapters, run Conformance CLI checks and review proof, mutation and trace evidence. Use for the Conformance protocol and its coverage claims, not generic theorem proving.
---

# Conformance

Work from the repository that owns the rule. Use the installed `conformance` command
or `python3 /path/to/conformance/cli.py`. Keep project-specific behavior in the consuming
project. No business rule needs a branch in the CLI.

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

Review executable commands and their source first. Adapters and engines run as the
current user with inherited environment. Use synthetic inputs and isolate untrusted
projects from credentials, sensitive files and network access. Inspection alone does not
authorize execution of arbitrary customer commands.

Report the rule, revision, actual checks, expected negative controls, failures and
assumptions separately. Distinguish finite scenario agreement, a proof about a model and
conditional refinement. A missing tool, unexplained failure or unsupported operation leaves
the corresponding claim open. Keep the reviewed specification independent of the implementation.
