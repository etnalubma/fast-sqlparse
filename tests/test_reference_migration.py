from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import pytest

from benchmarks import reference_migration


def snapshot_provenance() -> dict:
    return {
        "reference": "0.6.0",
        "python": sys.version,
        "upstream_commit": reference_migration.UPSTREAM_COMMIT,
        "reference_files": reference_migration.pinned_reference_sources(
            reference_migration.ROOT
        ),
    }


def write_snapshot(path: Path, record: dict, *, provenance: dict | None = None) -> None:
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        stream.write(
            json.dumps(snapshot_provenance() if provenance is None else provenance)
            + "\n"
        )
        stream.write(json.dumps(record) + "\n")


def test_migration_retains_exact_old_new_and_accelerated_witnesses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sql = "SELECT 1; SELECT 2;"
    monkeypatch.setattr(
        reference_migration, "cases", lambda: iter([("probe", sql, "text")])
    )
    old = json.loads(json.dumps(reference_migration.observe(sql, "text")))
    old["splits"][0] = {"result": ["intentionally different historical output"]}
    snapshot = tmp_path / "old.jsonl.gz"
    write_snapshot(snapshot, {"id": "probe", "sql": sql, "mode": "text", **old})
    output = tmp_path / "report.json"
    with pytest.raises(SystemExit, match="migration differences retained"):
        reference_migration.compare(snapshot, output)
    report = json.loads(output.read_bytes())
    assert report["old_new_differences"] == 1
    assert report["public_differences"] == 0
    witness = report["witnesses"][0]
    assert witness["sql"] == sql
    assert witness["old"]["splits"][0] == old["splits"][0]
    assert witness["new"]["splits"][0] == {"result": ["SELECT 1;", "SELECT 2;"]}
    assert witness["accelerated"][0]["result"] == [["SELECT 1;", "SELECT 2;"], "native"]
    assert witness["routes"] == ["native", "native"]


def test_migration_rejects_snapshot_workload_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        reference_migration, "cases", lambda: iter([("probe", "SELECT 1;", "text")])
    )
    snapshot = tmp_path / "old.jsonl.gz"
    write_snapshot(snapshot, {"id": "probe", "sql": "changed", "mode": "text"})
    with pytest.raises(ValueError, match="snapshot workload drift"):
        reference_migration.compare(snapshot, tmp_path / "report.json")


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("reference", None),
        ("reference", "0.6.1"),
        ("upstream_commit", None),
        ("upstream_commit", "WRONG-COMMIT"),
        ("reference_files", None),
        ("python", None),
        ("python", ""),
    ],
)
def test_migration_rejects_missing_or_incompatible_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, field: str, replacement: str | None
) -> None:
    header = snapshot_provenance()
    if replacement is None:
        del header[field]
    else:
        header[field] = replacement
    snapshot = tmp_path / "old.jsonl.gz"
    write_snapshot(snapshot, {}, provenance=header)
    # No observations need comparison to expose invalid provenance.
    monkeypatch.setattr(reference_migration, "cases", lambda: iter(()))
    output = tmp_path / "report.json"
    with pytest.raises(ValueError, match=f"snapshot {field} provenance"):
        reference_migration.compare(snapshot, output)
    assert not output.exists()


@pytest.mark.parametrize("mutation", ["wrong-hash", "missing-file", "extra-file"])
def test_migration_requires_exact_pinned_source_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    header = snapshot_provenance()
    files = header["reference_files"]
    if mutation == "wrong-hash":
        files["lexer.py"] = "WRONG-HASH"
    elif mutation == "missing-file":
        del files["keywords.py"]
    else:
        files["unverified.py"] = "unexpected-source"
    snapshot = tmp_path / "old.jsonl.gz"
    write_snapshot(snapshot, {}, provenance=header)
    monkeypatch.setattr(reference_migration, "cases", lambda: iter(()))
    output = tmp_path / "report.json"
    with pytest.raises(ValueError, match="snapshot reference_files provenance drift"):
        reference_migration.compare(snapshot, output)
    assert not output.exists()


def test_baseline_output_retains_lone_surrogate_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import acceptance

    output = tmp_path / "baseline.json"
    report = {
        "batch_summary": {},
        "verification_summary": {},
        "native_acceptance": "passed",
        "batch_failures": [],
        "verification": [{"sql": "SELECT '\ud800';", "backend": "reference"}],
    }
    monkeypatch.setattr(acceptance, "baseline", lambda **kwargs: report)
    monkeypatch.setattr("sys.argv", ["acceptance", "baseline", "--output", str(output)])
    acceptance.main()
    assert (
        json.loads(output.read_text(encoding="utf-8"))["verification"]
        == report["verification"]
    )
