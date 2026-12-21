# Roadmap

## Foundation in the current release

The CLI, project skill and CI share one scenario protocol. Each release should keep the
scope of the payment proof explicit, rerun the mutation controls, and compare results
from the installed package and the source checkout.

## Next decision point

Pilot one existing Java payment decision in its owning repository. Keep proprietary source,
fixtures and evidence there. Document which callers establish identity, freshness and amount
assumptions. Pair the proof with integration tests for those assumptions. Continue only when
a deliberately incorrect production decision fails the expected check and a reviewer can
explain exactly which code the proof covers.

## Later work

- Evaluate broader source extraction only after documenting which semantics the next rule requires.
- Evaluate generated traces and shrinking with reproducible coverage and retained regressions.
- Extend language semantics one construct at a time, with source correspondence and negative
  controls. Evaluate broader L6 claims only after checking the translation boundary.
- Consider Agentic Engineering, WorkMesh and Branchwarden integrations once the interface is stable.
- Defer MCP until a client needs capabilities the CLI cannot supply. Reuse the same checks and
  define execution isolation and permissions before accepting remote commands.
