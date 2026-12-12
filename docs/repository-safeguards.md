# Repository safeguards

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Publication-projection configuration boundary

This is a local publication preview. The historical settings and successful runs
below describe the retained private development repository. A replacement
repository does not inherit settings, runners, environments or hosted evidence;
configure and verify them there before public exposure or index operations.

## Historical staged release configuration

The [issue #136 configuration record (restricted)](evidence-access.md#historical-source-reports) records
the authorized private-only rollout, runner detachment, exact launch-tag
environment policies, hosted verification and outstanding account work. The
repository remains private pending a separately authorized sanitization strategy.
Private branch/tag enforcement is unavailable on the observed plan; private
vulnerability reporting has not been activated. API-saved environment policies
still require deployment-time enforcement verification before publishing.

## Current-plan baseline

For public operation, GitHub-hosted runners execute all pull-request and scheduled
workflow jobs; no workflow executes untrusted pull-request code on a persistent
self-hosted host. The current repository plan supports
Actions, dependency graph, Dependabot alerts, and Dependabot security updates.
Private branch protection and rulesets require GitHub Pro or a qualifying
organization plan. Until then, use pull requests and merge only when **CI passed**
is green; this is a maintainer convention, not an enforced merge gate. Security
scanning runs locally through the repository pre-commit hook and can be run in full
on demand in Actions.

Repository settings configured for this baseline:

- Dependabot vulnerability alerts and automated security-update PRs enabled.
- Dependency graph enabled; Python, Cargo, and Actions dependencies are visible.
- Actions restricted to `actions/checkout`, `actions/setup-python`,
  `astral-sh/setup-uv`, `dtolnay/rust-toolchain`, `actions/upload-artifact`,
  `actions/download-artifact`, `PyO3/maturin-action`, and
  `pypa/gh-action-pypi-publish`, with repository-wide full-SHA pinning enforced.
- Default workflow tokens are read-only and cannot approve pull requests.
- Merged branches are deleted automatically, and PR branches can be updated.

## Continuous integration

`.github/workflows/ci.yml` runs on pull requests and pushes to `master`. It runs lint
once, the full pytest suite plus bounded differential verification on Linux with
CPython 3.10 and 3.14, and a dedicated Django downstream job on CPython 3.12 for pull
requests and default-branch pushes. Manually dispatch it before release to run the
complete Linux x86-64 CPython 3.10–3.14 matrix. Each
matrix job builds its own release wheel; the 3.14 job also installs it with
`sqlparse==0.6.1` into a clean virtual environment, and smoke-tests it outside the
checkout. The smoke test requires the installed extension, exact public split
output, actual native routing, exact canonical tokens, owned fallback for a
stream input, and both directions of lexer-state isolation with restoration.
The smoke assertions live in `scripts/wheel_smoke.py` and run against the wheel
from outside the checkout. The same 3.14 job installs `cargo-nextest` 0.9.151
with `cargo install --locked`, then runs `cargo nextest run --locked
--all-features` and `python -m benchmarks.acceptance strict`, so Rust unit failures
and any strict frozen split mismatch or native fallback fail the test job. The
installed formatter probe in `scripts/probe_native_formatting.py` verifies the
wheel's installed package/native origins and byte identity, exact public output
against `sqlparse==0.6.1`, and native binding activation without opt-in. Its failure
also fails the test job. These checks run once in the representative PR matrix;
the broader differential tests compare against the exact `sqlparse==0.6.1`
reference and check native routing. The aggregate job evaluates both required job
results through `scripts/ci_aggregate.sh`; `tests/test_ci_aggregate.py` exercises
the failed-test-job status for Rust, strict-acceptance and formatter-activation
failures, along with the all-success case. The formatter and strict-acceptance
probes also have direct negative controls in their focused tests.

The `downstream-django` job installs `Django==5.2.17` and `sqlparse==0.6.1`, builds
the local native extension, and runs `benchmarks.django_sql_script`. The driver
directly invokes `django.db.backends.base.operations.BaseDatabaseOperations.prepare_sql_script()`
against the upstream import and an explicit candidate substitution at that module's
`sqlparse` binding. It checks ordered split and prepared outputs, requires three
candidate native split calls and eight candidate format calls on its fixed scripts,
records each route, and retains descriptive complete-operation and split timings.
It requires no database service. The aggregate `CI passed` job now requires
`downstream-django` as well as lint and test; `tests/test_ci_aggregate.py` exercises
failure of each required result.

Manually dispatching CI runs the full five-combination Linux x86-64 matrix,
diagnostic acceptance baseline, and wheel build/smoke checks in every matrix job.
Complete this full run before release and after native dependency changes. PR/default
branch runs and manual runs are separate evidence; the representative PR matrix does
not establish support on every Python version. macOS/Windows acceptance is tracked
separately in issue #49.

Workflow configuration is not evidence that the matrix passed. Record observed
job combinations and results from the Actions run before making platform support
claims. Wheels are built locally in each job and are not published or treated as
prebuilt distribution artifacts; source provenance is the checked-out commit, with
Rust, uv, Python, and Python dependencies pinned by workflow inputs and lockfiles.

Rust setup jobs export runner-local `CARGO_HOME` and `RUSTUP_HOME` under
`$RUNNER_TEMP` before invoking `dtolnay/rust-toolchain`.

Action references use full commit SHAs. CI and Security pin `actions/setup-python`
to v7.1.0 (`6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`). Its Node.js 24 runtime
requires self-hosted runners v2.327.1 or later; see the
[upstream upgrade notes](https://github.com/actions/setup-python/blob/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0/README.md#breaking-changes-in-v6).
uv is pinned in each workflow; Rust is
pinned in `rust-toolchain.toml` and the workflow toolchain inputs. Update these
pins together and rerun CI. Python synchronization and native builds enforce the
committed lockfiles. CI tokens have only `contents: read`; checkout does not
persist credentials. Jobs have timeouts and superseded runs are cancelled.
The lint job also runs the reference-derived keyword-table generator's `--check`
mode so drift is gated in CI. On pull requests it fetches the base history and runs
`scripts/check_whitespace.py --base <PR-base-SHA>` against the merge-base diff;
the same command locally also checks staged and unstaged changes. Untracked files
must be staged before they enter a Git diff. Manual workflow dispatch has no PR
base and skips that specific check.

PyO3 was upgraded from 0.23.5 to 0.29.3 to address RUSTSEC-2025-0020 and
RUSTSEC-2026-0177. Python 3.14 builds no longer use the forward-compatibility
override. Future native dependency changes must pass the platform matrix.

## Release verification and isolated publishing

`.github/workflows/release.yml` is manually dispatched on GitHub-hosted Ubuntu.
Its default `dry-run` mode is upload-free and skips publishing jobs.
It validates the exact workflow/source revision, builds a six-file manylinux_2_28
inventory, verifies baseline loading and installed behavior on CPython 3.10–3.14,
and retains final files and same-run evidence for 30 days with SHA-pinned
`actions/upload-artifact`. Build/test jobs grant only `contents: read`, isolate
checkout credentials, and have no publishing environment or OIDC write permission.
Docker builds use a digest-pinned image and committed dependency locks. See the
[procedure and source-bound outcomes](releasing.md); configuration alone does not
establish a successful hosted run or index upload.

Explicit `testpypi` and `pypi` modes require a maintainer dispatch on the exact
protected release tag, matching workflow/source SHA, canonical repository identity
and successful full manual CI/Security at that source. Separate environment-bound
publishing jobs grant only `id-token: write`; they download the exact same-run
authorized artifact, recheck manifest/plan and distribution hashes, and run the
SHA-pinned PyPA publisher with attestations. They do not checkout/build/test source.
Preparation/import jobs additionally grant `actions: read` to inspect source-run
metadata and retrieve exact artifact IDs. Production imports one successful
TestPyPI rehearsal's unchanged files and receipt; no rebuild occurs. Default mode
and TestPyPI mode cannot trigger production. See
[promotion and recovery](releasing.md#separately-authorized-production-promotion)
for deliberate production confirmation, duplicate rejection, explicit missing-file
recovery, immutable filenames and separately authorized yanking. A global
concurrency group serializes release modes across refs. Downloaded-index verification
is unprivileged and retains partial failures as well as successful receipts.

## Security checks and dependency maintenance

`.github/workflows/security.yml` runs weekly and on manual dispatch using
GitHub-hosted Linux x64 runners for Python, Rust, secret-scan, and aggregate jobs.
Dispatch it as part of release preparation and record the run URL, commit SHA, and
job outcomes alongside the full release CI run.
The repository-owned `.githooks/pre-commit` hook runs a staged-content Gitleaks
scan for every commit, then audits Python or Rust dependencies when their respective
manifest or lockfile is staged. Enable it with `git config core.hooksPath .githooks`.
Install Gitleaks 8.30.1, `uv`, and `cargo-audit` for the relevant checks; missing
required tools or scanner errors fail the commit. The manual workflow runs:

- `pip-audit` audits hashed runtime and development dependencies exported from
  `uv.lock`, on the tested Python versions. The local project is excluded from
  dependency auditing. Environment markers apply to each runner's platform.
  The local hook invokes the pinned tool with `uv tool run`, preserving the
  strict and hashed-requirements audit flags.
- `cargo audit --deny warnings` audits `Cargo.lock` using the current RustSec
  database, failing on vulnerabilities and warnings. This command reads the
  lockfile; it does not resolve or update project dependencies. The pinned
  cargo-audit 0.22.2 does not accept Cargo's `--locked` flag. The manual
  workflow installs pinned `cargo-audit` each run because third-party cache actions
  are outside the repository's Actions allowlist.
- Gitleaks scans all reachable Git history with redacted output. Its Linux x64
  archive has a fixed version and SHA-256 checksum verified before extraction.
  `.gitleaks.toml` extends the default rules and exempts only the generic API-key
  rule's SHA-256 digest matches in specified historical benchmark reports.
  The historical token-output exceptions require exact report paths, the
  `token_sha256`, `native_token_sha256` or `reference_token_sha256` field, and a
  64-character lowercase hexadecimal value. The issue #52 formatting exceptions
  require exact report paths, token-module field names and two verified source
  digests. These exceptions also apply to staged merges, which have no original
  commit ID. The retained S8 formatting report exception requires its exact path,
  token-module field names, and three verified source-file digests. It also applies
  to staged merges, whose findings have no original commit ID. Four issue #77
  reports, the M3-B formatting evidence path,
  two M3-D acceptance reports, eight M3-A token-delivery reports, and the M3-C
  grouping reports have path-specific exceptions for exact source-file digest
  lines for `tokens.py` and `filters/tokens.py`. Retained JSON evidence under
  `benchmarks/m3-a-installed-20261117/`,
  `benchmarks/m3-a-installed-20261117-final/`,
  `benchmarks/m3-followthrough-20261117/`, and
  `benchmarks/m3-controlled-20261118/` has similarly scoped exceptions for five
  verified source-file digests: owned/reference token modules, the adapted
  `test_tokenize.py`, and `test_m3a_token_delivery.py`, including exact token-module
  snapshot keys. These are source hashes, not credentials. The source-file
  exceptions do not cover other digests; all exceptions remain limited to their
  specified fields, report paths and the generic API-key rule.
  `tests/test_gitleaks_issue77.py` exercises the scanner against accepted hashes
  and staged historical reports, with synthetic controls for malformed token
  digests, changed source digests, unrelated fields/paths, and AWS keys.

The PR #107 raw evidence paths now live in the private evidence repository,
pinned by [`benchmarks/evidence-index.json` (restricted)](evidence-access.md#historical-source-reports).
Their narrow Gitleaks exceptions remain here because existing source-branch
commits still contain those paths and the full-history scan visits them. The
archive retains the original path-scoped config and exact-byte attributes;
the source tree also keeps the historical step-log whitespace exception so
checks of the existing PR commits still pass before squash merge. Relocation
does not broaden secret-scanner exceptions. Raw new captures and
explicit archive downloads use ignored `reports/evidence/`; CI uses local
fixtures and frozen inputs without archive access. See the
[publication and retrieval workflow](../benchmarks/README.md#raw-evidence-storage).

Scanner failures and advisory-service outages fail local hooks and the manual
workflow; they are not treated as a clean scan. The staged scan is not server-side
secret push protection. To run all dependency audits and the full-history secret
scan on demand, dispatch the Security workflow in GitHub Actions.

`.github/dependabot.yml` schedules weekly uv, Cargo, and Actions updates, grouping
minor/patch version updates with a five-PR limit per ecosystem. `sqlparse` is
excluded from routine semantic-version updates because its exact version defines
the compatibility contract. Security alerts still require prompt review. Any
reference upgrade, including a security fix, must explicitly update and validate
the compatibility contract; do not auto-merge it.

Dependabot maintains project dependencies and Action SHAs. Review the pinned uv,
Rust, pip-audit, cargo-audit, and Gitleaks versions during maintenance as well;
they are not all automatically updated. For a Gitleaks upgrade, verify the new
release asset's digest and update both its version and checksum.

For an audit failure, inspect the advisory, update the affected dependency and
lockfile, and rerun tests and audits. Any temporary exception must name the
advisory, explain applicability, identify an owner and expiry, and be reviewed.
Never suppress all scanner errors. Rotate any real leaked secret before removing
it from history.

## Publishing and optional enforcement

Workflow and Dependabot changes take effect on GitHub after the files are pushed
(scheduled jobs and Dependabot configuration must reach the default branch).
The [issue #136 record (restricted)](evidence-access.md#historical-source-reports)
includes successful PR/default-branch CI, full five-version manual CI and fresh
manual Security evidence for their recorded sources. Refresh this evidence for
the final release source and verify public execution after the authorized
visibility transition. Local CI and security checks remain available when hosted
jobs cannot start. Repository-wide SHA pinning is already enabled and was read
back during #136; keep workflow references pinned when updating the allowlist.

If the repository gains private rulesets, protect `master` by requiring PRs,
**CI passed**, resolved conversations, and blocking force
pushes and deletion. Apply rules to the owner, with zero required external
approvals while working alone. GitHub Pro alone does not include private CodeQL
or repository secret scanning/push protection; those need separate eligible
organization security products.

## Primary references

- [GitHub security feature availability](https://docs.github.com/en/code-security/getting-started/github-security-features)
- [Protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [Actions secure use](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)
- [uv in GitHub Actions](https://docs.astral.sh/uv/guides/integration/github/)
- [PyPA pip-audit](https://github.com/pypa/pip-audit)
- [RustSec tooling](https://rustsec.org/)
- [PyO3 buffer overflow advisory](https://rustsec.org/advisories/RUSTSEC-2025-0020)
- [PyO3 closure thread-safety advisory](https://rustsec.org/advisories/RUSTSEC-2026-0177)
- [Gitleaks CLI](https://github.com/gitleaks/gitleaks)
