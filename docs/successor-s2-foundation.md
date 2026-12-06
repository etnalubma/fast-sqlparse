# Milestone 2 S2 owned foundation

The S2 foundation adopts `fast_sqlparse.tokens`, `exceptions`, `sql`, and
`utils` from the retained sqlparse 0.6.1 source. Their source headers retain
the upstream copyright and BSD-3-Clause notice; `LICENSE-sqlparse` and the
retained upstream `AUTHORS` and `LICENSE` provide attribution. The
[source-adoption manifest](../benchmarks/successor-reference-0.6.1/source-adoption.json)
records the upstream and owned hashes and local changes. The verifier checks
those hashes and rejects mapped runtime files omitted from the owned list. The
pre-existing split wrapper is exempt because it is not an adopted source copy.
`scripts/adopt_s2_sources.py` is the one-time, non-overwriting
seed operation, not a generator that replaces maintained files.

These modules create their own token and class families. Canonical token types
are tuples, so equality across families does not establish shared identity.
The existing `split()` continues to use upstream lexer configuration and its
existing native/reference routes. The presence of tree classes does not deliver
public parsing, grouping, configurable owned tokenization, formatting, or
runtime independence; those are later slices.

## Evidence and reproduction

Local run: Linux x86-64, CPython 3.12.14, pinned sqlparse 0.6.1. Prepare the
checkout with `uv sync --locked --no-install-project`, then rebuild the extension
and check the foundations:

```bash
python3 scripts/dev.py native-test tests/test_successor_foundation.py -q
uv run --locked --no-sync pytest tests/test_successor_foundation.py tests/test_successor_tests.py -q
uv run --locked --no-sync python -m benchmarks.successor_tests check
```

The direct tests assert actual `fast_sqlparse` module/class origins, separate
reference identities, aliases and cached dynamic descendants, and compare
independently constructed trees and tokens against the oracle. They cover
constructor caches, mutation and parent/identity relationships, navigation,
grouping/extension/insertion, normal `NameAliasMixin` use, pretty-printing and
all approved utility helpers, including exception paths. They do not depend on
reference token tuple equality to prove family identity.

Run the applicable adapted upstream cases using the separate S1 copy:

```bash
uv run --locked --no-sync pytest -q benchmarks/successor-reference-0.6.1/adapted/tests/test_utils.py benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_token_str benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_token_repr benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_token_flatten benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_tokenlist_token_matching benchmarks/successor-reference-0.6.1/adapted/tests/test_regressions.py::test_issue212_py2unicode
```

**21 collected and passed**: 16 utility parameterizations, four token/tree
cases and one Unicode tree regression. Their adapted imports target the owned
modules; `tests/test_successor_foundation.py` independently asserts their
origins. The S1 ledger identifies 61 S2-associated nodes. The remaining 40
are the `test_issue78` name/alias regression parameterizations, which construct
their trees through `parse()` and are deferred until that later API exists;
S2 tests the same name/alias seam with manually constructed owned trees. The
479 other baseline nodes have no S2 assignment. No upstream assertions or
marks were changed; this subset includes no xfail or xpass cases. The full
540-node ledger remains S1 reconciliation, not a claim of 540 successor runs.
Installed-origin guards and their negative control are S4 work.

This is bounded local evidence, not a platform matrix, full-successor claim,
or a new performance measurement.
