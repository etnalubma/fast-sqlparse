from __future__ import annotations

import fast_sqlparse


def assert_native_split_matches(sql: str, strip: bool, expected: list[str]) -> None:
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == expected
    assert backend == "native"
