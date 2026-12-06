# Evidence and source attribution

The retained audit driver/adapters are project research tooling. SQL witnesses
and generated expected/actual outputs include material extracted or adapted from:

- `xxf098/sqlparse` at `d0f12f2b4f72db1ad830d80c8508dffa9d5ad763`,
  `tests/{format,grouping,parse,regressions,split,tokenize}.rs`. Original test
  locations are retained in each extracted witness's `source` field.
  Copyright (c) 2022, xxf098. See **LICENSE-rust-sqlparse** (BSD-3-Clause).
- Python sqlparse at `2f40da99b50d81135aecf96f6b08fcfa338a96de` (0.6.0),
  the corresponding `tests/test_*.py`, fixtures, lexer token outputs and statement
  splitter behavior. Copyright (c) 2016, Andi Albrecht; source modules credit
  the sqlparse authors and contributors. See **LICENSE-python-sqlparse**
  (BSD-3-Clause). Exact immutable URLs and original test hashes are retained in
  `evidence/original-validation.json`.
- fast-sqlparse at `05415dd36aace218b6d24630c6469686cd538d48` supplies
  verification inputs and frozen corpus at reproduction time; its acquired
  Python source/fixtures have their own pinned provenance and BSD notices.

`src/bin/splitter_probe.rs` adapts canonical token names to upstream enums and
includes `src/engine/splitter.rs` **unchanged from the caller's upstream clone**
at build time. That implementation is not vendored here. Its compiled inclusion
and the port-derived test witnesses require the Rust notice; the demonstrated
Python ancestry is additionally acknowledged with the Python notice. The
adapters do not purport to be independently authored upstream splitter code.

The full upstream library is neither copied into this bundle nor relicensed.
Both BSD notices must accompany redistribution of the relevant evidence/adapted
material or the compiled probe. Dependencies' own licenses remain applicable;
this research bundle does not redistribute dependency sources or binaries.

`evidence/provenance.json` inventories original source hashes and transformations.
Validation and summary helpers were adapted into offline, explicit-path forms;
the old machine-specific network/report/tail helpers are represented by the
retained provenance and commands rather than offered as runnable legacy scripts.
