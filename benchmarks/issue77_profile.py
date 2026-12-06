"""Profile complete owned parse calls on a fixed, bounded set of SQL shapes."""

from __future__ import annotations

import argparse
import cProfile
import hashlib
import json
import platform
import pstats
import statistics
import subprocess
import sys
import time
from pathlib import Path

import sqlparse

import fast_sqlparse

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "short": "SELECT a, b FROM t WHERE a = 1;",
    "unicode": "SELECT café, '🐙;漢字', e\u0301 FROM 表; -- fin\nSELECT 'á';",
    "multi": "SELECT a, b FROM tab WHERE a = 123;\n" * 120,
    "wide": "SELECT " + ", ".join(f"c{i}" for i in range(300)) + " FROM tab;",
    "nested": "SELECT " + "(" * 40 + "1" + ")" * 40 + ";",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(token):
    return [
        type(token).__name__,
        str(token.ttype),
        token.value,
        [tree(child) for child in token.tokens] if token.is_group else None,
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    package = Path(fast_sqlparse.__file__).resolve().parent
    extension = Path(fast_sqlparse._native.__file__).resolve()
    if not package.is_relative_to(ROOT) or not extension.is_relative_to(ROOT):
        raise SystemExit("package and extension must belong to this checkout")
    report = {
        "command": sys.argv,
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "reference_version": sqlparse.__version__,
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "package": str(package),
        "extension": str(extension),
        "extension_sha256": sha(extension),
        "build_profile": "release (built with maturin develop --locked --release)",
        "source_sha256": {
            str(path.relative_to(ROOT)): sha(path)
            for path in sorted(package.rglob("*.py"))
        },
        "harness_sha256": sha(Path(__file__)),
        "cases": {},
    }
    for name, text in CASES.items():
        expected = [tree(item) for item in sqlparse.parse(text)]
        actual = [tree(item) for item in fast_sqlparse.parse(text)]
        if actual != expected:
            raise SystemExit(f"reference tree mismatch: {name}")
        samples = []
        for _ in range(9):
            start = time.perf_counter_ns()
            fast_sqlparse.parse(text)
            samples.append(time.perf_counter_ns() - start)
        profile = cProfile.Profile()
        profile.enable()
        for _ in range(10):
            fast_sqlparse.parse(text)
        profile.disable()
        stats = pstats.Stats(profile)
        entries = sorted(
            (
                (filename, line, function, cc, nc, tt, ct)
                for (filename, line, function), (
                    cc,
                    nc,
                    tt,
                    ct,
                    _,
                ) in stats.stats.items()
            ),
            key=lambda row: row[5],
            reverse=True,
        )
        categories = {}
        for filename, _, _, _, _, exclusive, _ in entries:
            label = (
                Path(filename).name
                if filename.startswith(str(package))
                else "other/builtins"
            )
            categories[label] = categories.get(label, 0.0) + exclusive
        report["cases"][name] = {
            "sql": text,
            "input_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "bytes": len(text.encode()),
            "statements": len(actual),
            "reference_tree_equal": True,
            "route": "owned Python lexer, splitter and grouping",
            "elapsed_ns": samples,
            "median_ns": statistics.median(samples),
            "profile_calls": 10,
            "profile_total_seconds": stats.total_tt,
            "exclusive_seconds_by_file": categories,
            "top_exclusive_functions": entries[:30],
        }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=True)
        output.write("\n")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
