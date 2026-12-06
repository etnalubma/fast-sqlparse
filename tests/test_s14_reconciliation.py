"""Regression checks for the final S14 evidence reconciliation."""

import runpy
from pathlib import Path

import pytest

MODULE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "benchmarks/issue-75-reconciliation-20261111/reconcile.py"
    )
)


def test_junit_mapping_preserves_parameter_delimiters():
    key = MODULE["junit_key"]("tests/test_example.py::TestClass::test_x[a::b.c]")
    assert key == (
        "benchmarks.successor-reference-0.6.1.adapted.tests.test_example.TestClass",
        "test_x[a::b.c]",
    )


@pytest.mark.parametrize(
    ("cases", "message"),
    [
        ("", "missing JUnit cases"),
        (
            '<testcase classname="suite" name="case"/>' * 2,
            "duplicate JUnit case",
        ),
        (
            '<testcase classname="suite" name="case"><failure/></testcase>',
            "failed JUnit case",
        ),
        (
            '<testcase classname="suite" name="case"><skipped/></testcase>',
            "unexpected skip",
        ),
    ],
)
def test_reconciliation_rejects_incomplete_or_failing_reports(tmp_path, cases, message):
    report = tmp_path / "report.xml"
    report.write_text(f"<testsuites><testsuite>{cases}</testsuite></testsuites>")
    with pytest.raises(ValueError, match=message):
        MODULE["load_results"](report, {("suite", "case"): "tests/test_a.py::test_a"})
