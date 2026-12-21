# Conformance

Compare independent implementations and models on ordered scenarios. Requires Python 3.10+.

Run `python3 conformance.py path/to/matrix.json` from the working directory expected by the adapters.
Run `python3 -m unittest discover -v` for tests.

Use only reviewed manifests and code with synthetic inputs. Commands run as you with inherited
environment and working directory. Use an isolated environment without credentials or network
access for third-party work.

## Scenario protocol

A JSON manifest contains a CSV path (`cases`, relative to the manifest), ordered case IDs
(`sequence`), expected column names (`outputs`), at least two named argument lists (`adapters`)
and a `rules` object mapping each rule to a reference per adapter. CSV inputs include `id` and
`rule`. Every cell is a nonempty string.

Each command receives one JSON object on stdin with a fresh `run` token and ordered `cases`
without expected columns. Return that token and `rows`, each containing `id` and `actual`
(an array of strings in output order). Use stderr for diagnostics. The runner rejects missing,
stale, reordered, duplicate or differing observations and adapter failures. A pass establishes
agreement on those cases only. References are descriptive. Review adapter independence, artifact
freshness and the actual entry points separately.

## Synthetic payment example

Run `python3 conformance.py examples/payment/matrix.json` with a JDK (11+) and Node.js
(18+) on PATH. The three adapters exercise the local Java, Python and ECMAScript modules.
The rule admits a positive charge only for the current revision and within the remaining
balance. The input domain is five nonnegative signed 64-bit integers. Monetary values are
exact minor units. Python takes plain integers and Node takes BigInts. This demo assumes
the caller already validated and converted the inputs. No real payments or integrations run.
