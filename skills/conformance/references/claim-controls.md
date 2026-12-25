# Select a control for the claim

Ask **what evidence would fail if the claimed behavior were wrong?** Write the
specific observation and failure criterion before choosing the tool. A build and
a direct caller check can suffice for a narrow claim such as “this renamed method
compiles and the existing caller returns the same value on these inputs.” Follow
any additional project requirements. A successful build alone says nothing about
recovery, progress or live registration.

## Make the distinguishing case observable

| Claim | Required observation | Deliberate fault and expected result |
| --- | --- | --- |
| Ordered recovery or reachability | Name the actor, exact starting condition, ordered events and durable effect. Track the same operation across transitions. | Disable just the claimed path. The witness must disappear while a similar successful path remains possible. |
| Safety | Derive a forbidden state or transition from the specification independently of the implementation guard. Observe a reachable boundary and the effect count. | Weaken one guard. Require the named invariant to fail on the intended transition. Check that the invariant ran. |
| Eligibility | Start with all facts satisfied. Change one fact at a time and test immediately below, on and above each threshold. Include an eligible success. | Drop one required fact or change an inclusive boundary. Require the corresponding decision to change. An always-deny implementation must fail. |
| Concurrency | Synchronize competing readers at the same snapshot, then allow both writes. Vary ordering, process boundaries and retry. Inspect committed rows, uniqueness, ownership and external effects. | Remove the serialization or conflict check. Observe the forbidden durable outcome under the forced schedule. An exception alone cannot establish what committed. |
| Progress | Put an eligible item behind a full batch of repeatedly failing work. Compare batch size minus one, exactly full and larger. State fairness of scheduling, selection and attempt termination separately. | Keep scheduling fair but always select the same failing prefix. Require a starvation cycle or a missed stated bound. A finite successful run alone cannot prove eventual service. |
| Integration | Exercise the actual entry point and observe the downstream effect with an isolated sink. Distinguish caller, registration, dispatch and handler. | Detach the registration only. The real caller must lose the effect while direct handler execution still succeeds. |

For ordered recovery, a replacement elected **before** a failure cannot demonstrate
election **after** it. Preserve a trace of failure, replacement election, claim by
that replacement and completion for the same operation. Likewise, require a hold
before a claim if that is the precondition. A hold after the effect is a useful
near miss. Use history flags, a trace monitor or a graph search over both model
state and matched prefix when the final state forgets order. Specify whether
unrelated events may intervene. Do not combine events from different paths.

## Decide what a pass establishes

1. **Model facts.** Record bounds, initial conditions, fairness, theorem and axiom
   audit, checked invariants, witnesses and counterexamples. A nonzero state
   count cannot establish a particular path.
2. **Implementation observations.** Record the caller, data, schedule, tools,
   committed effects and failure diagnostics. Identify substituted dependencies.
3. **Correspondence.** Map each model event, actor, guard and effect to a real
   observation. Identify abstractions, uncovered paths and unverified assumptions.
   If the model passes a fault that removes the required path, leave that claim open.

Start from a passing baseline. Change one cause in an isolated copy, verify the
fault was applied and require the specific witness loss, counterexample or
observable mismatch. Preserve the unaffected success and replay the original.
A crash, missing dependency, timeout or unrelated failure cannot satisfy a control.
Keep raw results and match them to the revision and [engine detail checks](contracts.md).

## Test the rule before testing its implementation

Keep the approved examples independent of the rule being checked. For a changed
decision, check that the specification admits a success and excludes a forbidden
neighbor. In a temporary copy weaken just one clause. Require the forbidden
outcome to become possible while the neighboring success survives. For payment,
change revision equality to allow future revisions. Prove the expected decisions
for stale, current and future inputs in both copies before counting the fault.
Keep model, spec and implementation changes in separate observations.

For each assumption, name the caller or dependency responsible, its check and
any remaining trust. Keep v1 assumptions as strings. Use engine detail checks
for measured facts, including survivor counts, actual witnesses and the seed and
bounds of generated cases. Retain replay inputs on failure. Exclude tool errors
from detected faults and review equivalent mutations independently.

A project can opt into a pinned PDD Kit backend. Keep the wrapper and its inputs
in the consumer. Validate the version, exit status and specific result, including
the named invariant and final state of a counterexample. Reject partial checks.
A TLC result through two front ends is still one checker. Replay runtime traces
and review the translation to model states separately. For high-assurance work,
record independent review of intent and behavior at the final revision, or state
which review is missing. Do not silently install tools or relax required checks.
