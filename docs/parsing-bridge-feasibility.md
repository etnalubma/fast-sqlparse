# Milestone 2 parsing bridge feasibility — issue #51

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Recommendation

**Conditional go for further investigation, no-go for shipping this bridge as
the successor parse implementation.** A native token stream can feed Python
statement segmentation and grouping on the sampled inputs, and the measured
end-to-end paths are promising enough to retain as an option. The experiment
reuses the reference object model and grouping, however, has important input and
customization mismatches, materializes the entire stream, and does not establish
the compatibility or performance of future owned classes. Build the Python-owned
foundation and compatible input/custom-lexer routes first; assess a production
bridge against them and the full applicable suite before selecting an interface.
This is an input to issue #54, not the Milestone 2 go/no-go decision.

## Routes and reproducibility

`benchmarks/parsing_bridge.py` compares `sqlparse.parse()` (the reference
Python lexer, splitter, objects and grouping) with a prototype calling
`fast_sqlparse._tokenize_native()` followed by sqlparse's Python
`StatementSplitter` and grouping. The latter consumes canonical `(type, value)`
pairs and creates Python `Token` objects once as it segments; it does not call
`split()` and retokenize. It is an experimental reference-backed stand-in, not
an owned `fast_sqlparse` tree or public parsing API. The native route calls the
extension directly through the private diagnostic tokenizer; there is no fallback.
The Python baseline streams lexical tokens, whereas the prototype materializes
them, a real difference in this specific comparison.

```bash
uv sync --locked --no-install-project
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.parsing_bridge --repeats 9 --memory-repeats 3 --output /tmp/bridge-issue-51.json
```

Use a new output filename; the driver refuses overwriting. It verifies the
checkout's wrapper and extension, compares exact native lexical pairs, complete
recursive class/type/value trees, statement strings, links, selected navigation,
identity and mutation observations before timing each case. It retains both full
token streams and recursive trees and records the first differing path and values.
Both successful and exceptional route outcomes are recorded; matching exceptions
are not timed, and mismatches are not timed and produce a nonzero exit after the
report is written. A separate direct call verifies the
extension's surrogate error. Every native case calls the diagnostic tokenizer;
there is no routing inferred from matching output. The two workers run in fresh
processes, one per route and workload. The report includes individual samples,
workload hashes, statements, observations, paths, extension hash, and metadata.
The [retained local runs](../benchmarks/issue-51/) used successive harness
revisions. Run 5 supplied the historical timing table below; run 6 differed only
by a line-wrap lint fix. The post-review
[`bridge-review-fixes-v3.json` (restricted)](evidence-access.md#historical-source-reports)
fingerprints the current harness, Rust sources, wrapper and lockfiles and adds
full structural records and the larger memory experiment. The v2 run below used
the same harness apart from a line-wrap-only lint fix. The earlier runs are
retained as observations; their intermediate harness revisions were not separately
saved. The memory-only `resource` import is deferred, so correctness tests can
collect on Windows; process RSS is skipped there.

## Compatibility observations and witnesses

On seven deterministic inputs — 31-byte short, 1,705-byte / 905-token single
statement, 4,320-byte / 120-statement script, Unicode, multistatement/comment,
malformed, and procedural/dollar-quoted inputs — all seven native token streams,
statement strings, recursive tree descriptions and selected observations matched
the reference. Every pre-grouping leaf was retained by identity through grouping;
the checked parent links, first-token offset identity, navigation, direct child
list append, leaf-value mutation and restoration also matched. This is finite,
reference-class evidence, not independent validation of an owned implementation.
The script records full observations; it does not exercise all navigation,
mutation sequences, resource limits, streaming timing, or custom filters.

Splitting and reparsing is observably different. For
`SELECT 1;  SELECT 2;`, `sqlparse.parse()` returns statement strings
`['SELECT 1;  ', 'SELECT 2;']`, whereas `sqlparse.split()` followed by parse
returns `['SELECT 1;', 'SELECT 2;']`. Statement-edge whitespace is lost. Five
of the seven sampled cases exhibit a split/reparse statement difference.

The prototype intentionally has no compatibility fallback. Concrete witnesses:

| Input/configuration | Reference | Experimental bridge |
| --- | --- | --- |
| `"SELECT '\ud800';"` | returns the statement | diagnostic raises `RuntimeError`; direct PyO3 `&str` extraction raises `UnicodeEncodeError` |
| `b'SELECT \xff;'` | decodes to `SELECT ÿ;` with default decoding | `RuntimeError` |
| the same bytes with `encoding='utf-8'` | `UnicodeDecodeError` | `TypeError`: the prototype has no encoding parameter |
| UTF-8 bytes or `io.StringIO('SELECT 1;')` | returns a statement | `RuntimeError` |
| integer `42` | `TypeError: Expected text or file-like object, got <class 'int'>` | `RuntimeError` |
| default lexer with `add_keywords({'BRIDGEWITNESS': T.Keyword})` | classifies `bridgewitness` as `Token.Keyword` | `RuntimeError`, rather than applying that configuration |

The experiment restores the default lexer after the customization probe. It
does not comprehensively evaluate encodings or custom regex and filter
pipelines; a successor must preserve their semantics and errors, including
iterator timing, rather than adopting these prototype failures.

Rust scanning borrows the UTF-8 source during the call and records byte offsets.
Its existing PyO3 tokenizer copies each kind and `sql[start..end]` into owned
strings before returning; Python receives new text and tuple objects, then maps
kind names to canonical reference token types. Statement objects retain Python
strings, not borrowed Rust source spans. Lone surrogates cannot cross `&str`;
bytes and streams need reference-compatible decoding and input handling before
any native route. The Unicode case includes multibyte characters and a combining
mark: exact token values, reconstructed source and tree matched, providing a
bounded check of UTF-8 slicing, not a proof that all byte boundaries are correct.
An alternative span-based interface would need explicit source lifetime and
byte-to-character boundary design; this experiment does not implement one.

## Measurements

Local run 5: Linux x86-64, Intel i7-10875H, CPython 3.12.14, sqlparse 0.6.1,
Rust 1.99.1, revision `b5707bde3b55fdea679f656288dd19c2d5ea0d9c` plus the
uncommitted experiment; release extension SHA-256
`ecc48957f44fdc901d37f41ca5b102b56a8c1a330e4027af10c5e02aa302a35e`.
The checkout paths and remaining platform details are in the raw report.
Nine sequential warm in-process calls per route/case use `perf_counter_ns`, with
GC before each sample. Each route/case has one timing process; processes are
not interleaved or CPU-isolated. These are exploratory measurements, not pyperf
acceptance or statistically established speedups.

| Case | End-to-end Python / bridge median ms | Python / bridge lexical materialization median ms | Python / bridge peak traced Python bytes |
| --- | ---: | ---: | ---: |
| short | 0.488 / 0.397 | 0.108 / 0.054 | 11,916 / 16,600 |
| large | 18.173 / 13.251 | 5.281 / 0.601 | 192,474 / 304,030 |
| large multi | 65.436 / 42.529 | 11.670 / 1.438 | 531,824 / 800,728 |
| Unicode | 0.498 / 0.419 | 0.132 / 0.083 | 12,107 / 16,963 |
| multi | 0.652 / 0.526 | 0.133 / 0.057 | 14,332 / 19,696 |
| malformed | 0.454 / 0.351 | 0.124 / 0.057 | 11,164 / 15,286 |
| difficult | 0.753 / 0.610 | 0.173 / 0.070 | 16,305 / 21,654 |

For the large case, standalone allocation of `Token` objects from already
materialized pairs took 0.662 / 0.633 ms, and segmentation plus object creation
and grouping took 12.713 / 12.609 ms. Direct native scanning plus raw PyO3
string-pair conversion took 0.409 ms, while the guarded canonical diagnostic
tokenizer took 0.601 ms. These are separate runs, not additive time attribution;
raw scanning and conversion are not independently isolated. Full-call sample
ranges for that case were 17.905–23.341 ms Python and 13.116–13.456 ms bridge.
Run 2's multi-statement medians actually favored Python (0.653 vs 0.776 ms),
illustrating noise and the danger of generalizing from a single run. No universal
speedup is claimed.

`tracemalloc` reports a separate, traced full call and excludes native allocator
memory; live traced block counts are also in JSON but are not total allocation
counts. In the earlier small workloads, process high-water RSS baselines were not
exceeded, so those samples could not resolve a per-route difference.

The post-review v2 run adds a separate 180,000-byte deterministic workload of 5,000
statements / 100,000 tokens and three fresh Linux processes per route. Each worker
warms both lexers, records its process high-water baseline, parses the complete
input, records peak RSS while retaining the returned objects, and only then hashes
its token stream and ordered recursive trees. All six hashes and counts agree
across routes. The memory samples are retained even if a hash mismatch is found,
but are marked unverified and the command exits nonzero. Python peak RSS was
41.81, 41.98 and 41.92 MiB; bridge peaks were 56.47, 56.54 and 56.46 MiB. Each
reported baseline was 36.70 MiB. These are process lifetime peaks including
imports and native allocations, not precise per-call allocation counts; Linux can
inherit the parent high-water mark across exec. Workers are launched before the
parent materializes the detailed comparison trees to limit that contamination.
The result demonstrates a higher peak for this bridge and workload, not a general
memory ratio or independent attribution to a specific allocation.

Controlled multi-process timing is still required before a broad speed conclusion.
Phase measurements, trace overhead, the reference classes shared by both routes,
and the native diagnostic's extra configuration/surrogate checks all limit
extrapolation to a future bridge.
