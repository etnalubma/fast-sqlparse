from __future__ import annotations

import itertools
import random
import re
import subprocess
import sys

import pytest
import sqlparse

import fast_sqlparse


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 'a; -- BEGIN /* x */', \"b; END\", `c; --`, [d];",
        "SELECT 'it''s', 'it\\'s', `a``b`, ´a´´b´, \"a\\\"b\";",
        "SELECT [a b], [a]]b], x[a], [a[b], []];",
        "SELECT $$a; -- BEGIN /*x*/$$, $tag$z$tag$, $TAG$bad$tag$;",
        "SELECT $_tag$x; -- BEGIN$_tag$;",
        "SELECT --+ hint\r\n1; #+ hint\rSELECT 2;",
        "SELECT /*+ hint; -- BEGIN */ 1; /* ordinary */ SELECT 2;",
        "SELECT 'unterminated; /*x*/ -- y",
        'SELECT "unterminated; /*x*/ -- y',
        "SELECT `unterminated; /*x*/ -- y",
        "SELECT /* unterminated; -- BEGIN",
        "SELECT $tag$unterminated; -- BEGIN",
        "SELECT $$a$$$$b$$;",
        "/* unclosed /* another */ SELECT 1;",
        "-- line\rSELECT 1; -- tail\n",
        "# not-comment\nSELECT 1; # comment\nSELECT 2;",
        '"a""b"',
        "'a''",
        "`a``",
        "´a´´",
        "'\\'",
        "SELECT ()[a;b]; SELECT 2;",
        "SELECT $K$a;b$K$; SELECT 2;",
    ],
)
def test_delimiter_tokens_match_sqlparse(sql: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))


def test_deterministic_quoted_and_delimiter_generation() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    rng = random.Random(11011)
    fragments = [";", "-- BEGIN", "/*x*/", "'", '"', "`", "$$", "$a$", "]", "[x]"]
    for case in range(256):
        body = " ".join(rng.choice(fragments) for _ in range(8))
        sql = f"SELECT '{body.replace(chr(39), chr(39) * 2)}'; {body}"
        assert fast_sqlparse._tokenize_native(sql) == list(
            sqlparse.lexer.tokenize(sql)
        ), (
            11011,
            case,
            sql,
        )


@pytest.mark.parametrize("count", [1, 16, 256, 4096])
@pytest.mark.parametrize("opener", ["comment", "dollar"])
def test_repeated_unmatched_delimiters_fall_back_token_by_token(
    count: int, opener: str
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    prefix = (
        "/*" * count
        if opener == "comment"
        else "".join(f"$tag{i:06d}$" for i in range(count))
    )
    sql = prefix + " SELECT 1;"
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 'a; -- BEGIN', 2; SELECT 3;",
        'SELECT "a; /*x*/", 2; SELECT 3;',
        "SELECT `a; END`, 2; SELECT 3;",
        "SELECT [a; BEGIN], 2; SELECT 3;",
        "SELECT $$a; -- BEGIN$$, 2; SELECT 3;",
    ],
)
def test_quoted_markers_and_semicolons_route_natively(sql: str, strip: bool) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1; SELECT 2;",
        "SELECT 'x'; SELECT 2;",
        'SELECT "x"; SELECT 2;',
        "SELECT `x`; SELECT 2;",
        "SELECT [x]; SELECT 2;",
        "SELECT $$x$$; SELECT 2;",
        "SELECT ()[a;b]; SELECT 2;",
        "SELECT $K$a;b$K$; SELECT 2;",
    ],
)
def test_supported_split_inputs_route_natively(sql: str, strip: bool) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


def test_quote_alternatives_exhaustively_match_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    for quote in ("'", '"', "`", "´"):
        for width in range(7):
            for body in itertools.product((quote, "\\", "x"), repeat=width):
                sql = quote + "".join(body)
                assert fast_sqlparse._tokenize_native(sql) == list(
                    sqlparse.lexer.tokenize(sql)
                ), sql


def test_mixed_delimiter_generation_matches_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    fragments = (
        "'",
        '"',
        "`",
        "´",
        "\\",
        "[",
        "]",
        "(",
        ")",
        "/*",
        "*/",
        "/*+",
        "--",
        "# ",
        "\r\n",
        "\n",
        "$K$",
        "$_$",
        "$$",
        ";",
        "x",
        "🙂",
    )
    for seed in (11012, 11013):
        rng = random.Random(seed)
        for case in range(512):
            sql = " ".join(rng.choice(fragments) for _ in range(20))
            assert fast_sqlparse._tokenize_native(sql) == list(
                sqlparse.lexer.tokenize(sql)
            ), (
                seed,
                case,
                sql,
            )


def test_all_reference_dollar_tag_initials() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    alphabet = "".join(map(chr, range(sys.maxunicode + 1)))
    for initial in re.findall("[_A-ZÀ-Ü]", alphabet, re.IGNORECASE):
        sql = f"SELECT ${initial}$a;b${initial}$; SELECT 2;"
        assert fast_sqlparse._tokenize_native(sql) == list(
            sqlparse.lexer.tokenize(sql)
        ), sql
        for strip in (False, True):
            actual, backend = fast_sqlparse._split_with_backend(
                sql, strip_semicolon=strip
            )
            assert actual == sqlparse.split(sql, strip_semicolon=strip), sql
            assert backend == "native", sql


@pytest.mark.parametrize("family", ["bracket", "quote"])
def test_failed_delimiter_scans_have_bounded_runtime(family: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import fast_sqlparse as f; "
            + (
                "s = '[' * 256000; "
                if family == "bracket"
                else "s = (chr(92)+chr(39))*64000; "
            )
            + "tokens = f._tokenize_native(s); "
            "assert ''.join(v for _,v in tokens) == s",
        ],
        check=True,
        capture_output=True,
        timeout=20,
    )


# Adapted from pinned sqlparse 0.6.0 tests/test_tokenize.py:
# test_delimiters_in_strings_and_comments, test_tokenize_backticks,
# test_tokenize_linebreaks; tests/test_split.py: test_split_semicolon,
# test_split_dashcomments_eol, test_split_quotes_with_new_line.
# Upstream BSD-3-Clause provenance/license: benchmarks/acceptance-data/upstream.
@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize(
    ("sql", "backend"),
    [
        ("SELECT '/*' FROM t; /* c */ SELECT 1", "native"),
        ("SELECT '*/' FROM t; /* c */ SELECT 1", "native"),
        ("SELECT '/*+' FROM t; /*+ h */ SELECT 1", "native"),
        ("-- /*\n/* c */ SELECT 1", "native"),
        ('SELECT "/*" FROM t; /* c */ SELECT 1', "native"),
        ("SELECT '$$' FROM t, $$x$$", "native"),
        ("-- $$\nDO $$ BEGIN NULL; END $$", "native"),
        ("SELECT '$t$' FROM t, $t$x$t$", "native"),
        ("SELECT $$$$", "native"),
        ("SELECT $$$a$$", "native"),
        ("`foo`.`bar`", "native"),
        ("foo\nbar\n", "native"),
        ("foo\rbar\r", "native"),
        ("foo\r\nbar\r\n", "native"),
        ("foo\r\nbar\n", "native"),
        ("select * from foo;select * from foo where bar = 'foo;bar';", "native"),
        ("select foo; -- comment\n", "native"),
        ("select foo; -- comment\r", "native"),
        ("select foo; -- comment\r\n", "native"),
        ("select foo; -- comment", "native"),
        ('select "foo\nbar"', "native"),
        ("select 'foo\n\bar'", "native"),
    ],
)
def test_upstream_delimiters_match_native_tokens_and_public_routes(
    sql: str, backend: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, actual_backend = fast_sqlparse._split_with_backend(
        sql, strip_semicolon=strip
    )
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert actual_backend == backend


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize("sql", ["SELECT 1;\n# c", "SELECT 1; # +h"])
def test_hash_comment_split_regressions_route_natively(sql: str, strip: bool) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize("following", [False, True])
@pytest.mark.parametrize("gap", [" ", "\n"])
@pytest.mark.parametrize("line_ending", ["", "\n", "\r", "\r\n"])
@pytest.mark.parametrize("opener", ["--", "--+", "# ", "# +", "/*", "/*+"])
def test_comment_opener_matrix_preserves_tokens_and_native_splitting(
    opener: str, line_ending: str, gap: str, following: bool, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    comment = opener + " note" + (" */" if opener.startswith("/*") else "")
    sql = "SELECT 1;" + gap + comment + line_ending + ("SELECT 2;" if following else "")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1; -- attached\nSELECT 2;",
        "SELECT 1;-- attached\r\nSELECT 2;",
        "SELECT 1; /* trailing */",
        "SELECT 1; -- trailing",
        "SELECT 1;/* block */SELECT 2;",
        ";;",
        "SELECT (1; 2); SELECT 3",
        "SELECT 1); (SELECT 2;",
        "SELECT 1; /* unclosed",
    ],
)
def test_ordinary_comment_boundaries_match_reference_natively(
    sql: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"


@pytest.mark.parametrize("strip", [False, True])
@pytest.mark.parametrize(
    "sql", ["SELECT #tmp;", "SELECT #x;", "SELECT #;", "SELECT #\tfoo;"]
)
def test_noncomment_hash_forms_still_route_natively(sql: str, strip: bool) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == sqlparse.split(sql, strip_semicolon=strip)
    assert backend == "native"
