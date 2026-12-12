from pathlib import Path

import pytest

from scripts import audit_distributions


def test_audit_does_not_allow_version_override_to_bypass_project_validation():
    with pytest.raises(ValueError, match="does not match configured release version"):
        audit_distributions.audit(Path("missing.whl"), expected_version="0.2.0rc1")


@pytest.mark.parametrize(
    "archive_path",
    (
        ".pytest_cache/v/cache/nodeids",
        ".ruff_cache/0.12.0/cache.db",
        ".venv/bin/python",
        "opencode.json",
        "benchmarks/capture/raw-report.json",
    ),
)
def test_archive_audit_rejects_local_tooling_and_raw_evidence(archive_path):
    with pytest.raises(AssertionError):
        audit_distributions.validate_archive_paths({archive_path})


def test_sdist_audit_rejects_unexpected_archive_entries():
    with pytest.raises(AssertionError, match="unexpected sdist files"):
        audit_distributions.validate_sdist_inventory(
            {"README.md", "unexpected-local-file.txt"}, {"README.md"}
        )
