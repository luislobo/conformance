# Verification levels

These project labels describe evidence for a named rule and scope. They are independent
claims. A proof about one function does not imply that a concurrent system has been explored.
Record each applicable level, its domain, assumptions and evidence separately.

| Level | Claim | Minimum evidence and limit |
| --- | --- | --- |
| L1 | Examples pass | Behavioral tests with explicit expected results. Only exercised inputs are covered. |
| L2 | Bounded temporal properties hold | Model checker results with bounds, fairness assumptions, reachable witnesses and a failing control. No built-in temporal checker here. |
| L3 | A model satisfies a property | Checked theorem, definition, domain and axiom audit. Production correspondence remains separate. |
| L4 | Implementations agree on scenarios | Independent commands, ordered shared inputs and exact expected outcomes. The generic runner checks these observations. |
| L5 | Implementations agree on generated cases | Reproducible generator, seed or exhaustive finite bounds, coverage and failing controls. No generator ships yet. |
| L6 | Implementation refines a specification | Universal theorem plus a justified connection to the actual implementation and its semantics. Name every trusted translation and assumption. |
| L7 | Compilation preserves the proved behavior | A checked connection through the backend to a defined execution model. Outside the current project. |

## Reporting the payment example

Report the eight scenarios as L4 and the mathematical proof as L3. State the stronger
result separately as **conditional refinement for the payment expression subset**. The exact
source is reconstructed in Lean. Interpreting it as host language code relies on reviewed
subset semantics. There is no general Java, Python or JavaScript L6 certificate. A full
L6 requirement for a customer application remains open. Neither the table nor the CLI
awards a project-wide score.

A good handoff names the rule, revision, tested cases, theorem, trusted inputs, deliberately
broken case, result and outstanding assumptions. If a check was skipped or blocked, say so.
