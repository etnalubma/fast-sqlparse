# Milestone 2 S9 owned split fallback

S9 adds the private `fast_sqlparse._split_owned()` seam. It executes the
successor-owned lexer, `FilterStack`, `StatementSplitter`, `Statement`/`Token`
objects, trailing-semicolon filter, and recursion-error translation. It does
not call the upstream splitter. The helper remains private and is not selected
by public `split()`; public fallback continues observing upstream lexer state
until the separately gated S10 transition.

## Differential coverage

On Linux x86-64 / CPython 3.12.14 with the pinned sqlparse 0.6.1 oracle, the
focused suite compares independent fresh inputs and exact return/error
outcomes for:

- text, bytes with default and explicit decodings, invalid bytes and encoding
  names, unsupported objects, lone surrogates and embedded NUL;
- text streams positioned after a prefix and byte streams, including resulting
  stream positions;
- both boolean semicolon-strip modes and side-effectful truthiness, including
  evaluation count and evaluation before stream reading;
- separately mutated owned and oracle `BEGIN` keyword maps, with restoration;
- recursion-error translation to owned `SQLParseError` with the original error
  as its cause.

The chain test checks the defining modules of the owned lexer, engine classes,
statement/token classes, and exception. A private-path negative control makes
the reference-split entry point fail if called. Public-dispatch checks verify
that a missing extension, an ordinary native `Exception`, and an unsupported
`None` native result still route to the reference fallback. The existing
`test_native_panic_exception_is_not_swallowed` remains unchanged: this work does
not broaden the Rust-panic guarantee. No differential mismatches were observed.

## Local evidence and reproduction

```bash
uv sync --locked --no-install-project
python3 scripts/dev.py native-test \
  tests/test_successor_split_fallback.py tests/test_split.py \
  tests/test_successor_engine.py -q
python3 scripts/dev.py check
git diff --check
```

The focused rebuilt-checkout command passed **188 tests**. The full code gate
passed with **17 Rust tests**, **753 Python tests**, generated-keyword-table
verification, and strict frozen native acceptance (**12/12 exact results and
native routes; zero mismatches or fallbacks**). These local results establish
the private helper and retained public behavior on this interpreter. They do
not establish the S10 public split transition, a supported-version matrix,
runtime independence of the whole package, or performance acceptance.
