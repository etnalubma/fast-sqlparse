# Maintenance policy

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Maintenance is best effort for the advertised, accepted successor Python API and
CLI: splitting, parsing, formatting, token objects, supported extension behavior,
and the native and Python-owned execution routes. The
[successor specification](docs/sqlparse-successor-spec.md#required-deliverables)
defines the behavior contract; [S15](docs/successor-s15-acceptance.md) records the
accepted initial release scope of Linux x86-64 with standard CPython 3.10–3.14.
That finite acceptance is not a claim of universal compatibility or support for
other platforms/interpreters. The historical platform table below is evidence for
the 0.6.1 migration checkpoint, not the current support matrix.

## Supported surface and ownership

The supported public surface is the advertised successor API and CLI described in
the [README](README.md#available-operations) and successor specification, subject
to their documented compatibility boundaries. The pinned behavioral reference is
sqlparse 0.6.1; upstream and successor token objects are not interchangeable.
Ordinary UTF-8 strings under the default lexer execute natively for eligible
operations; supported inputs/configurations outside each native boundary use the
Python-owned implementation. A missing-extension source-checkout route cannot
establish native acceptance. macOS, Windows, PyPy and free-threaded CPython are not
part of the accepted initial release platform scope.

The maintainer owns investigation of confirmed defects in the supported public
surface on **both** native and Python-owned routes. Confirmed supported-scope
defects are retained as reproducible regressions. Behavioral corrections that
diverge from the reference require an explicit compatibility decision. Pathological
resource use is investigated without adding silent default SQL rejection rules.

`split()` currently has no input-size or work budget and can amplify memory use on
token-dense input; see [issue #106](docs/evidence-access.md#historical-development-records).
Services processing untrusted SQL should enforce an input-size limit before calling
`split()` and consider their concurrency and memory limits. Peak memory and runtime
impact have not been measured for this case.

Maintenance is best effort, with no guaranteed response or fix deadlines.

## Boundaries

Native acceleration covers only the documented eligibility boundaries; Python
execution for a supported operation is still supported behavior. Concurrent lexer
mutation, arbitrary monkeypatching, and direct replacement of private lexer
attributes are outside the guarantee. The native split call retains the GIL.
Unsupported or deferred upstream surfaces remain identified in the
[successor specification](docs/sqlparse-successor-spec.md); this policy does not
extend support to them. Upstream's maintenance status does not imply that every
sqlparse API is provided here.

The initial supported release is **0.2.0rc1** on Linux x86-64 / standard CPython
3.10–3.14. A prerelease is subject to the same best-effort investigation policy,
but may change before a stable release. Later versions and platforms are supported
only as stated by their release documentation and demonstrated evidence.

## Report a bug

For non-sensitive bugs, open a
[GitHub issue](https://github.com/etnalubma/fast-sqlparse/issues/new). Include:

- A minimal SQL/input example and exact call/options; remove confidential data.
- Expected and actual complete ordered outputs, or exception type/message.
- fast-sqlparse/sqlparse, Python, OS and architecture versions, and installation
  method. Include lexer customization and its restoration steps if relevant.
- For resource defects, input-generation steps, sizes, timing/RSS observations,
  and whether a crash occurred. Maintainers will investigate the actual route.

Do not put secrets, personal data, or exploitable vulnerability details in a public
issue. Use the private reporting route in [SECURITY.md](SECURITY.md) for security
concerns. A [bug-report template](.github/ISSUE_TEMPLATE/bug_report.yml) prompts for
the information needed to reproduce ordinary defects.

## Evidence, platforms and limitations

The [0.6.1 migration report](docs/sqlparse-0.6.1-migration.md) records local
CPython 3.12.14 / Linux x86-64 release-extension comparisons, resource checks and
clean-wheel installation. macOS, Windows and other Python versions have **not**
been revalidated against 0.6.1 in this checkpoint. The configured CPython
3.10–3.14 Linux/macOS/Windows matrix is a test target, not a passing result.

| Platform / interpreter | Observed 0.6.1 status |
| --- | --- |
| Linux x86-64, CPython 3.12.14 | Rebuilt local gate, strict native/extended checks, resource diagnostics and clean release-wheel smoke passed |
| Linux, CPython 3.10/3.11/3.13/3.14 | Configured target; not revalidated by this migration checkpoint |
| macOS, CPython 3.10–3.14 | Configured target; not revalidated by this migration checkpoint |
| Windows, CPython 3.10–3.14 | Configured target; not revalidated by this migration checkpoint |

This table is limited to the 2026-11-04 migration checkpoint; it does not replace
the accepted Linux x86-64 / CPython 3.10–3.14 release evidence in S14/S15. See
[COMPATIBILITY.md](COMPATIBILITY.md) for observed native/fallback coverage and
[BENCHMARKS.md](BENCHMARKS.md) for version-labeled measurements. Finite checks do
not establish universal compatibility. Historical 0.6.0 timing results are not
0.6.1 performance evidence.

Changes and known release-readiness gaps are published in
[CHANGELOG.md](CHANGELOG.md) and the migration report.
