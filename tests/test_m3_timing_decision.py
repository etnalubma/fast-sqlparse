"""Performance decisions must reject incomplete evidence and drifting controls."""

import json

import pytest

from benchmarks import m3_b_formatting as formatting


def sequence(tmp_path, *, control_ratio=1.0):
    manifest, raw = formatting.read_manifest()
    cases = manifest["bundles"]["primary_reindent_upper"]["cases"]
    specs = {item["id"]: item for item in manifest["cases"]}
    paths = []
    for index, backend in enumerate(("owned", "candidate", "owned", "owned",
                                     "candidate", "owned")):
        measurements = []
        for case in cases:
            family = specs[case]["family"]
            duration = (0.75 if family in ("multi_statement", "wide_statement")
                        else 1.0) if backend == "candidate" else 1.0
            if index in (2, 3):
                duration *= control_ratio
            route = "native" if backend == "candidate" else "owned"
            measurements.append({
                "case": case, "family": family, "input_sha256": case,
                "options": manifest["primary_options"], "output_sha256": "same",
                "route": {"backend": route}, "samples_seconds": [duration] * 7,
            })
        report = {
            "mode": "timing", "backend": backend, "run_id": str(index),
            "fingerprints": {"build_profile": "release"},
            "manifest_sha256": formatting.digest(raw),
            "environment": {"cpu_affinity": [2]}, "measurements": measurements,
        }
        path = tmp_path / f"run-{index}.json"
        path.write_text(json.dumps(report))
        paths.append(path)
    return paths, manifest


def test_gain_is_inconclusive_when_unchanged_controls_drift(tmp_path):
    paths, manifest = sequence(tmp_path, control_ratio=1.2)
    report = formatting.timing_decision(paths, manifest)
    assert report["gain_gate_pass"] and report["regression_gate_pass"]
    assert not report["controls_stable"]
    assert report["timing_outcome"] == "inconclusive"


@pytest.mark.parametrize("alteration", ["missing_case", "changed_build", "bad_sample"])
def test_decision_rejects_incomplete_or_incompatible_evidence(tmp_path, alteration):
    paths, manifest = sequence(tmp_path)
    report = json.loads(paths[1].read_text())
    if alteration == "missing_case":
        report["measurements"].pop()
    elif alteration == "changed_build":
        report["fingerprints"]["extension_sha256"] = "other"
    else:
        report["measurements"][0]["samples_seconds"][0] = -1
    paths[1].write_text(json.dumps(report))
    with pytest.raises(ValueError):
        formatting.timing_decision(paths, manifest)


def test_numeric_gain_without_native_processing_cannot_pass(tmp_path):
    paths, manifest = sequence(tmp_path)
    report = json.loads(paths[1].read_text())
    for case in report["measurements"]:
        case["route"]["backend"] = "owned"
    paths[1].write_text(json.dumps(report))
    with pytest.raises(ValueError, match="no native processing"):
        formatting.timing_decision(paths, manifest)
