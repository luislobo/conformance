# Could a passing check miss a vehicle?

Start with the [11 events](../examples/intersection/trace.csv). Cover the last
two columns. After vehicle 2 enters, a duplicate departure for 1 arrives.
May the controller advance now? When should it be able to advance?

## Define and specify

The crossing must stay closed to conflicting traffic while occupied. The
simulator observes the road. A delayed report can legitimately leave a stale
record after a vehicle leaves. The owner cares about physical occupancy.

| Rule | Allowed | Forbidden |
| --- | --- | --- |
| departure | Release 2 after it leaves and advance at 11 | Clear 2 on receipt of departure 1 at 07 and advance at 08 |

## Model and challenge

Draw the state as phase, physical occupant, recorded occupant and message.
For the bounded [model](../examples/intersection/tutorial/models/tla/StaleDeparture.tla),
assume two distinct IDs and one slot. Predict the following before executing.

| Controller | Invariant observes | Required result |
| --- | --- | --- |
| Match ID | Road | 17 reachable states |
| Clear any ID | Road | Unsafe advance at state 8 with vehicle 2 inside |
| Clear any ID | Record | Misleading pass over 20 states |

The last two runs change one clause. The independent expectation stays fixed.
A timeout or missing invariant cannot substitute for a completed run.

## Prove and connect

[Lean](../examples/intersection/tutorial/models/lean/StaleDeparture.lean) checks
preservation under a mismatch and release under a match. The proof concerns
departure handling. The [contract](../examples/intersection/contract.json)
connects the ordered observations to Python, TLC and a Lean harness.
Write the expected columns before connecting the implementation. Use the
[worksheet](../skills/conformance/assets/obligation.md) to adapt this to another rule.

## Implement and verify

Run from a reviewed checkout with the [example prerequisites](../README.md#run-the-full-verification).
The included faulty handler stands in for the red regression. Find its first
wrong observation before inspecting the later green. Keep the positive trace to
reject a repair that simply blocks every advance.

~~~sh
conformance plan --rule intersection.stale-departure
conformance doctor --rule intersection.stale-departure
out=$(mktemp -d)
conformance verify --rule intersection.stale-departure --strict-details --json > "$out/verify.json"
conformance report "$out/verify.json" --rule intersection.stale-departure --strict-details
~~~

Read the mutation details in the JSON. The first wrong record is 07. The physical
consequence follows at 08. The 11 observations are one trace. The state counts
are separate bounded explorations. Neither predicts real sensor behavior.

## Authenticate, review and deliver

Identify the producer and revision before relying on a shared receipt. A local
replay checks the file against local inputs. Where authenticity is required,
independently verify the workflow identity, exact revision, run, attempt and
artifact hashes before replay. State any missing link. Ask another reviewer
which invariant a permanently red controller could satisfy and which row rejects
it. Carry the limits into the [PR review](pull-requests.md).
