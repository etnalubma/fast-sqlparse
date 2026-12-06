from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import fast_sqlparse
from benchmarks import native_sample


def test_sample_counts_require_one_complete_record() -> None:
    log = 'noise\nNATIVE_SAMPLE_COUNTS={"scan": 2}\n'
    assert native_sample.parse_counts(log, 2) == {"scan": 2}
    for log in (
        "no record",
        'NATIVE_SAMPLE_COUNTS={"scan": 1}',
        'NATIVE_SAMPLE_COUNTS={"scan": true}',
        'NATIVE_SAMPLE_COUNTS={"scan": 2}\nNATIVE_SAMPLE_COUNTS={"scan": 2}',
    ):
        with pytest.raises(ValueError):
            native_sample.parse_counts(log, 2)


@pytest.mark.parametrize("case", ["short_simple", "join_1000"])
def test_preflight_checks_reference_and_native_routes(case: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert native_sample.preflight(case)


def test_capture_refuses_output_under_frozen_data() -> None:
    with pytest.raises(ValueError, match="outside frozen data"):
        native_sample.capture(
            "short_simple",
            2,
            0.005,
            10,
            native_sample.ROOT / "benchmarks/acceptance-data/new",
        )


@pytest.mark.skipif(
    sys.platform != "linux", reason="process-group sampling is Linux-only"
)
def test_debugger_timeout_terminates_process(tmp_path: Path) -> None:
    with (
        (tmp_path / "log.txt").open("w") as log,
        pytest.raises(subprocess.TimeoutExpired),
    ):
        native_sample.run_gdb(
            [sys.executable, "-c", "import time; time.sleep(30)"], log, 0.1
        )


@pytest.mark.parametrize("complete", [True, False])
def test_capture_retains_log_and_rejects_incomplete_samples(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, complete: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    monkeypatch.setattr(native_sample, "preflight", lambda _: "SELECT 1;")
    monkeypatch.setattr(
        native_sample, "provenance", lambda: {"source_revision": "test"}
    )
    monkeypatch.setattr(native_sample.platform, "processor", lambda: "test CPU")

    def fake_gdb(command, log, timeout):
        text = 'NATIVE_SAMPLE_COUNTS={"scan": 2}\n' if complete else "inferior exited\n"
        log.write(text)
        return 0

    monkeypatch.setattr(native_sample, "run_gdb", fake_gdb)
    monkeypatch.setattr(
        native_sample.subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(
            command, 0, "GNU gdb test\n"
        ),
    )
    destination = tmp_path / "fresh"
    if complete:
        native_sample.capture("short_simple", 2, 0.005, 10, destination)
    else:
        with pytest.raises(RuntimeError, match="sampling failed"):
            native_sample.capture("short_simple", 2, 0.005, 10, destination)
    result = json.loads((destination / "result.json").read_text())
    assert result["counts"] == ({"scan": 2} if complete else None)
    assert bool(result["error"]) is not complete
    assert (destination / "gdb-output.txt").is_file()
    assert json.loads((destination / "provenance.json").read_text())["case"] == (
        "short_simple"
    )
    with pytest.raises(FileExistsError):
        native_sample.capture("short_simple", 2, 0.005, 10, destination)
