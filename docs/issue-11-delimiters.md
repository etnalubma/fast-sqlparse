# Issue #11 delimiter evidence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Reference: `sqlparse==0.6.0`, the locked dependency and vendored upstream lexer.
The focused deterministic cases are in `tests/test_delimiters.py` and compare
complete canonical token-type/value sequences, including malformed inputs.
Public split checks compare complete outputs under both stripping modes and
assert the per-call backend separately: supported plain/quoted input cases
route natively, while comment/procedural-marker cases still guarded by the
splitter remain explicitly reference-routed.

## Review fixes and current coverage

The review of `e43ff6e` found native public split regressions for
`SELECT ()[a;b]; SELECT 2;` and `SELECT $K$a;b$K$; SELECT 2;`, incorrect quote
boundaries for `"a""b"`, `'a''`, `` `a`` ``, `´a´´`, and `'\'`, and repeated
failed quote/bracket suffix searches. Every minimized mismatch is retained in
the focused suite. Both public regressions now match under both stripping
modes with actual native routing.

`src/delimiters.rs` owns candidate indexes and reference delimiter semantics
behind `Delimiters::new(sql, characters)` and `recognize(start)`. It borrows
the input and dollar-tag keys; callers cannot accidentally resolve an index
against a different string or character configuration. Recognition resolves
only at positions reached by the scanner, preserving the reference lexer's
delimited-span precedence over `SQL_REGEX`.

Rule correspondence to the pinned `keywords.py`:

- `find_delimited_spans`: dollar tags use the running Python initial/word
  classes; closing tags match case-sensitively, include overlapping candidates,
  and must start after the entire opener. Comments/hints likewise require a
  closer after their respective two-/three-character openers.
- `SQL_REGEX` backtick/acute/single/double quote rules: backwards dynamic
  evaluation preserves preferred doubled/escaped alternatives and the earlier
  successful closing quote when continuation fails. Each quote family visits
  the input once, with two rolling suffix states; only quote positions retain
  results. Index sorting/lookups are O(q log q), not repeated suffix scanning.
- Bracket-name rule: the next bracket must close a nonempty name, and preceding
  word characters, `]`, and `)` forbid recognition. Indexed bracket positions
  avoid searches through the remainder for each failed opener.
- Failed dollar/comment candidates fall through to ordinary ordered rules,
  including placeholders, operators, and errors. There is no independent
  dollar-opener heuristic in placeholder recognition.

Current focused denominators (comparisons, including repeated inputs):

| Exact native token comparisons | Count |
| --- | ---: |
| Curated, including all minimized review mismatches | 23 |
| Original generated cases, seed 11011 | 256 |
| Repeated failed comment/unique-dollar openers | 8 |
| Supported split inputs, each checked in both stripping modes | 16 |
| Exhaustive short quote bodies, four quote families, widths 0–6 | 4,372 |
| Mixed generated delimiter cases, seeds 11012 and 11013 | 1,024 |
| Every reference-accepted dollar-tag initial on CPython 3.12.14 | 115 |
| Upstream-derived cases, each checked in both stripping modes | 44 |
| Hash-comment/hint split regressions, both stripping modes | 4 |
| Six comment openers × four line endings × two gaps × following statement/no statement × two stripping modes | 192 |
| Non-comment hash forms, both stripping modes | 8 |
| **Total** | **6,062** |

All 6,062 exact-token comparisons pass. Public splitting has **272 native**
equality-and-routing comparisons and **232 reference** equality-and-routing
comparisons, all passing. The 22 upstream-derived inputs are explicitly
attributed in the test file; they compare the native tokenizer rather than
merely running upstream tests against the reference. Existing raw-content
guards intentionally route some dollar lookalikes and all comment/procedural
cases to the reference. These are bounded denominators, not universal claims.

Two isolated subprocess checks enforce a generous 20-second deadline for
256,000 unmatched brackets and 64,000 repeated backslash/quote pairs. They
check native completion/reconstruction; exact parity is independently checked
by the curated and exhaustive token comparisons.

## Initial failed-opener scaling observations (before review fixes)

Initial local observations for the later dedicated scaling assessment, not a
performance acceptance claim. Each measurement is the median of five calls to
`fast_sqlparse._tokenize_native`; the tested input was either `"/*" * n` with no
closer or concatenated unique dollar tags (`"".join(f"$tag{i:06d}$" for i in
range(n))`) with no matching closer. The native/reference exact-token
comparisons for these shapes are retained in the parametrized test at counts
1, 16, 256, and 4096.

Environment: Linux x86_64, CPython 3.12.14, rustc 1.99.1, debug extension built
by `maturin develop`, source base `eef1dc9`. The shared development host is not
identified hardware, so these are diagnostic shape observations only.

| Failed opener family | n | median seconds |
| --- | ---: | ---: |
| `/*` | 250 | 0.000288 |
| `/*` | 500 | 0.000424 |
| `/*` | 1,000 | 0.000741 |
| `/*` | 2,000 | 0.001423 |
| unique `$tagNNNNNN$` | 250 | 0.001168 |
| unique `$tagNNNNNN$` | 500 | 0.002219 |
| unique `$tagNNNNNN$` | 1,000 | 0.004434 |
| unique `$tagNNNNNN$` | 2,000 | 0.008888 |

Commands used:

```sh
uv run maturin develop
uv run pytest tests/test_delimiters.py -q
uv run python -c 'import statistics,time,fast_sqlparse; print("kind,n,seconds");
for kind in ("comment","dollar"):
 for n in (250,500,1000,2000):
  s=("/*"*n) if kind=="comment" else "".join(f"$tag{i:06d}$" for i in range(n)); samples=[]
  for _ in range(5):
   t=time.perf_counter(); fast_sqlparse._tokenize_native(s); samples.append(time.perf_counter()-t)
  print(f"{kind},{n},{statistics.median(samples):.6f}")'
```

The quoted/comment-marker splitter exclusions remain active; exact native token
evidence does not count fallback split results as native.

## Failed-opener observations after review fixes

Same Python/Rust/OS and debug profile as above, now based on `e43ff6e` plus
the review fixes. Five-call medians include complete canonical token-list
materialization. Measurements were taken on the shared development host;
there was no exclusive timing slot. They are reproducible diagnostic shape
observations, not controlled speedup or platform acceptance evidence.

| Family | Repetitions | Median seconds |
| --- | ---: | ---: |
| `[` | 40,000 | 0.073930 |
| `[` | 80,000 | 0.125231 |
| `[` | 160,000 | 0.266719 |
| backslash + single quote | 1,000 | 0.000368 |
| backslash + single quote | 2,000 | 0.000649 |
| backslash + single quote | 4,000 | 0.001098 |
| `/*` | 4,000 | 0.003355 |
| `/*` | 8,000 | 0.006821 |
| `/*` | 16,000 | 0.013847 |
| unique `$tagNNNNNN$` | 4,000 | 0.025012 |
| unique `$tagNNNNNN$` | 8,000 | 0.049876 |
| unique `$tagNNNNNN$` | 16,000 | 0.104285 |

```sh
uv run python -c 'import statistics,time,fast_sqlparse; print("kind,n,seconds");
for kind,sizes in (("bracket",(40000,80000,160000)),("quote",(1000,2000,4000)),("comment",(4000,8000,16000)),("dollar",(4000,8000,16000))):
 for n in sizes:
  s={"bracket":lambda:"["*n,"quote":lambda:(chr(92)+chr(39))*n,"comment":lambda:"/*"*n,"dollar":lambda:"".join(f"$tag{i:06d}$" for i in range(n))}[kind](); samples=[]
  for _ in range(5):
   t=time.perf_counter(); fast_sqlparse._tokenize_native(s); samples.append(time.perf_counter()-t)
  print(f"{kind},{n},{statistics.median(samples):.6f}")'
```

## Verification of initial review fixes (before master integration)

- `uv run maturin develop --locked`: native debug extension built/installed.
- `uv run pytest -q`: **234 passed**, including **107 focused delimiter tests**.
- `uv run ruff check .`, `cargo fmt --check`,
  `cargo clippy --locked --all-targets --all-features -- -D warnings`: passed.
- `cargo test --locked`: passed (zero Rust unit/doctests; differential tests
  exercise the native extension through the accepted Python seams).
- `uv run python scripts/generate_keyword_tables.py --check` and
  `uv run python -m benchmarks.upstream check`: passed.
- `uv run python -m benchmarks.acceptance check`: all **12 frozen inputs**,
  reference outputs, and pinned sources verified unchanged.
- `uv run maturin build --locked --release --out /path/to/work/issue11-review-fixes-dist`:
  CPython 3.12 Linux wheel built. Installed with `uv pip install --python
  /path/to/work/issue11-review-fixes-venv/bin/python` in a fresh virtualenv;
  both public regression inputs matched exact tokens and public results in
  both stripping modes, with actual native routing.

No cross-platform, full milestone, or 3× acceptance claim follows from these
local checks. The 12-case acceptance workload is unchanged.

## Master integration and hash-comment routing fix

Merged `origin/master` at `1a80ac2` in merge commit `ec80112`, retaining
issue #12's contextual/compound/Unicode recognition and runtime Python
whitespace handling alongside issue #11's indexed delimiter recognizer.
The merged suite passed 288 tests before adding the routing fix.

A second review found `SELECT 1;\n# c` and `SELECT 1; # +h` had exact native
tokens but incorrect native public splitting. Hash comments were recognized
by the Rust lexer but missing from Python's conservative routing guard.
`_native_split_supported` now excludes `# `, the reference's exact hash-comment
opener (ASCII space), alongside `--` and `/*`. This also covers `# +` hints.
As with the other raw-content guards, this conservatively excludes markers
inside quoted text too; token-aware routing remains later splitter work.
Non-comment hashes such as `#tmp`, `#x`, `#`, and `#\tfoo` retain native routing.

The minimized public failures were reproduced before the fix (four failing
tests across the two stripping modes). The added 192-case comment-opener
matrix explicitly checks native token equality and reference public routing
for `--`, `--+`, `# `, `# +`, `/*`, and `/*+`, including EOF/LF/CR/CRLF,
same-line/next-line attachment, and presence/absence of a following statement.
These checks keep fallback results distinct from native token evidence.

Post-merge verification (CPython 3.12.14, Linux x86_64, rustc 1.99.1):

- `uv run maturin develop --locked`: extension built and installed.
- `uv run pytest -q`: **492 passed**, including **311 delimiter tests**.
- `uv run ruff check .`, `cargo fmt --check`, and
  `cargo clippy --locked --all-targets --all-features -- -D warnings`: passed.
- `cargo test --locked`: passed (zero Rust unit/doctests).
- `uv run python scripts/generate_keyword_tables.py --check`,
  `uv run python -m benchmarks.upstream check`, and
  `uv run python -m benchmarks.acceptance check`: passed; all 12 frozen
  acceptance inputs and exact reference outputs remain unchanged.
- `uv run maturin build --locked --release --out /path/to/work/issue11-hash-guard-dist`:
  release wheel built and installed into fresh virtualenv
  `/path/to/work/issue11-hash-guard-venv`. Both minimized hash-comment inputs
  matched reference tokens/results with reference public routing under both
  stripping modes; `SELECT #tmp;` matched and retained native routing.
