"""Audit secret-scan findings against exact retained source bytes."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

FIELD_VALUE = re.compile(r'\s*"([^"]+)":\s*"([0-9a-f]{64})",?\s*')


def source_hashes(roots: list[Path]) -> dict[str, list[str]]:
    known: dict[str, list[str]] = defaultdict(list)
    for root in roots:
        if not root.is_dir() or root.is_symlink():
            raise ValueError(f"source root must be a real directory: {root}")
        for path in sorted(root.rglob("*.py")):
            if path.is_symlink():
                raise ValueError(f"source contains a symbolic link: {path}")
            relative = path.relative_to(root).as_posix()
            value = hashlib.sha256(path.read_bytes()).hexdigest()
            known[value].append(f"{root.name}/{relative}")
    return dict(known)


def classify(
    findings: list[dict],
    archive: Path,
    known: dict[str, list[str]],
    report_path: str,
    field: str,
    digests: set[str],
) -> dict:
    records = []
    unknown = []
    for finding in findings:
        try:
            relative = finding["File"]
            path = archive / relative
            if path.is_symlink() or not path.resolve().is_relative_to(
                archive.resolve()
            ):
                raise ValueError("finding path escapes archive")
            lines = path.read_text(encoding="utf-8").splitlines()
            line_number = finding["StartLine"]
            line = lines[line_number - 1]
            match = FIELD_VALUE.fullmatch(line)
        except (KeyError, IndexError, TypeError, OSError, ValueError):
            match = None
            line_number = finding.get("StartLine")
            relative = finding.get("File")
        if (
            finding.get("RuleID") == "generic-api-key"
            and relative == report_path
            and match
            and match.group(1) == field
            and match.group(2) in known
            and match.group(2) in digests
        ):
            records.append(
                {
                    "rule": finding["RuleID"],
                    "file": relative,
                    "line": line_number,
                    "field": match.group(1),
                    "sha256": match.group(2),
                    "source": known[match.group(2)],
                }
            )
        else:
            unknown.append(
                {
                    "rule": finding.get("RuleID"),
                    "file": relative,
                    "line": line_number,
                    "field": match.group(1) if match else "unverified",
                }
            )
    return {"findings": len(findings), "verified_source_hashes": records,
            "unclassified": unknown, "passed": not unknown}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--source", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report-path", required=True)
    parser.add_argument("--field", required=True)
    parser.add_argument("--digest", action="append", required=True)
    args = parser.parse_args(argv)
    try:
        findings = json.loads(args.report.read_text(encoding="utf-8"))
        if not isinstance(findings, list):
            raise ValueError("scanner report must be a JSON list")
        result = classify(
            findings,
            args.archive,
            source_hashes(args.source),
            args.report_path,
            args.field,
            set(args.digest),
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        print(f"evidence scan audit: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
