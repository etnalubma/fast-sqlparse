# Building and auditing distributions

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

The prerelease target is `0.2.0rc1` (Cargo SemVer `0.2.0-rc.1`). The Python
project version is the source for archive metadata; `scripts/audit_distributions.py`
checks that Cargo and Python versions agree before auditing artifacts. This
procedure builds artifacts only; it does not publish them or create a release tag.

Prepare the locked development environment and build the source distribution and
the wheel for the active interpreter:

```bash
uv sync --locked --no-install-project
uv lock --check
.venv/bin/maturin build --locked --release --out dist
.venv/bin/maturin sdist --out dist
.venv/bin/python scripts/audit_distributions.py dist/*.whl dist/*.tar.gz
```

The audit checks package identity and version, no runtime requirements, project
links and license metadata, exact MIT/BSD license contents, upstream attribution,
the source-adoption manifest and all 21 adopted source hashes/headers, and
`py.typed`. For an sdist it requires Python/Rust build inputs and rejects archive
entries not tracked by Git, other than explicitly listed generated/in-progress
files. Both formats reject local agent configuration, environments, build outputs,
tool configuration, caches and coverage paths, and raw evidence. Keep `dist/`
outside tracked evidence and do not replace historical captures with new build outputs.

Install and smoke-test an artifact from outside the checkout in clean
environments. A wheel installation requires the matching CPython interpreter and
must load the installed native extension without adding sqlparse as a runtime
dependency. Installing the sdist must build a wheel in its isolated build
environment. The established five-interpreter Linux matrix is documented in
[S14](successor-s14-linux-matrix.md); its historical results do not attest a newly
built prerelease. Release-wide installed checks and portable manylinux builds use
the [upload-free release workflow](releasing.md), which verifies and retains the
complete six-file inventory and same-run evidence.

PyPI renders README relative links differently from GitHub. Check the project
description rendered from the exact sdist or wheel metadata before publishing;
the repository README remains the source description.

## Fresh prerelease verification

On 2026-12-02, all five Linux CPython 3.10–3.14 wheels and the sdist were built,
audited and installed from outside the checkout. The detailed report records
artifact hashes, exact commands, outcomes and limitations:
[issue #132 distribution evidence (restricted)](evidence-access.md#historical-source-reports).
The report is kept out of package archives so recording an artifact hash does
not itself change the artifact.
