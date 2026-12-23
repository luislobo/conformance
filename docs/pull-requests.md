# Verification in the same pull request

A behavioral change and its correctness obligations travel in the same PR.
Identify the affected rule and expected behavior independently of the code.
Commit the applicable contract, matrix, expected cases, adapters, checker sources,
regression tests, TLA+ specification and Lean 4 proofs alongside the implementation.
For a bug, reproduce the failure before the fix. For a changed requirement, show
which cases distinguish the new rule. Run a deliberate fault and confirm the
intended failure. Preserve ordering when a trace depends on earlier events.

Reuse existing coverage if it still covers the changed boundary. Identify the
contract, the unchanged guarantees and the relevant cases in the PR. Rerun
against the final head after every behavior-changing review fix. Missing or
stale required coverage blocks completion and readiness. Deferral requires
explicit owner approval with scope, risk and follow-up recorded. The CLI has
no approval bypass. A reviewer must also check the scope of any exemption.

## Inspect the change

Run from the Git root with the base branch and its history available locally.

```sh
conformance affected --base origin/main --json
conformance plan --rule payment.authorization --json
```

The default is a read-only preview. It returns the merge base, HEAD, dirty
status, changed paths, affected IDs and explanations without running adapters.
It compares both the index and working tree to the merge base and includes
non-ignored untracked paths. Staged changes remain visible even when an
unstaged edit restores the original content. Git
deletions and additions are examined separately, including both sides of moves.
Contract IDs must remain stable for moves. Missing Git history or malformed
contracts cause errors. No common ancestor means there is no usable baseline.

Each contract owns its declaration, matrix, CSV and declared inputs. List all
implementation files, dependencies, models and test drivers needed to reproduce
the checks. Shared files select every declaring contract. Place contracts at
a common ancestor of their files. Use regular files tracked by Git. A dependency
omitted from the declaration cannot be inferred from imports or commands.

## Gate and run

```sh
conformance affected --base origin/main --strict --exclude 'docs/*' --json
conformance affected --base origin/main --verify --exclude 'docs/*' --json
```

Choose at most one of `--strict` and `--verify`. Supplying both in either
order fails during argument parsing, before any adapters or engines run.

- `--strict` returns nonzero for gaps without executing contracts. It can be
  used during development. The default preview reports the same gaps in `blocked`.
- `--verify` enforces the gate on a clean committed checkout and executes each
  affected contract once in ID order. Review commands first. Verify untrusted PRs
  in isolated jobs with read-only permissions, no secrets and no persisted credentials.
  The JSON contains a `results` array on success. An empty selection verifies
  zero contracts and makes no behavioral claim.
- Add `--strict-details` to `--verify` to require a declaration on every selected
  engine. Add `--require-detail` for independent observations shared by all
  selected contracts. Both [detail options](cli.md#check-engine-details)
  require a nonempty selection. Supply mandatory review checks again when
  validating unsigned PR results.
- `unmapped` lists changed paths with no owner. Repeat `--exclude` only for
  reviewed non-rule paths. Patterns are case-sensitive repository-relative
  shell globs where `*` can span directories. They only filter unmapped paths.
  Keep exclusions narrow and audit changes to CI policy.
- `removed`, `dropped` and `missing_checks` flag deleted IDs, surviving files
  removed from a contract, and lost rules, adapters, scenario IDs, engine checks or named
  detail checks. Review changes to the paths, operators and bounds of retained
  check names manually.
  Renames of an ID count as removals. A legitimate retirement needs a reviewed
  policy change. A reuse note cannot override these checks.
- If a contract is affected but its declaration, matrix and CSV are unchanged,
  `needs_reuse` requires a separate line in the **head commit message** for
  each reused ID. Repeat it on a newer head if still applicable. For example:

```text
Conformance-Reuse: payment.authorization The refactor preserves the integer domain and the exact-balance and stale-revision cases exercise the changed branch.
```

Only the presence of a reason is checked mechanically. Reviewers assess whether
the reason is sound, the declared sources are complete and any changed artifact
actually tests the new behavior. Editing a manifest alone cannot establish that.

## CI and review

Fetch full history and check out the exact PR head. Pass the target commit SHA
as `--base`. Save the plan, results, versions and revision as CI artifacts outside
the tracked source tree. Keep logs, generated reports and temporary faults out of
the commit. See the [workflow](../.github/workflows/verify.yml) and
[CI script](../scripts/ci.sh). Require the verification job through your repository's
branch rules if merges must be prevented automatically.

This repository also runs both packaged examples in full. Its own
[impact contract](../impact.contract.json) compares the Python reuse decision with
an executable Lean model for all eight Boolean inputs. TLC checks the decision
after inspection and Lean proves exactly when reuse is possible. Both reject the
missing-reason fault. The mode model covers all four flag combinations.
Lean proves that strict mode only inspects or rejects. TLC checks dispatch
and both tools reject a version that executes conflicting flags.
The [Git regression tests](../tests/test_affected.py)
exercise path mapping, exit behavior and adapter execution in each mode. The model assumes correct input flags
and does not establish the completeness of repository declarations.
