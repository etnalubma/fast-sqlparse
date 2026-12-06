# Upload-free release rehearsal

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Issue [#134](evidence-access.md#historical-development-records) targets
`0.2.0rc1`: exactly five standard, interpreter-specific CPython 3.10–3.14
Linux x86-64 wheels and one sdist. The portable baseline is **manylinux_2_28**
(glibc 2.28). Python, Cargo (`0.2.0-rc.1`) and both committed lockfiles must
agree. Existing CI and Security release-preparation runs remain separate
prerequisites; record their source SHA and actual outcomes using
[repository safeguards](repository-safeguards.md).

## Local procedure

Use a clean Linux x86-64 checkout, Docker, uv 0.12.5 and the Rust toolchain in
`rust-toolchain.toml`. The coordinator uses Python 3.11+ (or the locked Python
3.10 development environment, which includes tomli). Prepare once per checkout:

```bash
uv sync --locked --no-install-project
uv python install 3.10 3.11 3.12 3.13 3.14
```

Run the exact revision, choosing a fresh output path outside the checkout or
under ignored `reports/evidence/`:

```bash
SOURCE_SHA="$(git rev-parse HEAD)"
.venv/bin/python scripts/release.py validate \
  --version 0.2.0rc1 --source-sha "$SOURCE_SHA"
.venv/bin/python scripts/release.py dry-run \
  --version 0.2.0rc1 --source-sha "$SOURCE_SHA" \
  --output reports/evidence/release-dry-run-new
.venv/bin/python scripts/release.py verify --version 0.2.0rc1 \
  --dist reports/evidence/release-dry-run-new/dist \
  --manifest reports/evidence/release-dry-run-new/evidence/inventory.json
```

Optional `--tag v0.2.0rc1` must identify an existing tag at the requested full
40-character commit SHA. Neither command creates a tag. A dirty source or reused
output destination fails. `--source-dir /absolute/path/to/clean-checkout` permits
testing committed source with an external candidate coordinator; the report
separately hashes and retains the coordinator/container script bytes. Prepare
that source checkout's locked environment too: existing harness tests fingerprint
its `.venv/bin/maturin`.

## Verification boundary

1. Validate version, lockfiles, exact commit, optional tag, clean Git state and
   committed manifest/lockfile bytes. Export hashed requirements with
   `uv export --locked`; archive only the selected Git commit.
2. Mount the pinned Rust toolchain read-only into the digest-pinned manylinux
   image in `scripts/release.py`. Build with Cargo `--locked` and Maturin's
   explicit `--manylinux 2_28` compatibility audit. Check unchanged build inputs.
3. Install each exact wheel into a fresh environment **inside glibc 2.28**. Run
   no-upstream API/CLI/file-effect, split/parsing/grouping and native formatter
   activation probes. A portable filename alone is insufficient evidence.
4. Require six exact filenames and matching internal wheel tags; record SHA-256
   and size. Run the existing distribution content/metadata, license, attribution
   and adopted-source audit and `twine==6.2.0 check --strict` on all six files.
   Twine is version-pinned; its transitive tooling dependencies are resolved
   separately from the committed build/test lock.
5. On each host interpreter, install the same wheel in separate no-upstream and
   pinned-oracle coexistence environments. Run installed-byte activation receipts,
   CLI/file effects and the union of the existing parsing/formatter installed
   suites through `benchmarks.evidence_capture`. All 540 adapted tests must retain
   their established 537 passed / 2 xfailed / 1 xpassed accounting. Test dependencies
   come from the hashed committed-lock export.
6. Run **strict** frozen split acceptance for every installed wheel and the bounded
   differential tier on 3.14. Tests/probes execute outside the checkout;
   `PYTHONPATH` contains the harness root, never `python/`. The legacy strict helper's
   relative provenance reads use explicit `GIT_DIR`/`GIT_WORK_TREE` and a work-dir
   `src` symlink, preserving source identity and installed-package origins.
7. Rebuild/install the sdist in isolated PEP 517 on 3.14, with Maturin constrained
   by the committed lock and `build-args=--locked`. Run the no-upstream native/API/
   CLI/file-effect probe. Recheck the six artifacts and source identity afterward.

The sdist rebuild's generated wheel is an installation intermediate, not a seventh
distribution. `inventory` writes a fresh inventory; `verify` checks an existing
one and rejects missing/extra files, wrong versions/platforms/ABIs, misleading
internal tags and changed hashes/sizes. Integrity alone is not acceptance: require
`verification.json`'s `completed: true` and inspect exclusions and step outcomes.

## GitHub Actions and retention

Once `.github/workflows/release.yml` is available on the default branch, dispatch
**Release dry run** at the intended workflow revision:

```bash
gh workflow run release.yml --repo etnalubma/fast-sqlparse --ref <branch-or-tag> \
  -f version=0.2.0rc1 -f source_sha=<full-workflow-commit-sha>
```

Checkout uses the dispatch revision and rejects a different `source_sha`. Inputs
pass through environment variables rather than shell-source interpolation. One
GitHub-hosted Ubuntu job builds/tests all six files, with no cross-run artifact
selection or rebuild between tests and retention. Only `contents: read` is granted;
no publishing environment, index credentials, OIDC identity permission or
package-index upload is present.

SHA-pinned `actions/upload-artifact` retains `dist/` and `evidence/` together as
`release-dry-run-<run-id>-<attempt>` for **30 days**, including partial failure
evidence. It is already in the repository's selected-Action allowlist; builds use
Docker directly. Evidence includes the inventory, `SHA256SUMS`, commit/tree and
input/tooling hashes, coordinator snapshots, exact commands/logs, dependency
inventories, pytest events, baseline/activation receipts and strict reports.
Temporary environments, compiler outputs and the work-dir source archive are
excluded. Save the same-run bundle before expiry if needed for a later publishing
ticket. Missing evidence on very early validation failures is reported and does
not turn the failed job green. Never regenerate an inventory to conceal changes.

## Observed local rehearsal — 2026-12-06 UTC

The final invocation used external candidate tooling against clean source
`ac94fd967344cb7fea17f3c670bf68251bfdf11d`, tree
`63f5a267b61e3438317ecedbfebee637684bacf0`:

```bash
.venv/bin/python scripts/release.py dry-run \
  --source-dir /path/to/work/issue134-source --version 0.2.0rc1 \
  --source-sha ac94fd967344cb7fea17f3c670bf68251bfdf11d \
  --output /path/to/work/issue134-dry-run-4
```

It completed **78/78 commands**, 01:51:45–02:00:57 UTC. Each interpreter selected
**1,011 tests: 1,008 passed, 2 xfailed, 1 xpassed**, including all 540 adapted and
471 project cases. Every strict report passed **12/12 native**, zero token/split/
routing gaps. Five baseline installations, ten host activation probes, six
distribution audits, six strict rendering checks and the isolated sdist install
passed. Bounded 3.14 verification passed 452 split checks, 448 native split passes,
221 exact-token inputs and zero native token mismatches (226 IDs / 223 inputs).

Final inventory (wheel names end in `-manylinux_2_28_x86_64.whl`):

| Distribution | Bytes | SHA-256 |
| --- | ---: | --- |
| `fast_sqlparse-0.2.0rc1-cp310-cp310` wheel | 426261 | `2b0eb6d538d3b687a12da1de0855a1ab2c971bf3bdfc25ac9d698f6986fbbabb` |
| `fast_sqlparse-0.2.0rc1-cp311-cp311` wheel | 426029 | `781cf62955f9c03f5a533ef7233c66f9c5d5e8a44ea4cf0939ad5a36978885cf` |
| `fast_sqlparse-0.2.0rc1-cp312-cp312` wheel | 422356 | `57ce9787268e380ac171a7ef67660e045712215293a995572214a8e170391b2f` |
| `fast_sqlparse-0.2.0rc1-cp313-cp313` wheel | 422241 | `716941fafe485ccf16fafbf207a7f6440ae092f347fd23f4735b48e15cc9c2f4` |
| `fast_sqlparse-0.2.0rc1-cp314-cp314` wheel | 424161 | `9352d6499e0e042ac4fa4a45b042a178b5d3d790d32447509af06dee1fd6fff6` |
| `fast_sqlparse-0.2.0rc1.tar.gz` | 2691229 | `ffba5d5e9c3f148e9a4829d6c159d5b83b8e9982d605c5aaa9c407077ba5b1e1` |

Raw final artifacts/evidence are saved locally in ignored
`reports/evidence/issue134-dry-run-4.tar.gz` (SHA-256
`a65e6303910015d965ca840c637d0d8da97a2a1bc077ec3a39a6b2cc5bd0f0c4`).
This contains `dist/`, `evidence/` and executed tooling snapshots. Coordinator hash:
`907b5ba5de5d4fa11feb46d03bb031ae3005d5a5c28da62d40dbb5f2228ac6b2`;
container script hash:
`2e9357d65e34cd4c39cb5fd89e86c1250a1ea73079a44397d6e0e657ec807548`.
Image digest:
`sha256:55a36963bc0504cdf004011001c1072306402f0b8b83be5a5eba7068f93eec53`.
Maturin 1.16.0, Rust 1.99.1 and uv 0.12.5 were used. Logs retain actual host/
container Python patch versions and the host's glibc 2.43 identity.

Earlier attempts remain in `issue134-dry-run-{1,2,3}.tar.gz` under that ignored
directory. Attempt 1 failed on the temporary source's unprepared dev environment
(22 harness-fingerprint failures). Attempt 2 passed the installed suite but failed
strict's relative provenance lookup outside Git. Attempt 3 completed with strict's
legacy checkout cwd; attempt 4 verifies the final outside-checkout invocation.
Each is a separate artifact build; their wheel hashes are not interchangeable.

```bash
.venv/bin/python -m pytest tests/test_release.py tests/test_distribution_audit.py -q
actionlint .github/workflows/release.yml
bash -n scripts/release_manylinux.sh
.venv/bin/python scripts/dev.py check
```

Observed: **18 focused tests passed**; Actionlint and Bash syntax checks passed;
the full gate passed **1,538 Python tests**, **17 Rust tests**, static/generated
checks and strict **12/12 native**. Rejection controls cover wrong release version,
malformed/mismatched SHA, inconsistent tag, altered bytes, incomplete/extra files,
wrong artifact version/platform/ABI and misleading internal wheel tags.

**Remaining evidence gap:** hosted execution and GitHub artifact retention have
not been observed for this new workflow. This successful local rehearsal binds
committed package source to external candidate tooling, not a future merged
workflow commit. Dispatch/retain a fresh same-run bundle after publication. Finite
checks add no performance claim, other architecture/free-threaded/macOS/Windows
support, complete API coverage or publishing authorization.
