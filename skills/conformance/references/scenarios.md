# Design an independent scenario matrix

1. Identify the decision, observable effects, exact units and ordering. Include a successful
   path, boundary, rejection and a replay or recovery case where meaningful.
2. Use a CSV with unique `id`, stable `rule`, input columns and expected output columns.
   Independently review the expected results. Keep a separate ordered `sequence` in the JSON
   manifest, a relative `cases` path, ordered `outputs`, named command arrays in `adapters`
   and a `rules` mapping from each rule to a reference per adapter.
3. Two or more independent commands each read a JSON request with `run` and `cases` from
   stdin. Expected columns are withheld. Return `run` and ordered `rows` on stdout. Each row
   must include exactly `id` and `actual`, an array of strings in output order. Put
   diagnostics on stderr. Fail when the real handler or current artifact cannot be exercised.
4. In a disposable copy, break an implementation decision and demonstrate the expected
   observable mismatch. A missing executable or parser failure is a different failure.
   Restore the good input and recheck.

A match supports L4 for these scenarios. It does not establish independence of the
adapters, completeness of the specification or behavior on untested inputs.
