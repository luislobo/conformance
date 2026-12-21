# Build a scenario adapter

Choose an observable consequence of the rule, such as a balance, recorded occupant
or returned decision. Specify units, identity, ordering, reset behavior and what state
persists across rows. Independently determine acceptable outcomes. Include a boundary,
a rejection, a successful path and a replay where meaningful.

For a reservation rule a CSV could contain these rows.

```csv
id,rule,available,units,ok
low,reserve,1,2,false
exact,reserve,2,2,true
```

A corresponding matrix can run commands relative to this file.

```json
{
  "cwd": "matrix",
  "cases": "stock.csv",
  "sequence": ["low","exact"],
  "outputs": ["ok"],
  "rules": {"reserve": {"model": "remaining", "code": "reserve"}},
  "adapters": {"model": ["python3","model.py"], "code": ["node","reserve.mjs"]}
}
```

The input and response for one command have this shape.

```json
{"run":"abc","cases":[{"id":"low","rule":"reserve","available":"1","units":"2"},{"id":"exact","rule":"reserve","available":"2","units":"2"}]}
```

```json
{"run":"abc","rows":[{"id":"low","actual":["false"]},{"id":"exact","actual":["true"]}]}
```

Exercise actual entry points. Require a current build or compile fresh. Fail on skipped
rows, malformed input, missing dependencies or runtime exceptions. Keep the oracle independent
from the code. The runner can compare observations but cannot enforce this independence.

Run `conformance check path/to/matrix.json`. In a disposable copy change one implementation's
inclusive comparison to strict. Require the expected mismatch on exact. Restore it and
repeat. Add the verified inputs to a [contract](contracts.md). Use the
[payment adapter](../examples/payment/adapter.py) or [trace adapter](../examples/intersection/adapter.py)
for complete examples.
