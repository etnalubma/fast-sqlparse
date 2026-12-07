# Linux release rehearsal and promotion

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

Dispatch `.github/workflows/release.yml` (**Release**) at the intended workflow
revision. The default mode is **dry-run** and remains upload-free:

```bash
gh workflow run release.yml --repo etnalubma/fast-sqlparse --ref <branch-or-tag> \
  -f mode=dry-run -f version=0.2.0rc1 -f source_sha=<full-workflow-commit-sha>
```

Checkout uses the dispatch revision and rejects a different `source_sha`. Inputs
pass through environment variables rather than shell-source interpolation. One
GitHub-hosted Ubuntu job builds/tests all six files, with no cross-run artifact
selection or rebuild between tests and retention. Only `contents: read` is granted;
no publishing environment, index credentials, OIDC identity permission or
package-index upload is present in dry-run mode. Publishing jobs are skipped.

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

## TestPyPI rehearsal

This workflow is deliberately constrained to the Linux-first `0.2.0rc1` launch.
Implementation and successful local tests are not evidence of a completed index
upload. The procedure below requires the merged workflow and fresh hosted runs.

### Preparation and identity

1. Merge the reviewed workflow/tooling changes through the protected default branch.
   Reconcile the final source with distribution/support documentation. Prepare its
   locked development environment and run `.venv/bin/python scripts/dev.py check`.
2. Obtain explicit maintainer authorization before creating `v0.2.0rc1` at the
   final full source SHA. Tag protection prohibits updating/deleting it; do not
   tag an implementation draft or create the tag merely for a probe.
3. On that source, manually dispatch `ci.yml` for the full five-interpreter matrix
   and `security.yml`. Inspect both results. Publishing preflight requires successful
   manual runs at exactly the release SHA and all five successful CI test jobs.
4. Verify the effective environment restrictions and account registrations. Each
   index needs its own GitHub Trusted Publisher for project `fast-sqlparse`, owner
   `etnalubma`, repository `fast-sqlparse`, workflow filename **`release.yml`**, and
   environment **`testpypi`** or **`pypi`** respectively. Do not enter the display name
   or `.github/workflows/` prefix. Account ownership/2FA and pending registration
   are distinct from successful upload/name acceptance. No API-token secret is used.

Both environments should permit only tag `v0.2.0rc1`, not a branch with that name.
Verify deployment-time enforcement; saved settings alone are insufficient. Record
administrator bypass and reviewer settings. The workflow additionally requires the
canonical repository ID, manual dispatch by the maintainer (including reruns),
protected exact tag, and matching source/workflow SHA and workflow path. An input
`tag` does not substitute for dispatching **on** the actual tag.

### Publish and verify

After the tag and TestPyPI rehearsal are authorized:

```bash
gh workflow run release.yml --repo etnalubma/fast-sqlparse --ref v0.2.0rc1 \
  -f mode=testpypi -f version=0.2.0rc1 -f source_sha=<full-tagged-source-sha> \
  -f tag=v0.2.0rc1
```

The unprivileged build job runs the complete portable acceptance described above.
It retains `release-dry-run-<run-id>-<attempt>` from that same run. Unprivileged
preparation downloads **that exact artifact ID**, verifies the six files, completed
report, source/tag, producer run/attempt, five installed-wheel hashes, build-tooling
hashes and evidence/checksum hashes. It rejects any existing version by default.
The resulting `publish-input-<run-id>-<attempt>` contains the original distribution
bytes, evidence and explicit index/upload selection.

The isolated `testpypi` job downloads only that immutable, same-run input artifact.
It has `id-token: write` but no repository checkout, package import, build or test
execution. A small inline check revalidates authorized manifest/plan digests and
every distribution before copying the selected files to the upload directory.
The SHA-pinned PyPA action uses Trusted Publishing, metadata checks and distribution
attestations; `skip-existing` stays **false**.

After upload, an unprivileged job requires the exact six-file TestPyPI inventory,
matching index-reported hashes/sizes and non-yanked status. It independently
downloads every file from the index file host, hashes actual bytes, retains the
Integrity API provenance, and checks its reported publisher repository/workflow/
environment and publish-attestation filename/digest. **This checks index-reported
identity and subject; it does not independently verify Sigstore signatures.**

The downloaded wheels install with `--no-index --no-deps --only-binary=:all:` in
five fresh standard CPython 3.10–3.14 environments. This forbids source builds for
wheel targets. The existing no-upstream probe checks installed origins, native
loading/routing, API and CLI/file effects; version is explicitly pinned. Execution
is outside the checkout, with no source-package `PYTHONPATH`. The downloaded sdist
is independently rebuilt/installed on 3.14 using locked build constraints and Cargo
`--locked`, then probed. Rust is needed for that sdist check, not wheel installation.

Require the entire workflow to succeed and `receipt.json` to contain
`completed: true`, all five versions and successful sdist rebuild. Retain the exact
run URL/attempt, source SHA, original artifact IDs/digests, inventory/checksums,
publication logs, provenance and `testpypi-receipt-<run-id>-<attempt>`.
Artifacts expire after **30 days**; preserve reviewed same-run bundles/receipts
before expiry. Never upload local private audit packages as release artifacts.

## Separately authorized production promotion

Production is a separate manual dispatch on the **same immutable tag/source**.
It imports `publish-input` and the installation receipt from one exact successful
TestPyPI run/attempt in this repository. No build job runs during promotion.
The receipt must bind those exact bytes, original producer, successful five-version
installation and sdist rebuild. Expired, ambiguous, wrong-workflow/source/tag or
failed-run evidence is rejected; there is no “latest successful” lookup.

Only after explicit maintainer authorization for production publication:

```bash
gh workflow run release.yml --repo etnalubma/fast-sqlparse --ref v0.2.0rc1 \
  -f mode=pypi -f version=0.2.0rc1 -f source_sha=<full-tagged-source-sha> \
  -f tag=v0.2.0rc1 -f source_run_id=<successful-TestPyPI-run-id> \
  -f source_run_attempt=<exact-attempt> \
  -f production_confirmation='publish fast-sqlparse 0.2.0rc1 to PyPI'
```

The confirmation is a deliberate operator input, not a secret or independent
reviewer approval. The constrained `pypi` job uses its own environment/OIDC identity
and publishes the unchanged six originals, followed by the same downloaded-index
installation checks and a `pypi-receipt`. The TestPyPI dispatch never uploads to PyPI.
Neither mode creates a Git tag, GitHub release or prerelease. Those are separate
maintainer-operated launch actions.

## Duplicate, partial-upload and failed-rehearsal recovery

- One repository-wide concurrency group serializes dry runs, rehearsals, promotion
  and recovery across refs; active releases are not cancelled. Dispatch one release
  at a time: GitHub concurrency queues are not FIFO and newer pending runs can
  replace older pending runs.
- Upload of multiple files is **not transactional**. A failed upload can expose
  only a subset. Normal dispatch rejects an existing version, including an identical
  complete version. Never enable blanket `skip-existing`, rebuild under occupied
  filenames, rename wheels, or delete/reupload files.
- Inspect the failed run, original inventory and current index first. Preserve all
  partial receipts/logs. Use a **fresh explicit recovery dispatch**, including when
  only installation verification failed. Do not rerun the whole workflow/build.
  Failed-job-only reruns can inherit input artifacts from an earlier attempt; those
  mixed-attempt runs are not valid promotion sources. Artifact imports resolve the
  exact original run attempt, not the latest attempt, and require its exact named
  input and receipt artifacts. Unmatched/ambiguous attempts fail closed.
- For an explicitly authorized **TestPyPI recovery**, dispatch `mode=testpypi` on the
  same source/tag with `source_run_id`/`source_run_attempt` identifying the **original
  build run**, plus `recover_partial=true`. Its `release-dry-run` artifact must still
  exist and prove complete acceptance, even if that run failed during upload. The
  recovery skips building, checks every existing index filename/hash/size and yank
  status, and uploads **only missing original files**. Extra/different/yanked files
  abort recovery. If all originals already exist, explicit recovery skips upload
  and performs index verification. Promote using the successful recovery run's
  `publish-input` and TestPyPI receipt; these still identify the original build.
- For authorized **PyPI recovery**, use the promotion command with the same
  successful TestPyPI run/attempt and add `-f recover_partial=true`. It performs the
  same strict existing-file reconciliation. It does not rebuild or rerun TestPyPI.
- If source/tooling needs a fix, evidence expired, or an existing filename contains
  different bytes, stop. Keep the old evidence and choose a newly versioned RC with
  reviewed version/policy/tooling changes and fresh acceptance. An immutable tag
  cannot be repointed to a repair. A fresh build of an occupied version is not recovery.
- A failed TestPyPI installation/provenance check blocks production. Investigate
  rather than treating successful upload alone as a successful rehearsal.
- Yanking is a separately authorized index-owner operation through the project's
  release-management UI. Record reason, affected version/files and follow-up version;
  preserve distributions, tag and receipts. Yanking discourages normal resolution
  but is not deletion and does not prevent exact-version installation.

## Later stable releases

Stable `0.2.0` is not automatic promotion of RC filenames. Review RC feedback and
regressions, decide support/known-limitations disposition, update Python/Cargo
versions and both lockfiles, and deliberately extend the launch-specific tooling
and exact environment-tag policies. Build a fresh newly versioned six-file set,
repeat local/hosted/source and installed-artifact gates, rehearse on TestPyPI, then
obtain the stable tag/publication authorization. Keep compatibility, platform and
performance claims bounded to the evidence for that new source and artifact set.

## Publishing extension: observed local checks

The uncommitted publishing extension based on public source `819fb99` was checked
locally on Linux x86-64 / CPython 3.13.15:

| Command | Observed outcome |
| --- | --- |
| `uv sync --locked --no-install-project` | Locked development environment prepared |
| `.venv/bin/python -m pytest tests/test_release_publish.py tests/test_release.py tests/test_distribution_audit.py -q` | **48 passed** |
| `actionlint .github/workflows/release.yml` | Static workflow syntax/expression checks passed |
| `.venv/bin/python scripts/dev.py check` | Ruff, Rust formatting/Clippy, generated keywords, **17 Rust tests**, rebuilt native-origin/routing probe, **1,569 Python tests**, strict **12/12 native** passed; zero strict mismatches/fallbacks/routing errors |
| `git diff --check`; `git diff --no-index --check /dev/null <new-file>` for both new Python files | Passed for tracked and untracked changes |

The 30 publishing tests include wrong repository/ref/workflow/actor/confirmation,
exact historical run-attempt resolution, expired artifacts, failed/incomplete
acceptance, altered installed-wheel/evidence hashes, divergent/partial index files,
downloaded-byte corruption, incorrect attestation subject/environment, incomplete
installation receipts, and execution of both actual privileged staging snippets
with subset selection and tampered distributions. These use synthetic artifacts
and mocked index responses, not package-index uploads. Final-source hosted mode
execution, OIDC/name acceptance, live attestations and downloaded-index installation
remain to be observed after merge and authorization of the actual release tag/run.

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

At the time of this historical local rehearsal, hosted execution/retention had not
yet been observed. Subsequently, the clean public source `819fb99` passed
[full five-version CI](https://github.com/etnalubma/fast-sqlparse/actions/runs/47705165198),
[Security](https://github.com/etnalubma/fast-sqlparse/actions/runs/47697658048), and
[hosted upload-free verification](https://github.com/etnalubma/fast-sqlparse/actions/runs/47697658641)
with retained artifacts. These predate the publishing extension and establish no
TestPyPI/PyPI upload. Repeat the gates for the final publishing source. Finite
checks add no performance claim, other architecture/free-threaded/macOS/Windows
support, complete API coverage or publishing authorization.
