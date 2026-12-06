"""Issue #130 diagnosis keeps worker allocation and conclusions deterministic."""

import struct

import pytest

from benchmarks import m3_control_drift as drift


def records(*, baseline_ratio=1.0, instrumented_ratio=1.0):
    rows = []
    for phase, ratio in (
        ("baseline", baseline_ratio), ("instrumented", instrumented_ratio)
    ):
        for case in drift.CASES:
            for round_index in range(1, drift.ROUNDS + 1):
                for worker_index, median in enumerate((1.0, ratio), start=1):
                    rows.append({
                        "phase": phase,
                        "case": case,
                        "round": round_index,
                        "worker": worker_index,
                        "worker_report": {
                            "median_seconds": median,
                            "median_cpu_over_wall": 1.0,
                            "gc_duration_observed": phase == "instrumented",
                            "samples": [{
                                "gc_pause_seconds": [0.001],
                                "sibling_busy": 0.0,
                                "host_before": {},
                                "host_after": {},
                                "perf_counters": {"cycles": {
                                    "count": 10,
                                    "running_fraction": 1.0,
                                }},
                            }],
                        },
                    })
    return rows


def test_analysis_marks_stable_baseline_as_not_reproduced():
    result = drift.analyze_records(records())
    assert result["outcome"] == "not-reproduced"
    assert result["baseline_controls_stable"]
    assert result["instrumented_controls_stable"]
    assert len(
        result["control_pairs"]["baseline/real_casewhen_procedure_4"]["round_pairs"]
    ) == 2
    assert len(
        result["control_pairs"]["baseline/real_casewhen_procedure_4"]["workers"]
    ) == 4


def test_analysis_narrows_drift_when_instrumented_controls_stabilize():
    result = drift.analyze_records(records(baseline_ratio=1.2))
    assert result["outcome"] == "cause-narrowed"
    assert not result["baseline_controls_stable"]
    assert result["instrumented_controls_stable"]


def test_analysis_does_not_conclude_when_both_phases_drift():
    result = drift.analyze_records(
        records(baseline_ratio=1.2, instrumented_ratio=1.2)
    )
    assert result["outcome"] == "inconclusive"


def test_analysis_rejects_missing_worker():
    with pytest.raises(ValueError, match="incomplete workers"):
        drift.analyze_records(records()[:-1])


def test_protocol_v2_freezes_sixteen_worker_allocation():
    expected_workers = (
        len(drift.CASES) * drift.ROUNDS * drift.WORKERS_PER_ROUND
        * len(drift.PHASES)
    )
    assert expected_workers == 16


def test_perf_parser_preserves_unavailable_and_scaled_rows():
    parsed = drift.parse_perf(
        "<not counted>,,instructions\n1,12.5%,cycles\n"
    )
    assert parsed["events"]["instructions"]["unavailable"]
    assert parsed["events"]["cycles"]["runtime_percent"] == "12.5%"


def test_gc_pause_observer_records_duration_when_collection_occurs():
    import gc

    _result, sample = drift.timing.batch(
        lambda: gc.collect(), 1, gc_duration=True
    )
    assert "gc_pause_seconds" in sample
    assert sample["gc_pause_seconds"]
    assert all(value >= 0 for value in sample["gc_pause_seconds"])


def test_timed_out_worker_retains_partial_output_and_failure(tmp_path, monkeypatch):
    class Process:
        returncode = -9

        def __init__(self, *args, **kwargs):
            pass

        def communicate(self, timeout=None):
            if timeout:
                raise drift.subprocess.TimeoutExpired("worker", timeout)
            return "partial stdout", "partial stderr"

        def kill(self):
            pass

    monkeypatch.setattr(drift.subprocess, "Popen", Process)
    with pytest.raises(TimeoutError, match="timed out"):
        drift.run_worker(
            tmp_path, "worker", ["python", "-c", "pass"], timeout_seconds=1
        )
    assert (tmp_path / "worker.stdout.txt").read_text() == "partial stdout"
    assert (tmp_path / "worker.stderr.txt").read_text() == "partial stderr"
    assert (tmp_path / "worker.failure.json").exists()


def test_perf_counter_batch_values_include_multiplex_scaling(monkeypatch):
    from benchmarks import perf_counters

    monkeypatch.setattr(perf_counters, "_open_event", lambda _name: 10)
    monkeypatch.setattr(perf_counters, "fcntl_ioctl", lambda *_args: None)
    monkeypatch.setattr(
        perf_counters.os,
        "read",
        lambda *_args: struct.pack("=QQQ", 5, 100, 50),
    )
    monkeypatch.setattr(perf_counters.os, "close", lambda _fd: None)
    with perf_counters.CounterSet(("cycles",)) as counters:
        counters.start()
        sample = counters.stop()["cycles"]
    assert sample == {
        "count": 5,
        "time_enabled_ns": 100,
        "time_running_ns": 50,
        "scaled_count": 10.0,
        "running_fraction": 0.5,
    }


def test_supervisor_preserves_existing_cpu_limits_when_reserving_siblings():
    originals = {
        "user.slice": {"EffectiveCPUs": "0-15"},
        "system.slice": {"EffectiveCPUs": "0-7"},
        "init.scope": {"EffectiveCPUs": "0-15"},
    }
    assert drift.restricted_cpu_sets(originals, {2, 10}) == {
        "user.slice": set(range(16)) - {2, 10},
        "system.slice": set(range(8)) - {2},
        "init.scope": set(range(16)) - {2, 10},
    }


def test_worker_unit_is_normal_user_scoped_perf_and_cpu_2():
    command = drift._service_worker_command(
        drift.ROOT / "reports/evidence/sample",
        "fastsqlparse-issue130-test.slice",
        "maintainer", "maintainer", "fastsqlparse-issue130-worker-test",
        "/usr/bin:/bin",
    )
    assert "--property=User=maintainer" in command
    assert "--property=AmbientCapabilities=CAP_PERFMON" in command
    assert "--property=CapabilityBoundingSet=CAP_PERFMON" in command
    assert "--property=AllowedCPUs=2" in command
    assert "--property=CPUAffinity=2" in command
    assert "--setenv=PATH=/usr/bin:/bin" in command
    assert command[-3:] == [
        "capture", "--output-dir",
        str(drift.ROOT / "reports/evidence/sample/capture"),
    ]


def test_cleanup_stops_worker_before_restoring_host(monkeypatch, tmp_path):
    sequence = []

    class Completed:
        returncode = 0

    monkeypatch.setattr(
        drift.subprocess, "run",
        lambda *args, **kwargs: (sequence.append("stop") or Completed()),
    )
    monkeypatch.setattr(
        drift, "restore_host_state",
        lambda *_args: (sequence.append("restore") or {"restored": True}),
    )
    result = drift.emergency_cleanup(
        tmp_path / "state.json", tmp_path / "receipt.json", "worker-unit"
    )
    assert sequence == ["stop", "restore"]
    assert result["restored"]


def test_supervisor_command_has_finally_service_and_stop_post_cleanup(tmp_path):
    command = drift._supervisor_command(
        tmp_path, tmp_path / "state.json", "fastsqlparse-issue130-test.slice",
        "fastsqlparse-issue130-test", "fastsqlparse-issue130-worker-test",
        "maintainer", "maintainer", "/usr/bin:/bin", online_cpus="0-15",
    )
    assert "sudo" in command
    assert "--wait" in command
    assert "--property=KillMode=control-group" in command
    assert any(
        argument.startswith("--property=ExecStopPost=")
        and "cleanup" in argument
        and "restoration-stop-post.json" in argument
        for argument in command
    )
    assert "service" in command
    assert "--worker-unit" in command
    assert "--worker-path" in command
