"""Exercise durable evidence capture at the pytest and timing boundaries."""

import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from benchmarks import evidence_capture

ROOT = Path(__file__).resolve().parents[1]
SAVED_TIMINGS = (
    ROOT / "tests/fixtures/publication/acceptance-timings-sanitized.json"
)


def test_pytest_capture_retains_phase_outcomes_and_refuses_overwrite(tmp_path):
    test_file = tmp_path / "test_sample.py"
    test_file.write_text(
        "import pytest\n"
        "def test_pass(): assert True\n"
        "@pytest.mark.xfail(reason='expected')\n"
        "def test_xfail(): assert False\n"
        "@pytest.mark.xfail(reason='unexpected pass')\n"
        "def test_xpass(): assert True\n"
        "def test_fail(): assert False\n"
    )
    destination = tmp_path / "evidence"
    command = [
        sys.executable,
        "-m",
        "benchmarks.evidence_capture",
        "pytest",
        "--output-dir",
        str(destination),
        "--",
        str(test_file),
        "-q",
    ]
    env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    run = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    assert run.returncode == 1, run.stdout + run.stderr
    result = json.loads((destination / "result.json").read_text())
    assert result["exit_code"] == 1 and result["completed"] is True
    events_path = destination / "pytest-events.jsonl"
    assert result["events_sha256"] == evidence_capture.digest(events_path)
    calls = {
        event["nodeid"].rsplit("::", 1)[-1]: event
        for line in events_path.read_text().splitlines()
        if (event := json.loads(line)).get("phase") == "call"
    }
    assert calls["test_pass"]["outcome"] == "passed"
    assert calls["test_xfail"]["outcome"] == "skipped"
    assert calls["test_xfail"]["wasxfail"] == "expected"
    assert calls["test_xpass"]["outcome"] == "passed"
    assert calls["test_xpass"]["wasxfail"] == "unexpected pass"
    assert calls["test_fail"]["outcome"] == "failed"
    assert "AssertionError" in calls["test_fail"]["details"]
    metadata = json.loads((destination / "provenance.json").read_text())
    assert metadata["python_executable"] == sys.executable
    assert metadata["source_revision"]
    assert metadata["package_sha256"]
    before = events_path.read_bytes()
    repeated = subprocess.run(
        command, cwd=ROOT, env=env, capture_output=True, text=True
    )
    assert repeated.returncode != 0
    assert "already exists" in repeated.stderr
    assert events_path.read_bytes() == before

    success_dir = tmp_path / "success"
    success_command = [
        str(success_dir) if arg == str(destination) else arg for arg in command
    ] + ["-k", "not test_fail"]
    success = subprocess.run(
        success_command, cwd=ROOT, env=env, capture_output=True, text=True
    )
    assert success.returncode == 0, success.stdout + success.stderr
    success_events = [
        json.loads(line)
        for line in (success_dir / "pytest-events.jsonl").read_text().splitlines()
    ]
    selection = next(e for e in success_events if e["kind"] == "collection_summary")
    deselected = next(e for e in success_events if e["kind"] == "deselected")
    assert len(selection["selected_nodeids"]) == 3
    assert len(deselected["nodeids"]) == 1
    evidence_capture.verify_evidence(success_dir)
    with (success_dir / "pytest-events.jsonl").open("a") as stream:
        stream.write("{}\n")
    verify = subprocess.run(
        [
            sys.executable,
            "-m",
            "benchmarks.evidence_capture",
            "verify",
            "--output-dir",
            str(success_dir),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert verify.returncode == 1
    assert "capture hash mismatch" in verify.stderr


def test_timing_capture_retains_raw_data_output_and_validated_aggregate(
    tmp_path, monkeypatch
):
    (tmp_path / "provenance.json").write_text("{}")
    class CompletedProcess:
        def __init__(self, command, **_kwargs):
            shutil.copyfile(SAVED_TIMINGS, command[command.index("-o") + 1])
            self.stdout = iter(["WARNING: unstable samples\n"])

        def wait(self):
            return 0

    monkeypatch.setattr(evidence_capture.subprocess, "Popen", CompletedProcess)
    assert evidence_capture.capture_timing(tmp_path, ["--processes", "6"]) == 0
    result = json.loads((tmp_path / "result.json").read_text())
    aggregate = json.loads((tmp_path / "aggregate.json").read_text())
    assert result["complete"] is True
    assert result["timings_sha256"] == evidence_capture.digest(SAVED_TIMINGS)
    assert result["aggregate_sha256"] == evidence_capture.digest(
        tmp_path / "aggregate.json"
    )
    assert aggregate["equally_weighted_geometric_mean"] > 3
    assert "WARNING: unstable samples" in (tmp_path / "timing-output.txt").read_text()
    evidence_capture.verify_evidence(tmp_path)


def test_timing_capture_rejects_missing_results(tmp_path, monkeypatch):
    (tmp_path / "provenance.json").write_text("{}")
    class IncompleteProcess:
        def __init__(self, *_args, **_kwargs):
            self.stdout = iter(["no timing data\n"])

        def wait(self):
            return 0

    monkeypatch.setattr(evidence_capture.subprocess, "Popen", IncompleteProcess)
    assert evidence_capture.capture_timing(tmp_path, []) == 1
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["complete"] is False
    assert result["timings_sha256"] is None
    assert "validation_error" in result
    assert not (tmp_path / "aggregate.json").exists()


def test_timing_capture_retains_failed_partial_run(tmp_path, monkeypatch):
    (tmp_path / "provenance.json").write_text("{}")

    class FailedProcess:
        def __init__(self, command, **_kwargs):
            Path(command[command.index("-o") + 1]).write_text("partial result")
            self.stdout = iter(["timing failed\n"])

        def wait(self):
            return 42

    monkeypatch.setattr(evidence_capture.subprocess, "Popen", FailedProcess)
    assert evidence_capture.capture_timing(tmp_path, []) == 42
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["complete"] is False
    assert result["exit_code"] == 42
    assert result["timings_sha256"] == evidence_capture.digest(
        tmp_path / "timings.json"
    )
    assert "timing failed" in (tmp_path / "timing-output.txt").read_text()
    with pytest.raises(ValueError, match="timing capture is incomplete"):
        evidence_capture.verify_evidence(tmp_path)


def test_wheel_provenance_rejects_changed_installed_files(tmp_path):
    package = tmp_path / "fast_sqlparse"
    package.mkdir()
    initializer = package / "__init__.py"
    extension = package / "_native.so"
    initializer.write_bytes(b"package")
    extension.write_bytes(b"extension")
    wheel = tmp_path / "package.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("fast_sqlparse/__init__.py", b"package")
        archive.writestr("fast_sqlparse/_native.so", b"extension")
    origins = {"package": str(initializer), "extension": str(extension)}
    result = evidence_capture.wheel_provenance(wheel, origins)
    assert result["sha256"] == evidence_capture.digest(wheel)
    assert result["checked_files"] == 2
    initializer.write_bytes(b"changed")
    with pytest.raises(ValueError, match="installed file differs from wheel"):
        evidence_capture.wheel_provenance(wheel, origins)


def test_installed_wheel_check_pins_artifact_hash_and_extension_origin(
    tmp_path, monkeypatch
):
    package = tmp_path / "environment" / "site-packages" / "fast_sqlparse"
    package.mkdir(parents=True)
    initializer = package / "__init__.py"
    extension = package / "_native.so"
    initializer.write_bytes(b"package")
    extension.write_bytes(b"extension")
    wheel = tmp_path / "audited.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("fast_sqlparse/__init__.py", b"package")
        archive.writestr("fast_sqlparse/_native.so", b"extension")
    origins = {"package": str(initializer), "extension": str(extension)}
    monkeypatch.setattr(evidence_capture, "package_origins", lambda: origins)
    monkeypatch.setattr(evidence_capture, "require_installed", lambda _origins: None)

    identity = evidence_capture.verify_installed_wheel(
        wheel, evidence_capture.digest(wheel)
    )
    assert identity["origins"] == origins
    assert identity["wheel"]["checked_files"] == 2
    with pytest.raises(ValueError, match="wheel fingerprint differs"):
        evidence_capture.verify_installed_wheel(wheel, "0" * 64)

    other_package = tmp_path / "other" / "fast_sqlparse"
    other_package.mkdir(parents=True)
    other_extension = other_package / "_native.so"
    other_extension.write_bytes(b"extension")
    monkeypatch.setattr(
        evidence_capture,
        "package_origins",
        lambda: {"package": str(initializer), "extension": str(other_extension)},
    )
    with pytest.raises(ValueError, match="origin differs"):
        evidence_capture.verify_installed_wheel(wheel)
