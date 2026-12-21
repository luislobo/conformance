# Review payment-v1

The only built-in specification authorizes a positive charge if revisions match and
paid plus amount stays within the total. The five inputs are nonnegative signed 64-bit
integers in exact units. The example uses Java long, Python int and Node BigInt.

Use `conformance prove DIRECTORY --json` for the proof alone. The directory must contain
Payment.java, payment.py and payment.mjs in the canonical grammar. The extractor proposes
a tree. Lean checks complete source rendering, equivalence in both directions, and signed
Java arithmetic bounds. Unsupported constructs or formatting require review. Do not
replace customer code with a lookalike and transfer the proof claim.

- Source theorem failure means the tree does not reproduce the supplied file.
- Equivalence failure means the authorization proof did not close. Check both rejected
  and accepted inputs. The future revision mutation passes the CSV and fails this proof.
- Range failure means the Java expression may exceed signed bounds. Review intermediate
  arithmetic even if a mathematical rearrangement looks equivalent.
- Check the axiom audit. The reviewed set is propext, Classical.choice and Quot.sound.

Report model proof (L3), exercised agreement (L4) and conditional subset refinement.
The renderer, source semantics, caller conversions and runtimes remain assumptions.
A request for unconditional L6 or L7 is outside this tool's current scope.
