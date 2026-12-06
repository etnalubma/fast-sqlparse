import json
import subprocess
import sys

import pytest

from benchmarks import formatting_feasibility as experiment


def test_worker_failure_retains_output_and_partial_samples(tmp_path, monkeypatch):
    output = tmp_path / "failure.json"
    monkeypatch.setattr(
        experiment,
        "preflight",
        lambda: ([{"observed": "preflight"}], [], {"lexical-1": "expected-hash"}),
    )
    sample = {
        "seconds": 0.1,
        "baseline_rss_bytes": 10,
        "peak_rss_bytes": 20,
        "output_sha256": "expected-hash",
    }
    monkeypatch.setattr(
        experiment.subprocess, "check_output", lambda *a, **kw: "revision\n"
    )
    calls = iter(
        [
            subprocess.CompletedProcess([], 0, json.dumps(sample), ""),
            subprocess.CompletedProcess([], 17, "partial output", "worker traceback"),
        ]
    )
    monkeypatch.setattr(experiment.subprocess, "run", lambda *a, **kw: next(calls))
    monkeypatch.setattr(
        sys, "argv", ["experiment", "--repeat", "2", "--output", str(output)]
    )

    with pytest.raises(SystemExit, match="witnesses saved"):
        experiment.main()

    report = json.loads(output.read_text())
    failure = report["errors"][0]
    assert (failure["case"], failure["size"]) == ("lexical", 1)
    assert failure["worker"]["returncode"] == 17
    assert failure["worker"]["stdout"] == "partial output"
    assert failure["worker"]["stderr"] == "worker traceback"
    assert failure["worker"]["command"][-4:] == [
        "--size",
        "1",
        "--expected",
        "expected-hash",
    ]
    assert report["measurements"][0]["runs"] == [sample]
    assert report["measurements"][0]["incomplete"] is True
    assert report["witnesses"] == [{"observed": "preflight"}]


def test_worker_timeout_retains_diagnostics(monkeypatch):
    def timeout(command, **kwargs):
        raise subprocess.TimeoutExpired(
            command, kwargs["timeout"], b"partial", b"stalled"
        )

    monkeypatch.setattr(experiment.subprocess, "run", timeout)
    run, failure = experiment.run_worker("single_grouped", 128, "hash")
    assert run is None
    assert failure["exception"] == "TimeoutExpired"
    assert failure["stdout"] == b"partial"
    assert failure["stderr"] == b"stalled"
    assert failure["command"][-4:] == ["--size", "128", "--expected", "hash"]
