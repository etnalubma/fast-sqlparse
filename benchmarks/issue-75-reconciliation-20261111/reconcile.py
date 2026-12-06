"""Reconcile the retained S14 JUnit reports with the historical node ledger."""

from __future__ import annotations

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = Path(__file__).resolve().parent
LEDGER = ROOT / "benchmarks/successor-reference-0.6.1/adaptation-ledger.json"
VERSIONS = ("310", "311", "312", "313", "314")
# Pytest's JUnit XML does not mark non-strict XPASS as distinct from PASS.
# Each actual -rX run separately identified this node; see the evidence README.
XPASS = "tests/test_regressions.py::test_issue484_comments_and_newlines"
PREFIX = "benchmarks.successor-reference-0.6.1.adapted."


def junit_key(node_id: str) -> tuple[str, str]:
    """Map a pytest node ID to JUnit classname/name, preserving parameter IDs."""
    stem, bracket, parameter = node_id.partition("[")
    path, *selectors = stem.split("::")
    module = path.removesuffix(".py").replace("/", ".")
    classname = ".".join((PREFIX + module, *selectors[:-1]))
    return classname, selectors[-1] + bracket + parameter


def load_results(path: Path, expected: dict[tuple[str, str], str]) -> dict[str, str]:
    root = ET.parse(path).getroot()
    outcomes: dict[str, str] = {}
    for testcase in root.findall(".//testcase"):
        key = (testcase.get("classname", ""), testcase.get("name", ""))
        if key not in expected:
            raise ValueError(f"unexpected JUnit case in {path}: {key}")
        node_id = expected[key]
        if node_id in outcomes:
            raise ValueError(f"duplicate JUnit case in {path}: {node_id}")
        skipped = testcase.find("skipped")
        if testcase.find("failure") is not None or testcase.find("error") is not None:
            raise ValueError(f"failed JUnit case in {path}: {node_id}")
        if skipped is not None:
            if skipped.get("type") != "pytest.xfail":
                raise ValueError(f"unexpected skip in {path}: {node_id}")
            outcome = "xfail"
        else:
            outcome = "xpass" if node_id == XPASS else "passed"
        outcomes[node_id] = outcome
    if set(outcomes) != set(expected.values()):
        missing = sorted(set(expected.values()) - set(outcomes))
        raise ValueError(f"missing JUnit cases in {path}: {missing}")
    if Counter(outcomes.values()) != {"passed": 537, "xfail": 2, "xpass": 1}:
        raise ValueError(
            f"unexpected outcome counts in {path}: {Counter(outcomes.values())}"
        )
    return outcomes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a fresh path")
    ledger_raw = LEDGER.read_bytes()
    ledger = json.loads(ledger_raw)
    cases = ledger["cases"]
    keys = {
        junit_key(case["adapted_node_id"]): case["adapted_node_id"] for case in cases
    }
    if len(cases) != 540 or len(keys) != 540 or len(set(keys.values())) != 540:
        raise ValueError("baseline-to-JUnit mapping is not one-to-one for 540 nodes")
    if any(case["baseline_node_id"] != case["adapted_node_id"] for case in cases):
        raise ValueError("unexpected baseline/adapted node mapping")
    reports = {version: EVIDENCE / f"cpython-{version}.xml" for version in VERSIONS}
    results = {version: load_results(path, keys) for version, path in reports.items()}
    report = {
        "baseline_ledger": str(LEDGER.relative_to(ROOT)),
        "baseline_ledger_sha256": hashlib.sha256(ledger_raw).hexdigest(),
        "reference_version": ledger["reference_version"],
        "reference_outcomes": (
            "See the separately retained issue-50 reference baseline; "
            "these are successor reruns."
        ),
        "junit_sha256": {
            version: hashlib.sha256(path.read_bytes()).hexdigest()
            for version, path in reports.items()
        },
        "xpass_note": (
            "JUnit represents non-strict XPASS as PASS; the xpass node was "
            "identified by pytest -rX on each interpreter."
        ),
        "final_test_applicability": (
            "All 540 adapted tests were included; no test was deselected. "
            "Surface exclusions are documented separately in the S14 report."
        ),
        "cases": [
            {
                "baseline_node_id": case["baseline_node_id"],
                "adapted_node_id": case["adapted_node_id"],
                "historical_stages": case["stages"],
                "final_applicability": "included",
                "outcomes": {
                    version: results[version][case["adapted_node_id"]]
                    for version in VERSIONS
                },
            }
            for case in cases
        ],
    }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=True)
        output.write("\n")
    print(
        f"Reconciled {len(cases)} nodes across {len(VERSIONS)} reports: {args.output}"
    )


if __name__ == "__main__":
    main()
