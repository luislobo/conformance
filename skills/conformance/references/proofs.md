# Execute and interpret evidence

From a trusted project, replace ID with the discovered contract identifier.

```sh
conformance doctor --rule ID
conformance verify --rule ID --json > fresh.json
conformance report fresh.json --rule ID
conformance verify --rule ID --compare fresh.json
```

Use a new output path. Check the exit status. A report compares hashes and structure
without running project code. For fresh assurance rerun with the same selection.
Avoid storing secrets or non-deterministic timestamps in engine details.

- `check MATRIX` exercises scenarios only. L4 covers the tested observations.
- `prove --rule ID` runs just the declared proof engine. Inspect theorem statements,
  reviewed axioms and how they map to production code. Model proofs can establish L3.
- `mutate --rule ID` requires a mutation engine and includes the baseline. A compiler
  crash, unrelated proof error or missing executable is not a successful control.
- `verify` includes the scenario matrix and all declared engines. A contract without
  a proof engine produces no proof. A generic L6 requirement is unsupported.

## Review the claim

Use [claim-specific controls](claim-controls.md) to choose the fault and the
observation that must change. Compare engine details with independent logs,
traces and committed effects. Verify the selected runtime and the model actually
cover the same path. Separate the three conclusions in the report.

## PR checks

From the Git root, run `conformance affected --base BASE --json` for the actual
target ref. Inspect changed paths, unmapped files, exclusions and lost checks.
Compare the diff with declared inputs and obligations. Empty discovery and
cosmetic artifact edits do not demonstrate coverage. For unchanged declarations,
matrices and cases, include `Conformance-Reuse: ID reason` in the head commit
message and explain the preserved boundary in the PR. Use one line per ID.
Use `--strict` for a non-executing gate. It is mutually exclusive with `--verify`. After reviewing the commands, use
`--verify` on a clean committed checkout for fresh results. Record the head SHA,
scenarios, controls and limitations. Never execute PR code in read-only review.

## Reference cases

For payment.authorization, the implementation is tied to a canonical rendering and
a restricted expression semantics. The future revision fault fails the ninth CSV case and the equivalence proof.
A separate specification mutation checks the future, current and stale decisions. Trust input conversions, the semantics and runtimes.

For intersection.stale-departure, TLC and Python replay the transitions. Lean proves
only the two departure properties. Other Lean trace updates come from the harness.
A stale message clears the wrong vehicle at 07 in the faulty controller, allowing a
conflicting green at 08. Never describe this as a proof of the Python controller.

## Evidence origin

For local feedback keep the command and revision. Label saved unsigned evidence
as replayed. When a consumer requires authenticated CI output, use its independently
approved policy to verify the signer, workflow revision, repository, commit, run,
attempt and artifact contents. Then replay the selected contract with the consumer's
strict requirements. Check the original receipt for the required execution mode.
Reject mismatches and identify unavailable evidence explicitly. Do not infer that
a tool actually ran or that an owner accepted a requirement from a signature.

In the crossing example the faulty controller reaches an unsafe green at state 8.
The strict mutation receipt requires a second observation. Holding the controller
fixed, a rule that checks only recorded occupancy passes over 20 states. These
checks establish sensitivity to the choice of observation within the model.
