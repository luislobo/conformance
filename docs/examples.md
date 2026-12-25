# Two consumers of the same interface

## Payment authorization

[Contract](../examples/payment/contract.json) · [Lean specification](../examples/payment/Payment.lean) · [Proof driver](../examples/payment/refinement.py)

The rule admits a positive charge only for the current revision and within the remaining
balance. Inputs are five nonnegative signed 64-bit integers, with exact monetary units.
The caller must validate and convert them to Java long, Python plain integers or Node BigInt.

The extractor proposes a typed expression tree. Lean checks that a canonical renderer
recreates each entire ASCII file including the signature, spacing and LF endings. Only
fully parenthesized arithmetic, comparisons and conjunctions over the five arguments
and zero are supported, up to 120 expression tokens. The proof requires equivalence in
both directions. It models signed 64-bit wraparound and proves every intermediate fits,
including skipped branches. Lean 4.19.0 must accept the proofs without warnings. Only
propext, Classical.choice and Quot.sound are permitted dependencies.

The payment contract checks the proof status and the number of faults rejected.
Four implementation mutations cover a future revision, Java overflow, Python zero charge and Node
exact balance. The first passed the original eight rows. The ninth rejects a future revision.
A separate specification mutation replaces equality with an inclusive inequality.
Lean checks that the decision flips for a future revision while a current one still
passes and a stale one still fails. The mutation receipt separates the four code
faults from this specification check. The proof fails at java_equivalent when
the Java comparison alone changes.
A successful proof remains conditional on the subset semantics, renderer, driver, actual
input mapping, compilers and runtimes. It does not cover an application or executable.

## Intersection lesson 6

[Contract](../examples/intersection/contract.json) · [Source pin](../examples/intersection/UPSTREAM.md) · [Trace](../examples/intersection/trace.csv)

The example contains the tutorial's unmodified controller, deliberate MovementOnly fault,
TLA+ models and Lean departure rule. The adapter uses a temporary directory to run the
pinned TLA+ tools JAR against an 11-step trace. TLC observes phase and recorded occupancy
and checks the safety invariant on that trace. The Python controller processes the same
events. The Lean harness calls receiveDeparture and implements the other trace updates.

At step 07 a delayed message for vehicle 1 must leave vehicle 2 recorded. The faulty
controller clears it and allows a conflicting green at 08. The correct controller waits
until vehicle 2 has departed. These are two required observations of one negative control.
Two Lean lemmas establish preservation for stale messages and clearing for matching
messages. They do not establish Python equivalence, sensor correctness or general liveness.
The contract checks the number of audited lemmas, the first differing event and
the observed baseline and faulty phases at step 08. The third mutation check takes the same faulty
model and substitutes recorded occupancy for physical occupancy. It requires
17 distinct baseline states, the unsafe green at state 8, and 20 states in the
misleading pass. See the [worked investigation](lifecycle.md). The tutorial's separate course checker exercises the other lessons.

## Extend an example

Keep the business specification independent. Map inputs, outputs, effects and error
behavior explicitly. For a proof, check the exact theorem, axioms and artifact freshness.
For a mutation, reject unrelated crashes and require the expected semantic failure. Return the ordered
receipt described in [the engine protocol](contracts.md). Test missing dependencies,
stale tokens, incomplete checks and a known incorrect outcome before relying on the result.
