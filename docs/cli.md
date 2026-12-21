# CLI guide

Install from a trusted checkout with Python 3.10 or newer.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
conformance doctor
```

The package has no runtime Python dependencies. The payment profile needs Node.js 18+,
a JDK 11+ with compatible `java` and `javac`, and Lean 4.19.0 on PATH. An elan proxy
can use the packaged toolchain pin. An unpacked Lean installation in the checkout's
`.tools` directory is visible to the source commands. For a regular wheel installation
export its bin directory on PATH. Reinstall after changes or use an editable install
during development. `python3 cli.py` runs the same interface from source.

## Start an isolated example

```sh
conformance init /tmp/charge-demo
cd /tmp/charge-demo
conformance discover
conformance check examples/payment/matrix.json
conformance prove --json
conformance verify --rule charge --json > run.json
conformance report run.json --format markdown
conformance verify --compare run.json
conformance mutate
```

The repository already includes the example. Skip initialization there. The installed
CLI reads the current working directory for project inputs. A missing project fails
verification. Initialization creates `examples/payment` and refuses to replace it.

| Command | Behavior |
| --- | --- |
| `doctor` | Check payment prerequisites. A missing or incompatible tool returns a nonzero status. |
| `discover [directory]` | List validated matrix.json manifests, rules and adapters. Hidden, build, dependency and distribution directories are skipped. No adapter execution or inference about arbitrary source. |
| `check MANIFEST` | Run a reviewed scenario matrix. Commands inherit the working directory. Input CSV paths resolve from the manifest. |
| `prove [directory]` | Check the three canonical payment files against the packaged Lean model. Defaults to examples/payment. |
| `verify` | Require both the payment scenarios and subset proofs. The only rule is charge. The supported numeric requirement is L4. A request for L6 fails. |
| `mutate` | Run the baseline gate and require specific Lean failures for four changes in temporary copies of the original example. |
| `report FILE` | Display recorded results and check local file hashes. A pass does not authenticate report contents. Use verify --compare to rerun. |

Use `--json` on any command. Inspect the exit code before consuming stdout. A failed
doctor command returns its diagnostic inventory. Other failed checks return an error
field in JSON mode. Keep stderr for adapter diagnostics. Never redirect a comparison
into its own reference file. Only run trusted adapters and manifests in a suitable sandbox.

## Extending coverage

Use [the scenario protocol](../README.md#scenario-protocol) for new domains. Adding a
manifest does not add a Lean verifier. Each new proof profile requires an independently
reviewed specification, semantics, extraction boundary, proof controls and evidence tests.
Consult [the level definitions](levels.md) before describing coverage.
