# Issue #52: formatting feasibility evidence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

This Phase 0 experiment measures **sqlparse 0.6.1 itself**, not a successor or a
native bridge. It supports the [Milestone 2 feasibility synthesis](sqlparse-successor-plan.md#exit-gate);
it does not decide the go/no-go or a production implementation. Raw observations,
per-run samples, source hashes, inputs, option dictionaries, output hashes and
failure witnesses are in [the fresh report (restricted)](evidence-access.md#historical-source-reports).
The subsequent [single-statement report (restricted)](evidence-access.md#historical-source-reports)
retains a fresh run of both workloads and adds sized single-statement trees. The
[current experiment](../benchmarks/formatting_feasibility.py) generates all inputs;
the [original harness snapshot](../benchmarks/formatting_feasibility_original.py)
matches the SHA-256 recorded in the first report.

## Reproduction and correctness

On Linux with `/proc` available, from the repository root:

```bash
uv sync --locked --no-install-project
uv run --locked --no-sync python -m benchmarks.formatting_feasibility --repeat 5 --output /tmp/issue-52-formatting-replay.json
```

Choose a nonexistent output path. The harness rejects a different sqlparse version
and an existing report. It first compares exact public `sqlparse.format` output
to an independently assembled upstream filter stack for every workload; the
two-statement output also must match literal golden strings in the harness. It
checks exception type names and messages for invalid keyword case, invalid margin,
and the unfinished `right_margin=20`, which raises `NotImplementedError` with an
empty message on this nonempty input. The raw report retains those inputs, options,
results and expectations. A preflight mismatch prevents measurements and retains
the full witness; measured child outputs are also hash-checked against preflight. These
are reference self-consistency checks, **not a successor differential**: the
assembled stack deliberately uses the same upstream filters and cannot independently
detect a shared upstream bug. No formatter exists in `fast_sqlparse` yet.
The current runner stops on a worker failure and writes the case, size, command,
exit status, captured stdout and stderr, and any preceding samples to the report.
Launch errors and timeouts also retain their exception and available output.

The deterministic UTF-8 template contains two statements, `café`, a string long
enough to truncate, an operator, and a line comment. It is repeated 1, 40 and
400 times (2, 80 and 800 statements; 108, 4,359 and 43,599 input bytes). The
lexical path combines keyword/identifier case and string truncation without tree
grouping. The grouped path combines keyword case, comment removal, operator
spacing, reindent and wrapping; the reference enables grouping and whitespace
stripping for these options. Outputs capture state across statements. Both paths
still create statement/token objects and render output; “lexical” does not mean
an allocation-free stream. The templates are synthetic repeated short statements,
not production query distributions or a complete option matrix. The additional
single-statement workload described below examines growing trees separately.

## Local measurements

Run on Linux x86-64, kernel 7.0.0-42, glibc 2.43, Intel Core i7-10875H,
CPython 3.12.14 and installed sqlparse 0.6.1. The report identifies checkout base
`b5707bde3b55fdea679f656288dd19c2d5ea0d9c`, the uncommitted harness by SHA-256,
and each installed reference Python source by SHA-256. No native extension is
used or built for these measurements. Five fresh interpreter processes per
case measure a single full public call after a small lexer warmup. Each timed call
includes validation, scanning, token/statement object construction, applicable
grouping, filters, and rendering; it does not include interpreter startup or input
generation. The min–max range is the observed sample range, not a confidence
interval. The shared machine was not isolated or CPU-pinned.

| Path | Statements | Median ms | Min–max ms | Baseline → peak RSS MiB range |
| --- | ---: | ---: | ---: | ---: |
| Lexical | 2 | 0.491 | 0.451–0.799 | 19.91–19.92 → 19.92–19.93 |
| Lexical | 80 | 15.860 | 14.309–17.168 | 19.90–19.99 → 20.08–20.17 |
| Lexical | 800 | 155.376 | 148.872–183.302 | 19.95–19.98 → 20.21–20.24 |
| Grouped | 2 | 2.427 | 2.055–2.702 | 19.85–19.94 → 19.98–20.07 |
| Grouped | 80 | 79.889 | 74.629–107.336 | 19.84–20.05 → 20.20–20.40 |
| Grouped | 800 | 649.378 | 620.017–727.401 | 19.93–19.98 → 20.50–20.54 |

Linux RSS uses `/proc/self/status` `VmHWM` after exec, including interpreter,
imports, warmup, input, output and the timed call; baseline is the lifetime high
water immediately before that call. High-water differences are not precise
allocation measurements and can hide allocation reuse. Grouping is per statement,
so this repeated-statement workload does not measure peak memory of a large tree. Other
platforms and allocators are unmeasured. The grouped and lexical options differ:
their time ratio cannot attribute the difference solely to grouping.

### Growing a single grouped statement

The second report uses the same host, reference version, grouped options and
five-process protocol. It also fingerprints both the revised harness and its
unchanged original helper. Each input is **one** `SELECT` with a growing list of
arithmetic expressions and aliases, followed by a `FROM` and `WHERE` clause.
The 2-column literal output and all exact public-vs-assembled stack results are
checked before timing. The 1,024-column case is deliberately not timed: both
reference paths raise `SQLParseError: Maximum number of tokens exceeded (10000).`
Its full input and failure witness are retained in the new report. This is one
wide-tree shape, not a measurement of deep nesting or arbitrary large queries.

| Columns | Input bytes | Median ms | Min–max ms | Baseline → peak RSS MiB range |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 77 | 1.614 | 1.526–2.039 | 20.11–20.17 → 20.24–20.31 |
| 128 | 3,287 | 37.353 | 36.183–54.578 | 20.11–20.17 → 20.64–20.72 |
| 512 | 14,039 | 161.253 | 148.412–171.444 | 20.14–20.22 → 21.78–21.85 |

At 128 columns, a separate perturbed cProfile run attributed exclusive function
time to `lexer.py` 6.0 ms, `grouping.py` 18.5 ms, `sql.py` 30.7 ms, filter modules
5.9 ms, the statement splitter 2.6 ms, and other functions/builtins 39.0 ms.
These categories do not measure full stage costs or isolate object allocation.
The recorded growth and grouping-limit failure apply only to this input shape;
the high-water RSS caveats and profiling limitations above still apply.

## Bottleneck observations and hypotheses

An additional single `cProfile` run per 80-statement workload records exclusive
Python-function time by source module, not a decomposition of uninstrumented
wall time. For lexical formatting it observed 9.8 ms in `lexer.py`, 4.6 ms in
`statement_splitter.py`, 3.4 ms in `sql.py`, 3.4 ms in filter modules, and
22.4 ms in other functions/builtins. For grouped formatting it observed 10.1 ms
in `lexer.py`, 35.4 ms in `grouping.py`, 57.5 ms in `sql.py`, 14.6 ms in filter
modules, 4.8 ms in the splitter, and 70.4 ms elsewhere. Profiling perturbs time;
`sql.py` includes object navigation and rendering, while builtins and functions
called by a category can be classified elsewhere. No exclusive allocation or
independent serialization measurement is available. Thus this is evidence of
substantial Python grouping/object work in this sampled grouped path, **not** a
precise stage budget or proof of a universal dominant bottleneck.

Scanning and per-token conversion are plausible bridge targets, but the reference
profile does not measure Rust scanning, boundary crossings, byte-to-character
conversion, or Rust-to-Python object allocation. Grouping passes and object/list
navigation are plausible grouped-workflow targets; statement filters, repeated
tree traversal and rendering are other plausible costs. Their independent costs,
especially on large/deep trees, require targeted experiments. No speedup is
inferred from splitter benchmarks, and no formatter acceleration is demonstrated.

## Questions for feasibility synthesis

1. Can the #51 token-preserving bridge provide exactly the token types, values,
   statement boundaries and Python-owned mutable objects required by these
   pipelines, with conversion and allocation included in end-to-end comparisons?
2. Should the first formatter slice use the owned Python pipeline unchanged as a
   correctness baseline before selecting any native optimization? How will
   custom lexer/filter state and multiple-statement behavior be tested?
3. Which grouping and object traversal operations dominate for large individual
   statements, nested SQL, diverse options and realistic applications, and can a
   proposed optimization preserve identity, mutations, parent links and errors?
4. What independent serializer/filter benchmarks and isolated memory/allocation
   measurements should complement cProfile before choosing targets? What timing
   protocol and realistic workload should determine operation-specific targets?
5. How will `right_margin`'s observable failure, validation order/coercion and
   any proposed future correction be tracked under the approved compatibility
   and explicit-divergence rules?

Issue #50's complete upstream inventory and #51's bridge investigation remain
separate inputs. This experiment alone cannot revise the overall effort estimate,
prove successor coverage, or recommend a full-build go/no-go.
