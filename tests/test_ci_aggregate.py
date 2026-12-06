"""Failure witnesses for the aggregate CI job-result gate."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGGREGATE = ROOT / "scripts" / "ci_aggregate.sh"


@pytest.mark.parametrize(
    "failed_test_gate",
    ["Rust unit tests", "strict native acceptance", "installed formatter activation"],
)
def test_failed_test_gate_fails_aggregate(failed_test_gate: str) -> None:
    env = {
        **os.environ,
        "LINT_RESULT": "success",
        "TEST_RESULT": "failure",
    }
    result = subprocess.run(
        ["bash", str(AGGREGATE)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, failed_test_gate
    assert "test=failure" in result.stderr


def test_aggregate_passes_only_when_all_required_jobs_succeed() -> None:
    result = subprocess.run(
        ["bash", str(AGGREGATE)],
        env={**os.environ, "LINT_RESULT": "success", "TEST_RESULT": "success"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
