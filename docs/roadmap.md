# Roadmap

## Foundation

Keep the generic trace protocol stable. Publish the current verification limits with every
release. Make the package installable, give agents a project skill, and run the tests,
mutation controls and reproducibility checks in CI.

## Next decision point

Pilot one existing Java payment decision in its owning repository. Keep proprietary source,
fixtures and evidence there. Document which callers establish identity, freshness and amount
assumptions. Pair the proof with integration tests for those assumptions. Continue only when
a deliberately incorrect production decision fails the expected check and a reviewer can
explain exactly which code the proof covers.

## Later work

- Test a second independent rule before generalizing the payment grammar or profile format.
- Evaluate generated traces and shrinking with reproducible coverage and retained regressions.
- Extend language semantics one construct at a time, with source correspondence and negative
  controls. Evaluate broader L6 claims only after checking the translation boundary.
- Consider Agentic Engineering, WorkMesh and Branchwarden integrations once the interface is stable.
- Defer MCP until a client needs capabilities the CLI cannot supply. Reuse the same checks and
  define execution isolation and permissions before accepting remote commands.
