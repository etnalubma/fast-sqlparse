#!/usr/bin/env bash
# Run only through release.py, inside its digest-pinned manylinux container.
set -euo pipefail
export HOME=/tmp CARGO_HOME=/tmp/cargo PATH="/toolchain/bin:/opt/python/cp314-cp314/bin:$PATH"
export RUSTC=/toolchain/bin/rustc PYTHONNOUSERSITE=1
unset PYTHONPATH VIRTUAL_ENV
mkdir /tmp/source
tar -xf /out/work/source.tar -C /tmp/source
cd /tmp/source
sha256sum Cargo.lock uv.lock pyproject.toml Cargo.toml rust-toolchain.toml > /tmp/before
test "$(getconf GNU_LIBC_VERSION)" = 'glibc 2.28'
getconf GNU_LIBC_VERSION
rustc --version --verbose
cargo --version
python -m venv /tmp/build-env
/tmp/build-env/bin/python -m pip install --require-hashes -r /out/evidence/locked-dev.txt
/tmp/build-env/bin/python -m pip freeze
interpreters=()
for tag in cp310 cp311 cp312 cp313 cp314; do
    interpreters+=("/opt/python/$tag-$tag/bin/python")
done
/tmp/build-env/bin/maturin build --locked --release --manylinux 2_28 \
    --interpreter "${interpreters[@]}" --out /out/dist
/tmp/build-env/bin/maturin sdist --out /out/dist
sha256sum Cargo.lock uv.lock pyproject.toml Cargo.toml rust-toolchain.toml > /tmp/after
cmp /tmp/before /tmp/after

# Prove actual loading/activation on the minimum glibc, not just wheel tagging.
mkdir -p /out/evidence/baseline
cd /tmp
for tag in cp310 cp311 cp312 cp313 cp314; do
    python="/opt/python/$tag-$tag/bin/python"
    "$python" -m venv "/tmp/baseline-$tag"
    python="/tmp/baseline-$tag/bin/python"
    wheel="/out/dist/fast_sqlparse-0.2.0rc1-$tag-$tag-manylinux_2_28_x86_64.whl"
    "$python" -m pip install --no-deps "$wheel"
    "$python" --version
    "$python" /tmp/source/scripts/probe_no_upstream.py
    "$python" /tmp/source/scripts/probe_native_formatting.py \
        --wheel "$wheel" --work-dir /tmp \
        --output "/out/evidence/baseline/$tag.json"
done
