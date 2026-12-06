from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pyperf
import pytest

import fast_sqlparse
from benchmarks.corpus import digest


def test_selected_cases_and_build_provenance_reach_real_workers(tmp_path: Path) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    root = Path(__file__).resolve().parents[1]
    output = tmp_path / "profile.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "benchmarks.dispatch_profile",
            "--case",
            "short_unicode",
            "--case",
            "short_procedural",
            "--processes",
            "1",
            "--values",
            "1",
            "--warmups",
            "0",
            "--loops",
            "1",
            "--quiet",
            "-o",
            str(output),
        ],
        cwd=root,
        env=os.environ | {"FAST_SQLPARSE_BUILD_PROFILE": "test-worker-profile"},
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    suite = pyperf.BenchmarkSuite.load(str(output))
    expected = {
        "python_dispatch_configuration_snapshot",
        "python_dispatch_configuration_sorted_baseline",
        "python_dispatch_surrogate_scan_simple_1000",
    } | {
        f"{operation}_{case}"
        for operation in (
            "public",
            "sorted_baseline",
            "surrogate_scan_baseline",
            "native_binding",
        )
        for case in ("short_unicode", "short_procedural")
    }
    assert set(suite.get_benchmark_names()) == expected
    for benchmark in suite:
        for run in benchmark.get_runs():
            metadata = run.get_metadata()
            assert metadata["extension_build_profile"] == "test-worker-profile"
            assert metadata["wrapper_path"] == str(
                Path(fast_sqlparse.__file__).resolve()
            )
            assert metadata["extension_path"] == str(
                Path(fast_sqlparse._native.__file__).resolve()
            )
            assert metadata["wrapper_sha256"] == digest(
                Path(fast_sqlparse.__file__).read_bytes()
            )
            assert metadata["profile_harness_sha256"] == digest(
                (root / "benchmarks" / "dispatch_profile.py").read_bytes()
            )
