---
name: conformance
description: Use the Conformance CLI to inspect scenario matrices, compare independent adapters, check restricted payment-v1 Lean proofs and mutations, or audit verification evidence. Use for this protocol and its coverage claims, not general theorem proving.
---

# Conformance

Identify the exact rule and the workspace that owns it. Use `conformance` from the installed
package or `python3 /path/to/conformance/cli.py` from a trusted checkout. Keep the working
directory expected by the adapters. Check the exit status even in JSON mode.

- **Inspect** with `conformance discover --json`. It inventories existing matrix.json files.
  No results means no recognized matrix. Never initialize the payment demo to answer a
  question about unrelated production behavior.
- **Run scenarios** with `conformance check PATH --json`. Read the manifest, commands and
  adapter sources first. They run with the current environment and privileges. Keep
  synthetic data independent of production and isolate third-party runs without credentials
  or network access. See [scenario design](references/scenarios.md) for new rules.
- **Verify payment-v1** only when the target is the canonical charge example. Run
  `conformance doctor --json`, then `conformance verify --rule charge --json`. Save stdout to a
  new file for comparison. Run `conformance mutate --json` for the four required controls.
  See [proof review](references/proofs.md) for the scope and failure modes.
- **Review saved results** with `conformance report FILE`. For fresh evidence rerun
  `conformance verify --compare FILE --json`. Never redirect into the reference file.
  If only a report is available, identify it as an unsigned record.

Report the rule, revision, commands, scenario counts, proved properties, failed controls
and remaining assumptions separately. A skipped check is an open item. Keep the original
contract fixed while investigating failures. Do not weaken a guard, change expected
observations or enable new axioms just to obtain a pass.
