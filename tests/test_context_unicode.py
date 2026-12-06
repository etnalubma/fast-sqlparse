from __future__ import annotations

import random

import pytest
import sqlparse

import fast_sqlparse
from benchmarks.verification import verification_cases


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT.foo, foo.SELECT, SELECT . foo, SELECT.foo()",
        "SELECT .03, SELECT(1), AS(1), CASE(1), foo.$1, é.SELECT, SELECTé.foo",
        "SELECT value FROM left_table LEFT OUTER JOIN right_table ON 1=1;",
        "LEFT OUTER JOIN RIGHT STRAIGHT JOIN FULL INNER JOIN",
        # The ordered reference regex does not allow two modifiers.
        "LEFT OUTER STRAIGHT JOIN",
        "SELECT value FROM a NATURAL JOIN b UNION ALL SELECT value FROM c;",
        "CREATE OR REPLACE VIEW v AS SELECT * FROM t;",
        "END\tIF IF\nNOT EXISTS NOT NULL",
        "ASC NULLS LAST DESC NULLS FIRST NULLS FIRST",
        "DOUBLE  PRECISION GROUP\tBY ORDER\nBY PRIMARY KEY HANDLER FOR",
        "GO 2 GO\t12 GO ٢",
        "LATERAL VIEW EXPLODE(x) NOT REGEXP BINARY",
        "unıon all NOT lıke",  # Python IGNORECASE's dotless-I behavior.
        "AT TIME ZONE 'UTC' WITH' TIME ZONE 'Europe/Paris'",
        "foo LIKE bar NOT ILIKE baz REGEXP BINARY",
        "SELECT café, 名, \u200b, \x00, 'é\x00;';",
        "SELECT $🙂$; $é$quoted $é$;",
        "ſelect Key, İd, ıd, éSELECT, SELECTé, 名称 FROM café;",
        "SELECT 1",  # NBSP remains a Python-compatible whitespace token.
        "SELECT\x1c1\x1fFROM\tt",
        "$_x$a;b$_x$; SELECT 2;",
        "SELECT .٢",
        "caſe(1)",
        "ſtraight join",
        "ınner join",
        "×(1)",
        "AT TIME ZONE'UTC'",
        "GO  2",
        "foo.bar#baz",
        "IN$foo",
        "0x1LEFT JOIN",
    ],
)
def test_context_compound_unicode_canonical_tokens(sql: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT a.member FROM left_table LEFT OUTER JOIN right_table "
        "ON a.id=b.id; SELECT 2;",
        "SELECT café, 名 FROM t; SELECT 2;",
        "SELECT value FROM a NATURAL JOIN b UNION ALL SELECT value FROM c;",
        "SELECT 'é\x00;'; SELECT 2;",
        "$_x$a;b$_x$; SELECT 2;",
    ],
)
def test_supported_context_compound_unicode_split_and_native_route(
    sql: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


def test_generated_context_and_unicode_token_sequences() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    atoms = (
        "SELECT",
        "foo",
        "é",
        "名",
        "ſelect",
        "Key",
        "🙂",
        "\x00",
        ".",
        "(",
        ")",
        "LEFT",
        "OUTER",
        "JOIN",
        "END",
        "IF",
        "ASC",
        "NULLS",
        "LAST",
        "GO",
        "٢",
        "?",
        ":name",
        "%s",
        "'x;--é'",
        "/* delimiter */",
        "-- line\n",
        "\u200b",
    )
    for seed in (12012, 21201):
        rng = random.Random(seed)
        for case in range(128):
            sql = " ".join(rng.choice(atoms) for _ in range(12))
            assert fast_sqlparse._tokenize_native(sql) == list(
                sqlparse.lexer.tokenize(sql)
            ), (
                seed,
                case,
                sql,
            )


def test_context_compound_boundary_matrix() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    phrases = (
        "LEFT JOIN",
        "LEFT OUTER JOIN",
        "END IF",
        "END",
        "IF NOT EXISTS",
        "NOT NULL",
        "ASC NULLS FIRST",
        "UNION ALL",
        "CREATE OR REPLACE",
        "DOUBLE PRECISION",
        "GROUP BY",
        "ORDER BY",
        "PRIMARY KEY",
        "HANDLER FOR",
        "GO 2",
        "LATERAL VIEW EXPLODE",
        "NOT LIKE",
        "REGEXP BINARY",
        "AT TIME ZONE 'UTC'",
        "ſTRAIGHT JOIN",
        "ınner JOIN",
    )
    for phrase in phrases:
        for gap in (" ", "  ", "\t", "\r\n", "\u00a0", "\x1c"):
            for prefix in ("", "0x1", ".", "foo."):
                for suffix in ("", "x", "(", "#tail", "$tail"):
                    sql = prefix + phrase.replace(" ", gap) + suffix
                    assert fast_sqlparse._tokenize_native(sql) == list(
                        sqlparse.lexer.tokenize(sql)
                    ), repr(sql)


def test_context_identifier_boundary_matrix() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    for word in (
        "SELECT",
        "CASE",
        "IN",
        "VALUES",
        "USING",
        "FROM",
        "AS",
        "caſe",
        "uſing",
        "ſelect",
        "Key",
        "İd",
        "ıd",
        "×",
        "é",
        "名",
        "_name",
    ):
        for prefix in ("", ".", "foo.", ":", "@"):
            for suffix in ("(", " .٢", ".1", ".x", "#baz", "$foo", ".", "\u00a0.x"):
                sql = prefix + word + suffix
                assert fast_sqlparse._tokenize_native(sql) == list(
                    sqlparse.lexer.tokenize(sql)
                ), repr(sql)


def test_unicode_placeholder_suffix_matrix() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    for prefix in ("", "foo", ".", ":"):
        for placeholder in ("%", "%(x)", "%(名)", "%()"):
            for suffix in ("s", "S", "ſ", "x", "K", ""):
                sql = "SELECT " + prefix + placeholder + suffix + "; SELECT 2;"
                assert fast_sqlparse._tokenize_native(sql) == list(
                    sqlparse.lexer.tokenize(sql)
                ), repr(sql)
                for strip in (False, True):
                    actual, backend = fast_sqlparse._split_with_backend(
                        sql, strip_semicolon=strip
                    )
                    assert actual == sqlparse.split(sql, strip_semicolon=strip), repr(
                        sql
                    )
                    assert backend == "native", repr(sql)


@pytest.mark.parametrize("space", ["\x1c", "\x1d", "\x1e", "\x1f"])
@pytest.mark.parametrize("strip", [False, True])
def test_python_control_whitespace_split_and_native_route(
    space: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    for sql in (
        space,
        space * 3,
        space + "SELECT 1;" + space,
        "SELECT 1;" + space + "SELECT 2;" + space,
        space + "SELECT 1" + space,
    ):
        assert fast_sqlparse._tokenize_native(sql) == list(
            sqlparse.lexer.tokenize(sql)
        ), repr(sql)
        actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
        assert actual == sqlparse.split(sql, strip_semicolon=strip), repr(sql)
        assert backend == "native", repr(sql)


# Fixed issue-11-owned exclusions: hints, failed quotes/comments, and overlapping
# dollar delimiters. Never exclude a case dynamically because comparison fails.
DELIMITER_OWNED_CASES = {
    "upstream/test_tokenize.py/test_delimiters_in_strings_and_comments/2",
    "upstream/test_split.py/test_split_backslash/0",
    "focused/3",
    "focused/4",
    "focused/12",
    "focused/21",
    "focused/22",
    "generated/7/13",
    "generated/7/15",
    "generated/7/19",
    "generated/7/20",
    "generated/7/21",
    "generated/7/29",
    "generated/600/0",
    "generated/600/4",
    "generated/600/19",
    "generated/600/24",
}


def test_shared_canonical_corpus_outside_delimiter_owned_cases() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    cases = verification_cases()
    assert {case.id for case in cases} >= DELIMITER_OWNED_CASES
    token_exclusions = 0
    for case in cases:
        if case.id in DELIMITER_OWNED_CASES:
            continue
        if case.expected_backend == "owned":
            token_exclusions += 1
            continue
        assert fast_sqlparse._tokenize_native(case.sql) == list(
            sqlparse.lexer.tokenize(case.sql)
        ), case.id
    assert token_exclusions == 2
