# Issue #18 platform and installed-package evidence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Workflow coverage

`.github/workflows/ci.yml` is configured for 3 operating systems × 5 CPython
versions (3.10, 3.11, 3.12, 3.13, and 3.14), or 15 combinations. Every matrix
job runs the Python suite after a native development build, builds a release
wheel, and checks it in a fresh virtual environment from a directory outside
the checkout. The installed-wheel smoke check requires native import, exact
public split output, actual native routing, exact canonical tokens, and
reference routing for a stream input and supported custom keyword
configuration. It also verifies native routing resumes after restoring the
default lexer. The lint job runs the generated keyword-table drift check.

No GitHub Actions results were available during this worker run. Therefore zero
of the 15 remote combinations are recorded as observed; this configuration is
not evidence that the matrix passed.

## Local results

Observed locally on Linux x86_64, CPython 3.12.14, Rust 1.99.1, uv 0.12.5,
sqlparse 0.6.0, and maturin 1.16.0:

| Check | Result |
| --- | --- |
| `uv run --locked --no-sync ruff check .` | Passed |
| `cargo fmt --check` | Passed |
| `cargo clippy --locked --all-targets --all-features -- -D warnings` | Passed |
| `cargo test --locked` | Passed; 0 unit tests and 0 doc tests are defined |
| `python3 scripts/generate_keyword_tables.py --check` | Passed; generated table current for sqlparse 0.6.0; also configured in CI |
| `uv run --locked --no-sync pytest` after `maturin develop` | 609 passed, 0 failed, 0 skipped (133.82 s) |
| `uv run --locked --no-sync maturin build --locked --release --out /path/to/work/issue18-wheel` | Passed |
| Clean-environment installed-wheel smoke check | Passed from `/path/to/work/issue18-smoke`; native public splitting/tokens, stream fallback, custom-keyword reference fallback, and native routing after restoration verified |

The built artifact was
`fast_sqlparse-0.1.0-cp312-cp312-manylinux_2_34_x86_64.whl`, SHA-256
`2829ac358aa340e45e835210527c3c1fd4b186fa9e88eb9dfb0a241cbb35dda8`.
It includes the project's `LICENSE-sqlparse` during the maturin build; runtime
reference dependency was installed pinned to `sqlparse==0.6.0`. Artifact source
was the local issue-18 branch checkout at source revision `4e48de7`; it was not
published. Rust crate versions are pinned in `Cargo.lock`, Python dependencies
in `uv.lock`, and the build used the pinned Rust toolchain and uv versions above.

This run establishes one local Linux/CPython 3.12 build/install observation only.
macOS, Windows, and CPython 3.10, 3.11, 3.13, and 3.14 remain unobserved here.
