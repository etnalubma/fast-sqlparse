"""Only exact source-hash scanner findings can be classified."""

import hashlib

from benchmarks.evidence_scan_audit import classify


def test_classification_requires_rule_path_field_value_and_source_hash(tmp_path):
    source = b"def retained():\n    return True\n"
    source_hash = hashlib.sha256(source).hexdigest()
    source_file = tmp_path / "source.py"
    source_file.write_bytes(source)
    archive = tmp_path / "archive"
    archive.mkdir()
    report = archive / "report.json"
    report.write_text(f'    "source.py": "{source_hash}",\n')
    changed = archive / "changed.json"
    changed.write_text(f'    "source.py": "{"0" * 64}",\n')
    unrelated = archive / "unrelated.json"
    unrelated.write_text(f'    "other": "{source_hash}",\n')
    report_other = archive / "report-other-field.json"
    report_other.write_text(f'    "other": "{source_hash}",\n')
    known = {source_hash: ["python/source.py"]}

    exact = {"RuleID": "generic-api-key", "File": "report.json", "StartLine": 1}
    accepted = classify(
        [exact], archive, known, "report.json", "source.py", {source_hash}
    )
    assert accepted["passed"] is True
    assert accepted["verified_source_hashes"][0]["field"] == "source.py"

    controls = [
        {**exact, "File": "changed.json"},
        {**exact, "File": "unrelated.json"},
        {**exact, "File": "report-other-field.json"},
        {**exact, "RuleID": "another-rule"},
        {**exact, "File": "../outside"},
        {**exact, "File": "report.json", "StartLine": 2},
    ]
    rejected = classify(
        controls, archive, known, "report.json", "source.py", {source_hash}
    )
    assert rejected["passed"] is False
    assert len(rejected["unclassified"]) == len(controls)
