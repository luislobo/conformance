# Architecture and trust boundaries

Conformance answers two different questions. Do independent commands produce the expected
observations on an ordered trace? Does the supported payment expression satisfy a rule on
every input in its domain? A scenario match alone answers the first question.

```mermaid
flowchart LR
  M[Matrix and CSV] --> R[Scenario runner]
  R -->|Inputs only| A[Java, Python, Node adapters]
  A -->|Ordered observations| C[Compare with CSV]
  F[Payment sources] --> A
  F --> E[Extract candidate tree]
  E --> L[Lean checker]
  S[Reviewed payment specification and semantics] --> L
  C --> G[Payment gate]
  L --> G
  G --> J[JSON evidence]
```

## Generic runner

[conformance.py](../conformance.py) checks manifest shape, rule references, the independent
ID sequence and exact output columns. Each adapter receives a fresh token. The runner rejects
missing, extra, reordered or stale observations. It inherits the caller's working directory,
credentials and network access. Review commands and synthetic fixtures before running them.
Isolate third-party work from secrets and shared services. A token correlates a response with
a request. It cannot establish that a command executed the named production code, read fresh
data or used an independent oracle.

## Restricted payment proof

1. [refinement.py](../refinement.py) reads the three ASCII files and proposes a typed expression
   tree for each. Proof generation never imports those source modules.
2. [Payment.lean](../formal/Payment.lean) reconstructs the complete source using a canonical
   renderer. Lean checks string equality, including function signatures and whitespace.
   The parser may reject a valid alternative spelling. A proposed tree with a different
   rendering fails the source theorem.
3. The contract requires equal revisions, a positive charge, and a paid balance plus charge
   within the total. All five inputs range from zero through 2⁶³−1. The theorem covers
   rejection and acceptance. Java arithmetic uses signed 64-bit wraparound with a separate
   range proof. Python and Node use exact integers under the stated input assumptions.
4. Lean checks the generated theorems. The driver requires successful checks and audits
   dependencies against the allowed axioms. Review the exact contract and assumptions
   whenever the business rule changes.

The trusted base includes the reviewed specification, the subset semantics and renderers,
the driver passing the right source, Lean and the accepted axioms. Applying the result to
a runtime also assumes correct input conversion, host semantics, compiler and runtime.
No theorem here covers persistence, transaction scheduling, provider behavior, the full
language grammars or executable bytes.

## Evidence

[gate.py](../gate.py) requires the payment adapters and combines the two checks. It compares
input hashes before and after the run and cross-checks the files named by the proof.
Use a stationary checkout. A transient edit and restore can evade snapshots. Compare reports
by rerunning the gate in an equivalent environment. Keep the commit, tool versions and CI
run with each report. A report alone is unsigned. A changed contract can invalidate the
interpretation of an otherwise successful run.

A useful control changes the revision guard to allow a future revision. The eight scenarios
still pass. The Lean equivalence theorem rejects the edit. See [the regression](../tests/test_gate.py).
