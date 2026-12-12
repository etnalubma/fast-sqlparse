"""Failure witnesses for the aggregate CI job-result gate."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGGREGATE = ROOT / "scripts" / "ci_aggregate.sh"


@pytest.mark.parametrize(
    "failed_job,environment_key",
    [
        ("lint", "LINT_RESULT"),
        ("test", "TEST_RESULT"),
        ("downstream-django", "DOWNSTREAM_RESULT"),
    ],
)
def test_failed_required_job_fails_aggregate(
    failed_job: str, environment_key: str
) -> None:
    env = {
        **os.environ,
        "LINT_RESULT": "success",
        "TEST_RESULT": "success",
        "DOWNSTREAM_RESULT": "success",
    }
    env[environment_key] = "failure"
    result = subprocess.run(
        ["bash", str(AGGREGATE)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, failed_job
    assert f"{failed_job}=failure" in result.stderr


def test_aggregate_passes_only_when_all_required_jobs_succeed() -> None:
    result = subprocess.run(
        ["bash", str(AGGREGATE)],
        env={
            **os.environ,
            "LINT_RESULT": "success",
            "TEST_RESULT": "success",
            "DOWNSTREAM_RESULT": "success",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
