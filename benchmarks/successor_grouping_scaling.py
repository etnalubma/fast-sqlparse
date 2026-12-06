"""Diagnostic paired timing for the owned parser's wide/deep tree scaling.

This is a compatibility-preflighted local diagnostic, not an acceptance timing
protocol or a performance claim. It compares the pinned reference and owned
parser on the same deterministic inputs and prints every sample.
"""

from __future__ import annotations

import platform
import statistics
import time

import sqlparse

import fast_sqlparse


def _shape(token):
    return (
        type(token).__name__,
        tuple(token.ttype) if token.ttype is not None else None,
        token.value,
        tuple(_shape(child) for child in token.tokens) if token.is_group else None,
    )


def _sql(family, size):
    if family == "wide":
        return "SELECT " + ", ".join(f"c{index}" for index in range(size)) + " FROM t"
    return "SELECT " + "(" * size + "1" + ")" * size


def _median_parse(parser, text, repeats=5):
    samples = []
    for _ in range(repeats):
        started = time.perf_counter()
        parser(text)
        samples.append(time.perf_counter() - started)
    return statistics.median(samples), samples


def main():
    print(f"Python: {platform.python_version()} ({platform.platform()})")
    print(f"Reference: sqlparse {sqlparse.__version__}; samples per route: 5")
    for family, sizes in (("wide", (100, 500, 1000, 2000)),
                          ("deep", (10, 25, 50, 90))):
        for size in sizes:
            text = _sql(family, size)
            owned = fast_sqlparse.parse(text)
            reference = sqlparse.parse(text)
            if [_shape(item) for item in owned] != [
                _shape(item) for item in reference
            ]:
                raise SystemExit(f"recursive shape mismatch: {family} n={size}")
            owned_median, owned_samples = _median_parse(fast_sqlparse.parse, text)
            reference_median, reference_samples = _median_parse(
                sqlparse.parse, text
            )
            print(
                f"{family} n={size} bytes={len(text.encode('utf-8'))} "
                f"owned_median_s={owned_median:.6f} "
                f"reference_median_s={reference_median:.6f} "
                f"ratio={owned_median / reference_median:.2f} "
                f"owned_samples={owned_samples} "
                f"reference_samples={reference_samples}"
            )


if __name__ == "__main__":
    main()
