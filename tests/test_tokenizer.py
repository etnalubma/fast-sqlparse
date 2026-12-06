from __future__ import annotations

import itertools
import random
import re
import subprocess
import sys

import pytest
import sqlparse
from sqlparse import keywords

import fast_sqlparse


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1",
        "SELECT 1.2, 'x', \"x\", `x`, foo, +, --x\n/*y*/",
        "SELECT 'x;';",
        "SELECT $tag$a;b$tag$;",
        "SELECT $TAG$a;b$tag$;",
        "UPDATE t SET a=2 WHERE id=1;",
        "CREATE TABLE t (id INT);",
        "WITH x AS (SELECT 1) SELECT * FROM x;",
        "SELECT :name, %s, $1;",
        "SELECT 0xFF, .5, 1e3;",
        "1+2",
        "a:=1::int",
        "-12 -1.5 -.5 .5 1. 1e3 1e-3 1e+3 1e+ 0xFF 0XFF",
        "1abc 1e3x .5x -0xFF",
        "12abc 123abc 1.2x -12abc -1.2x",
        "-1. -12. -1e3a -1e-3a -1e+3 -1e+",
        "-1.2e+3 -1.2e+ -1.2e+3a -1.2e-3x -12e+3 -001e+3",
        "1.. 1.2. 1e3. 1.2e3. 1.e3",
        "SELECT ١, ١.٢, ١e٣, -١., .١, -.١, 0x١, -0x١;",
        "SELECT ١2, 1٢, ١.2, 1.٢, -١e3, 1e٣;",
        "a->b a->>b a#>>b a@>b a?|b a?&b",
        "? %s %(name)s :name $name $1",
        "%S %(a)s %(a)S a:name a:é é$1 é$🙂",
        ":🙂 $🙂 %(🙂)s :é $é",
        "SELECT  1",
        "SELECT\u00a01",
        "SELECT [foo], #tmp, @var;",
        "SELECT @x;",
        "SELECT #x;",
        r"SELECT \command;",
        "-- x\nSELECT café",
        "e\u0301SELECT",
        "🙂",
        "=+ +* +@ =- >~+ ** // @@ #>> #->",
        "$1abc $1٢ $١abc :1abc %(١name)S",
        "-١x -١_ -١e -١é -𝟙x -.١x .١x",
    ],
)
def test_native_tokenizer_matches_reference(sql: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    tokens = fast_sqlparse._tokenize_native(sql)
    expected = list(sqlparse.lexer.tokenize(sql))
    assert tokens == expected


@pytest.mark.parametrize(
    "word",
    [
        "MAP",
        "TIMESTAMP",
        "CHARACTER",
        "FOR",
        "SELECT",
        "CREATE",
        "GRANT",
        "WITH",
        "INT",
        "SYSDATE",
        "ſelect",
    ],
)
def test_generated_keyword_precedence_matches_reference(word: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    actual = fast_sqlparse._tokenize_native(word)
    expected = list(sqlparse.lexer.tokenize(word))
    assert actual == expected


def test_all_conflicting_single_word_keywords_match_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    dictionaries = [
        keywords.KEYWORDS_COMMON,
        keywords.KEYWORDS_ORACLE,
        keywords.KEYWORDS_MYSQL,
        keywords.KEYWORDS_PLPGSQL,
        keywords.KEYWORDS_HQL,
        keywords.KEYWORDS_MSACCESS,
        keywords.KEYWORDS_SNOWFLAKE,
        keywords.KEYWORDS_BIGQUERY,
        keywords.KEYWORDS,
    ]
    values_by_word: dict[str, set[object]] = {}
    for dictionary in dictionaries:
        for word, token_type in dictionary.items():
            if word.isascii() and word.replace("_", "").isalnum():
                values_by_word.setdefault(word, set()).add(token_type)

    conflicts = [
        word for word, token_types in values_by_word.items() if len(token_types) > 1
    ]
    assert conflicts
    for word in conflicts:
        assert fast_sqlparse._tokenize_native(word) == list(
            sqlparse.lexer.tokenize(word)
        ), word


def test_deterministic_ordinary_queries_match_reference_tokens_and_native_split() -> (
    None
):
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    atoms = (
        "alpha",
        "SELECT",
        "42",
        "-3.5e-2",
        "0XFF",
        ".75",
        "a:=b::int",
        "a>>b",
        "a->>b",
        "?",
        ":name",
        "%s",
        "*",
        ",",
        "(x)",
        "@x",
        "#x",
        "##temp",
        "@Àx",
        r"\command",
        r"\١_name",
    )
    for seed in (10, 1010):
        rng = random.Random(seed)
        for case in range(32):
            sql = "SELECT " + " ".join(rng.choice(atoms) for _ in range(8)) + ";"
            assert fast_sqlparse._tokenize_native(sql) == list(
                sqlparse.lexer.tokenize(sql)
            ), (
                seed,
                case,
                sql,
            )
            for strip in (False, True):
                expected = sqlparse.split(sql, strip_semicolon=strip)
                actual, backend = fast_sqlparse._split_with_backend(
                    sql, strip_semicolon=strip
                )
                assert actual == expected, (seed, case, strip, sql)
                assert backend == "native", (seed, case, strip, sql)


def test_operator_adjacency_matches_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    for width in (1, 2, 3):
        for characters in itertools.product("<>=~!+/@#%^&|^-*?", repeat=width):
            sql = "".join(characters)
            if "--" in sql or "/*" in sql:
                continue  # Comment/delimiter families have separate coverage.
            assert fast_sqlparse._tokenize_native(sql) == list(
                sqlparse.lexer.tokenize(sql)
            ), sql


def test_prefixed_names_and_commands_match_reference_tokens_and_native_split() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    # Enumerated #10 boundary set: prefix alternatives, minimum length,
    # initial-class/case boundaries, runtime word continuations, and precedence
    # against adjacent operators. Commands use the same runtime word class.
    for prefix, initial, suffix, operator in itertools.product(
        ("@", "#", "##", "\\"),
        (
            "",
            "x",
            "X",
            "À",
            "Ü",
            "Ý",
            "à",
            "ü",
            "ý",
            "İ",
            "ı",
            "ſ",
            "K",
            "×",
            "÷",
            "é",
            "中",
            "١",
            "1",
            "_",
            "🙂",
        ),
        ("", "x", "_", "١", "\u0301", "🙂"),
        ("", "+", "@", "#", "->", "="),
    ):
        sql = f"SELECT {operator}{prefix}{initial}{suffix}; SELECT 2;"
        assert fast_sqlparse._tokenize_native(sql) == list(
            sqlparse.lexer.tokenize(sql)
        ), sql
        for strip in (False, True):
            actual, backend = fast_sqlparse._split_with_backend(
                sql, strip_semicolon=strip
            )
            assert actual == sqlparse.split(sql, strip_semicolon=strip), (sql, strip)
            assert backend == "native", (sql, strip)


def test_prefixed_initial_class_matches_reference_exhaustively() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    alphabet = "".join(map(chr, range(sys.maxunicode + 1)))
    initials = re.findall("[A-ZÀ-Ü]", alphabet, re.IGNORECASE)
    # Includes surprising literal range members (×) and Unicode case folds.
    for initial in initials:
        for prefix in ("@", "#", "##"):
            sql = prefix + initial + "x"
            assert fast_sqlparse._tokenize_native(sql) == list(
                sqlparse.lexer.tokenize(sql)
            ), sql


def test_numeric_prefixes_and_failed_boundaries_match_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    for prefix, digits, suffix in itertools.product(
        ("", "-", ".", "-."),
        ("1", "12", "١", "١٢", "1٢", "١2", "𝟙"),
        (
            "",
            "x",
            "_",
            "e",
            "e+3",
            "e-3",
            ".x",
            ".2x",
            "e3x",
            "$a",
            "é",
            "÷",
            "ø",
            "Ø",
            "×",
            "ſ",
            "K",
            "İ",
            "ı",
        ),
    ):
        sql = prefix + digits + suffix
        assert fast_sqlparse._tokenize_native(sql) == list(
            sqlparse.lexer.tokenize(sql)
        ), sql


def test_ordered_phrase_prefixes_match_reference_and_route_natively() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    phrases = (
        "LEFT OUTER JOIN", "LEFT JOIN", "END IF", "END", "IF NOT EXISTS",
        "NOT NULL", "NOT ILIKE", "NOT REGEXP BINARY", "NULLS FIRST",
        "CREATE OR REPLACE", "LATERAL VIEW EXPLODE", "AT TIME ZONE 'UTC'",
        "ſTRAIGHT JOIN", "NOT LİKE", "NOT ILıKE", "PRIMARY KEY",
        "GO 12", "WITH' TIME ZONE 'UTC'",
    )
    for phrase, prefix, suffix in itertools.product(
        phrases, ("", "1", ".", "x"), ("", "x", "2", ".col", "(")
    ):
        for value in (phrase, phrase.lower()):
            sql = f"{prefix}{value}{suffix}; SELECT 2;"
            assert fast_sqlparse._tokenize_native(sql) == list(
                sqlparse.lexer.tokenize(sql)
            ), sql
            for strip in (False, True):
                actual, backend = fast_sqlparse._split_with_backend(
                    sql, strip_semicolon=strip
                )
                assert actual == sqlparse.split(sql, strip_semicolon=strip), sql
                assert backend == "native", sql


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize("placeholder", ["$1GO", "$1abc", "$1٢", "$١GO"])
def test_complete_placeholder_preserves_public_statement_boundaries(
    placeholder: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    sql = f"{placeholder}; SELECT 2;"
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


@pytest.mark.parametrize("character", ["\U0001e4f0", "\U00010d40", "\U00001c89"])
def test_unicode_classes_follow_running_python(character: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    # These characters became digits/letters in different Unicode releases.
    for sql in (character, "-" + character, "$" + character, "1" + character):
        assert fast_sqlparse._tokenize_native(sql) == list(
            sqlparse.lexer.tokenize(sql)
        ), sql


def test_all_runtime_decimal_digits_match_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    digits = [
        chr(value) for value in range(sys.maxunicode + 1) if chr(value).isdecimal()
    ]
    sql = " ".join(digits)
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))


def test_malformed_placeholder_scan_has_bounded_runtime() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    # Isolate the adversarial case so a quadratic regression cannot hang pytest.
    # The generous deadline allows slow debug builds; the old release scanner
    # takes roughly 45 seconds at this size on the review machine.
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import fast_sqlparse as f; s = '%(' * 256000 + ')' * 256000; "
            "result, backend = f._split_with_backend(s); "
            "assert result == [s] and backend == 'native'",
        ],
        check=True,
        capture_output=True,
        timeout=20,
    )
