from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from benchmarks import successor_tests


def test_generation_failure_preserves_existing_artifacts(tmp_path, monkeypatch):
    destination = tmp_path / "successor-reference-0.6.1"
    destination.mkdir()
    marker = destination / "source-adoption.json"
    marker.write_text("existing artifact\n")
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        successor_tests.generate(destination)

    assert marker.read_text() == "existing artifact\n"


def test_failed_generation_leaves_no_destination(tmp_path, monkeypatch):
    destination = tmp_path / "new"

    def fail_build(*_args):
        raise RuntimeError("simulated build failure")

    monkeypatch.setattr(successor_tests, "_build_artifacts", fail_build)
    with pytest.raises(RuntimeError, match="simulated build failure"):
        successor_tests.generate(destination)
    assert not destination.exists()


def test_python_adaptation_preserves_unmodified_source_layout():
    source = (
        b"sqlparse.format('select 1')\n"
        b"combined = 'first' \\\n"
        b"    'second'\n"
    )

    assert successor_tests._adapt_python(source) == (
        b"fast_sqlparse.format('select 1')\n"
        b"combined = 'first' \\\n"
        b"    'second'\n"
    )


def test_manifest_check_detects_changed_reference_copy(tmp_path, monkeypatch):
    destination = tmp_path / "successor-reference-0.6.1"
    shutil.copytree(successor_tests.DESTINATION, destination)
    source_copy = destination / "upstream/sqlparse/lexer.py"
    source_copy.write_text("changed source\n")
    monkeypatch.setattr(successor_tests, "DESTINATION", destination)

    with pytest.raises(ValueError, match="source hash mismatch"):
        successor_tests.verify()


def test_manifest_check_detects_wrong_reference_identity(tmp_path, monkeypatch):
    destination = tmp_path / "successor-reference-0.6.1"
    shutil.copytree(successor_tests.DESTINATION, destination)
    manifest_path = destination / "source-adoption.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["reference_commit"] = "0" * 40
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(successor_tests, "DESTINATION", destination)

    with pytest.raises(ValueError, match="pinned reference identity"):
        successor_tests.verify()


def test_manifest_check_detects_wrong_owned_hash(tmp_path, monkeypatch):
    destination = tmp_path / "successor-reference-0.6.1"
    shutil.copytree(successor_tests.DESTINATION, destination)
    manifest_path = destination / "source-adoption.json"
    manifest = json.loads(manifest_path.read_text())
    entry = next(
        item for item in manifest["source_mapping"]
        if item["owned_path"] == "python/fast_sqlparse/sql.py"
    )
    entry["owned_sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(successor_tests, "DESTINATION", destination)

    with pytest.raises(ValueError, match="owned source hash mismatch"):
        successor_tests.verify()


@pytest.mark.parametrize("remove_all", [False, True])
def test_manifest_check_rejects_omitted_owned_sources(
    tmp_path, monkeypatch, remove_all
):
    destination = tmp_path / "successor-reference-0.6.1"
    shutil.copytree(successor_tests.DESTINATION, destination)
    manifest_path = destination / "source-adoption.json"
    manifest = json.loads(manifest_path.read_text())
    omitted = (
        set(manifest["runtime_owned_files"])
        if remove_all
        else {"python/fast_sqlparse/sql.py"}
    )
    manifest["runtime_owned_files"] = [
        path for path in manifest["runtime_owned_files"] if path not in omitted
    ]
    for entry in manifest["source_mapping"]:
        if entry["owned_path"] in omitted:
            entry.pop("owned_sha256")
            entry["local_modifications"] = "not adopted yet"
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(successor_tests, "DESTINATION", destination)

    with pytest.raises(ValueError, match="unlisted owned source"):
        successor_tests.verify()


def test_manifest_check_rejects_modified_test_even_with_updated_hashes(
    tmp_path, monkeypatch
):
    destination = tmp_path / "successor-reference-0.6.1"
    shutil.copytree(successor_tests.DESTINATION, destination)
    relative = "tests/test_split.py"
    upstream = destination / "upstream" / relative
    raw = upstream.read_bytes().replace(
        b"assert len(stmts) == 2", b"assert len(stmts) == 9", 1
    )
    upstream.write_bytes(raw)
    adapted = successor_tests._adapt_python(raw)
    (destination / "adapted" / relative).write_bytes(adapted)
    manifest_path = destination / "source-adoption.json"
    manifest = json.loads(manifest_path.read_text())
    entry = next(item for item in manifest["test_files"] if item["path"] == relative)
    entry["upstream_sha256"] = successor_tests.sha256(raw)
    entry["adapted_sha256"] = successor_tests.sha256(adapted)
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(successor_tests, "DESTINATION", destination)

    with pytest.raises(ValueError, match="upstream test differs from archive"):
        successor_tests.verify()


def test_regression_cases_have_stage_applicability():
    ledger = Path(successor_tests.DESTINATION / "adaptation-ledger.json")
    cases = json.loads(ledger.read_text())["cases"]
    assert len(cases) == successor_tests.BASELINE_COUNT
    assert all(case["stages"] for case in cases)
    assert all("S2+" not in case["stages"] for case in cases)
    assert all(
        not any(stage.startswith("cross-surface") for stage in case["stages"])
        for case in cases
    )


@pytest.mark.parametrize(
    ("node_id", "expected"),
    [
        ("tests/test_split.py::test_split_semicolon", ["S5-S6"]),
        ("tests/test_split.py::test_split_stream", ["S5-S6"]),
        ("tests/test_split.py::test_split_simple", ["split-preservation"]),
        ("tests/test_tokenize.py::test_parse_identifiers[foo]", ["S5-S6"]),
        ("tests/test_tokenize.py::test_token_str", ["S2"]),
        ("tests/test_tokenize.py::test_tokenize_simple", ["S3"]),
    ],
)
def test_mixed_files_assign_stage_by_case(node_id, expected):
    root = successor_tests.DESTINATION / "upstream"
    assert successor_tests._stages(node_id, root) == expected
