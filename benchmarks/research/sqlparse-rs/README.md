# Retained sqlparse-rs reuse-audit evidence

This is the compact, reproducible evidence bundle for
[`docs/sqlparse-rs-reuse-audit.md`](../../../docs/sqlparse-rs-reuse-audit.md),
dated 2026-11-02. It preserves the completed **0.6.0** investigation. This is an
opt-in research workflow, separate from routine CI and native acceptance.

## Contents and identities

| Component | Pin |
| --- | --- |
| `xxf098/sqlparse` (Rust package `sqlparse` 0.3.3) | `d0f12f2b4f72db1ad830d80c8508dffa9d5ad763` |
| `etnalubma/fast-sqlparse` baseline | `05415dd36aace218b6d24630c6469686cd538d48` |
| Python oracle | `sqlparse==0.6.0`, source `2f40da99b50d81135aecf96f6b08fcfa338a96de` |

- `audit.py`: original comparison/extraction logic, 224 verification inputs,
  35 source-derived edges, 288 distinct extracted Rust-test literals; both modes.
- `src/main.rs`: fresh-parser token/split JSON adapter, plus deliberate same-parser
  sequences. Panics are caught; the upstream scanner runs twice per ordinary row.
- `src/bin/splitter_probe.rs`, `splitter_probe.py`: feed exact Python tokens into
  the unchanged upstream splitter, with fresh state per row. Explicit enum mapping;
  KeywordDCL maps to generic Keyword for transition testing only.
- `frozen.py`: selected or all 12 frozen batch checks with a 15-second upstream
  process timeout. Incremental JSONL keeps completed rows if interrupted.
- `configure.py`, `Cargo.toml.in`, `Cargo.lock`: generate a standalone manifest
  and adapter copies in an explicitly named new directory. JSON-escaped absolute
  paths handle spaces, quotes and backslashes in TOML/Rust strings. No dependency
  path in the repository points to a machine-specific checkout.
- `validate_final.py`, `check_report.py`, `summarize_final.py`: offline validation
  and compact projections. The old procedural-tail helper is reproduced with
  `frozen.py --case procedural_1000 --case procedural_10000`.
- `evidence/summary.json`: headline comparisons, per-file/global inventory and
  exact repeated-call sequences.
- `evidence/witnesses.json`: 10 selected edge rows and both native comment-gap
  Rust-test rows, including exact SQL, origins, both modes, full outputs and
  isolated-splitter results. These are original witnesses, not minimized ones.
- `evidence/frozen.json`: all 12 original compact frozen rows.
- `evidence/original-validation.json`, `evidence/provenance.json`: original
  fingerprints, Python source URLs/hashes, source transformations, and retained
  source hashes. Large raw result sets and binaries are intentionally omitted.

Read [NOTICE.md](NOTICE.md) and both `LICENSE-*` files for the Rust port and
original Python BSD notices. Upstream implementation is included from the
supplied clone at compile time, not vendored into this bundle.

## Explicit prerequisites

Use existing, trusted checkouts at the pins above, with no tracked modifications.
Use Python 3.10+ with the baseline's dependencies and a working local native
extension, plus Git and Cargo. The original run used CPython 3.12.14 and Rust
1.99.1 on Linux x86_64. Python scripts neither fetch dependencies nor build code.
The configure step only writes a manifest/source copies into the new directory
you specify; review the supplied upstream checkout before explicitly building it.

For a new environment, dependency installation and native compilation are explicit
preparation steps, run **from the pinned fast checkout**:

```bash
uv sync --locked
uv run --locked --no-sync maturin develop --release --locked
```

These commands may fetch dependencies and compile the baseline. They were not
needed for the smoke reproduction below, which reused its recorded extension.
A fresh build has a new artifact hash/profile; do not label it the original
recorded extension. Scripts print and save actual runtime paths, Python version,
source/extension hashes, and verify all 27 acquired reference file hashes.

## Reproduce the headline comparisons

Run from any directory. Set these variables to absolute, caller-chosen paths:

```bash
export BUNDLE="/absolute/path/to/fast-sqlparse/benchmarks/research/sqlparse-rs"
export FAST_ROOT="/absolute/path/to/pinned-fast-checkout"
export UPSTREAM_ROOT="/absolute/path/to/pinned-rust-sqlparse-checkout"
export PYTHON="$FAST_ROOT/.venv/bin/python"
# BUILD must not exist; its parent must already exist. Keep it outside the repo.
export BUILD="/absolute/path/to/new-audit-build"

"$PYTHON" "$BUNDLE/configure.py" --upstream-root "$UPSTREAM_ROOT" --build-dir "$BUILD"
cargo build --offline --locked --release --manifest-path "$BUILD/Cargo.toml"

"$PYTHON" "$BUNDLE/audit.py" \
  --fast-root "$FAST_ROOT" --upstream-root "$UPSTREAM_ROOT" \
  --bin-dir "$BUILD/target/release" --output "$BUILD/audit.json"

"$PYTHON" "$BUNDLE/splitter_probe.py" \
  --fast-root "$FAST_ROOT" --upstream-root "$UPSTREAM_ROOT" \
  --bin-dir "$BUILD/target/release" \
  --input "$BUILD/audit.json" --output "$BUILD/probe.json"

"$PYTHON" "$BUNDLE/validate_final.py" --audit "$BUILD/audit.json" --probe "$BUILD/probe.json"

"$PYTHON" "$BUNDLE/check_report.py" --report "$BUNDLE/../../../docs/sqlparse-rs-reuse-audit.md" \
  --fast-root "$FAST_ROOT" --upstream-root "$UPSTREAM_ROOT"
```

`cargo build --offline` needs the locked crates already cached. If they are not,
an explicit `cargo fetch --locked --manifest-path "$BUILD/Cargo.toml"` is the
network-enabled preparation step. No audit helper runs it automatically.
If using `CARGO_TARGET_DIR`, pass its actual `release` directory as `--bin-dir`.
On Windows pass the executable directory and adapt executable suffixes as needed;
the retained scripts/validation were exercised on Linux only.

Every reproduction output path must be new. Validation checks the compact
projection and exact retained witnesses, not full equality with the omitted raw
artifacts. Use `summarize_final.py --audit ... --probe ... --output-dir NEW_DIR`
to inspect the newly generated projection. `retain_evidence.py` is the one-time
exporter from original experiments: `--original-dir ORIGINAL --output-dir NEW_DIR`;
it checks the recorded original hashes and needs the original binaries as well.
It is unnecessary for normal reproduction.

Expected small-input results:

| Family | Inputs | Upstream token matches | Upstream split matches | Public split matches | Direct native matches | Isolated splitter matches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| verification | 224 | 137 | 297/448 | 448/448 | 426/448 | 417/448 |
| edges | 35 | 15 | 32/70 | 70/70 | 64/70 | 56/70 |
| Rust literals | 288 | 272 | 568/576 | 576/576 | 574/576 | 574/576 |

Baseline native tokens match all 547 rows. Row families can duplicate SQL strings.
Isolating the splitter still leaves **47 mismatches / 1,094 mode comparisons**.
The literal inventory has 302 occurrences, 288 globally distinct strings,
77 exact-existing and 211 exact-new strings. Exact-new is not new behavior or
authorship: extraction can include expected-value fragments and miss dynamic SQL.

## Frozen checks: opt in separately

A bounded smoke run covering an upstream success, panic and timeout:

```bash
"$PYTHON" "$BUNDLE/frozen.py" \
  --fast-root "$FAST_ROOT" --upstream-root "$UPSTREAM_ROOT" \
  --bin-dir "$BUILD/target/release" --output "$BUILD/frozen-smoke.jsonl" \
  --case simple_1000 --case unicode_1000 --case procedural_1000
"$PYTHON" "$BUNDLE/validate_final.py" \
  --audit "$BUILD/audit.json" --probe "$BUILD/probe.json" --frozen "$BUILD/frozen-smoke.jsonl"
```

For all 12 batches, run the same frozen command with a new output path and omit
the `--case` arguments. For the isolated historical tail checks, select the two
procedural IDs. Allow several minutes overall; 15 seconds bounds **only the
upstream subprocess per row**, not Python oracle/public/native work or the whole
invocation. Completed rows remain in JSONL; a `.provenance.json` sidecar is written
on successful completion. Re-run interrupted cases into a new file.

The original 12-row artifact records **4 equal, 2 panic, 6 timeout** upstream
batches. Public baseline outputs match 12/12, with 8 native and 4 reference routes.
The report's last full rerun was externally interrupted before end-of-run JSON;
its first ten stdout rows plus separate procedural-tail checks supported the saved
complete artifact. This bundle retains those original outcomes without claiming
that this retention pass freshly ran all 12 batches.

Timeouts are machine/load dependent, cover startup/JSON/tokenization/splitting,
and are not isolated splitter timings or evidence of speedup. Frozen comparison
validation intentionally reports a difference if the observed timeout outcome
changes. Public equality through fallback is not native acceptance: the original
diagnostic baseline had `native_acceptance: "failed"`, `gating: false`.

## Retention-pass verification

The retained scripts were executed from outside the repo using the existing
pinned clones and baseline Python environment. A fresh offline release build in
a build path containing spaces succeeded. All small-input summaries, inventory,
repeated-call sequences and selected full witnesses reproduced; all isolated
splitter summaries reproduced. The three frozen smoke rows matched exactly.
Actual imports were the pinned checkout's Python package/native `.so` and its
environment's sqlparse 0.6.0. Source hash `e655a27e…` and extension hash `4102cf00…`
matched the original artifact; original extension build profile remains unknown.

See the report for the historical upstream/baseline test runs. These are research
correctness comparisons, not controlled performance or memory measurements.
