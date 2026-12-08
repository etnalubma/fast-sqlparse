from __future__ import annotations

import inspect
import io
import subprocess
import sys
import textwrap

import pytest
import sqlparse

import fast_sqlparse
from fast_sqlparse import lexer as owned_lexer, tokens as owned_tokens
from tests._native_assertions import assert_native_split_matches

CASES = [
    "",
    "   ",
    "-- comment",
    "SELECT 1; SELECT 2;",
    "SELECT ';'; SELECT 2",
    "SELECT 1 /* ; */; SELECT 2",
    "SELECT 'it''s; fine';",
    "SELECT $tag$a; b$tag$; SELECT 2;",
    "SELECT $TAG$a;b$tag$; SELECT 2;",
    "SELECT $$a;b$$; SELECT 2;",
    "SELECT 1\nGO\nSELECT 2;",
    "SELECT 1\nGO 2\nSELECT 2;",
    "SELECT 1;\t-- c\nSELECT 2;",
    "BEGIN; SELECT 1; COMMIT;",
    "FOR i IN 1..2 LOOP SELECT i; END LOOP;",
    "DECLARE @x INT; BEGIN SET @x=1; END;",
    "CREATE PROCEDURE p AS DECLARE x INT; BEGIN SELECT 1; END; SELECT 2;",
    "BEGIN SELECT 1; SELECT 2; END; SELECT 3;",
    "SELECT (1; 2); SELECT 3",
    "SELECT café AS π;",
    "SELECT 1 /* unclosed",
]


@pytest.mark.parametrize("sql", CASES)
def test_split_matches_reference(sql: str) -> None:
    assert fast_sqlparse.split(sql) == sqlparse.split(sql)


@pytest.mark.parametrize("strip", [False, True])
def test_strip_semicolon_matches_reference(strip: bool) -> None:
    sql = "SELECT 1; SELECT 2;"
    assert fast_sqlparse.split(sql, strip_semicolon=strip) == sqlparse.split(
        sql, strip_semicolon=strip
    )


def test_reference_inputs_fallback() -> None:
    stream = io.StringIO("SELECT 1; SELECT 2;")
    result = fast_sqlparse.split(stream)
    assert result == sqlparse.split(io.StringIO("SELECT 1; SELECT 2;"))
    assert (
        fast_sqlparse._split_with_backend(io.StringIO("SELECT 1; SELECT 2;"))[1]
        == "owned"
    )


def test_default_string_uses_native_backend() -> None:
    result = fast_sqlparse.split("SELECT 1; SELECT 2;")
    assert result == sqlparse.split("SELECT 1; SELECT 2;")
    assert fast_sqlparse._split_with_backend("SELECT 1; SELECT 2;")[1] == "native"


@pytest.mark.parametrize(
    "sql", ["SELECT '\ud800';", "\udfffSELECT 1;", "SELECT 1;\ud800"]
)
@pytest.mark.parametrize("strip", [False, True])
def test_lone_surrogates_fall_back_after_native_conversion(
    sql: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    expected = sqlparse.split(sql, strip_semicolon=strip)
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    assert actual == expected
    assert backend == "owned"


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "SELECT (1; SELECT 2;",
        "SELECT 1) ; SELECT 2;",
        "SELECT\u20031; SELECT 2;",
        "SELECT café AS π;",
        "SELECT \x00; SELECT 2;",
        "SELECT 'BEGIN -- /* ;' ; SELECT 2;",
        "SELECT $tag$BEGIN -- /* ;$tag$; SELECT 2;",
    ],
)
@pytest.mark.parametrize("strip", [False, True])
def test_malformed_unicode_nul_and_quoted_markers_route_natively(
    sql: str, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    expected = sqlparse.split(sql, strip_semicolon=strip)
    assert_native_split_matches(sql, strip, expected)


@pytest.mark.parametrize(
    "sql",
    [
        "\u2003\r\n\t",
        " \t; ;\n\u2003; \t",
        "SELECT (1; 2); \t-- keep the semicolon;\r\nSELECT 3; \u2003",
        "SELECT 1; /* starts the next statement; */ SELECT 2; \n\t",
    ],
)
@pytest.mark.parametrize("strip", [False, True])
def test_native_split_preserves_trim_and_comments(sql: str, strip: bool) -> None:
    assert_native_split_matches(sql, strip, sqlparse.split(sql, strip_semicolon=strip))


def test_native_routing_reuses_the_splitter_scan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")

    def diagnostic_tokenizer_must_not_run(sql: str) -> None:
        pytest.fail("routing must not materialize diagnostic tokens")

    monkeypatch.setattr(
        fast_sqlparse._native, "tokenize", diagnostic_tokenizer_must_not_run
    )
    sql = "SELECT 1; -- comment\nSELECT 2;"
    assert fast_sqlparse._split_with_backend(sql) == (sqlparse.split(sql), "native")


@pytest.mark.parametrize(
    "sql",
    [
        "BEGIN; SELECT 1; COMMIT;",
        "START TRANSACTION; SELECT 1; COMMIT WORK; SELECT 2;",
        "BEGIN TRAN; SELECT 1; ROLLBACK TRANSACTION; SELECT 2;",
        "SELECT 1\nGO\nSELECT 2;",
        "SELECT 1\nGO 2\nSELECT 2;",
        "SELECT 1\ngo 3\nSELECT 2;",
        "SELECT 1\nGO\t2\nSELECT 2;",
        "DECLARE @x INT; BEGIN SET @x=1; END;",
        "CREATE PROCEDURE p AS DECLARE x INT; BEGIN SELECT 1; END; SELECT 2;",
        "BEGIN SELECT 1; IF x THEN CASE y WHEN 1 THEN SELECT 2; END CASE; "
        "END IF; END; SELECT 3;",
        "FOR i IN 1..2 LOOP SELECT i; END LOOP; SELECT 3;",
        "CREATE PROCEDURE p AS BEGIN IF x THEN SELECT 1; END IF; END; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN CASE x WHEN 1 THEN SELECT 1; "
        "END CASE; END; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN SELECT 1; END IF; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN SELECT 1; END  IF; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN IF x THEN SELECT 1; END LOOP; END; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN CASE x WHEN 1 THEN SELECT 1; "
        "END IF; END; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN WHILE x DO SELECT 1; END WHILE; END; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN FOR i IN 1..2 LOOP SELECT i; "
        "END FOR; END; SELECT 2;",
        "CREATE PROCEDURE p AS BEGIN SELECT 1;",
        "CREATE PROCEDURE p AS DECLARE x INT; BEGIN SELECT 1;",
        (
            "create procedure proc1()\nbegin\n  declare handler for foo begin end;\n"
            "  select 1;\nend;\n\ncreate procedure proc2()\nbegin\n  select 1;\nend;"
        ),
        "SELECT 'quoted; BEGIN'; -- comment\nSELECT 2;",
        (
            "CREATE PROCEDURE p AS BEGIN SELECT ';'; /* block ; */ SELECT 2; END; "
            "-- trailing\nSELECT 3;"
        ),
        "SELECT 1\nGO\x1c2\nSELECT 2;",
    ],
)
@pytest.mark.parametrize("strip", [False, True])
def test_procedural_and_separator_splits_route_natively(sql: str, strip: bool) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    direct = fast_sqlparse._native.split_if_supported(sql, strip)
    actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
    expected = sqlparse.split(sql, strip_semicolon=strip)
    assert direct == expected
    assert actual == expected
    assert backend == "native"


@pytest.mark.parametrize("strip", [False, True])
def test_procedural_splitter_resets_state_between_calls(strip: bool) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    routine = "CREATE PROCEDURE p AS BEGIN IF x THEN SELECT 1; END IF; END;"
    ordinary = "SELECT 2; SELECT 3;"
    for _ in range(2):
        direct = fast_sqlparse._native.split_if_supported(routine, strip)
        actual, backend = fast_sqlparse._split_with_backend(
            ordinary, strip_semicolon=strip
        )
        assert direct == sqlparse.split(routine, strip_semicolon=strip)
        assert actual == sqlparse.split(ordinary, strip_semicolon=strip)
        assert backend == "native"


@pytest.mark.parametrize(
    ("sql", "expected_tokens"),
    [
        (
            "CREATE PROCEDURE p AS BEGIN SELECT 1; END;",
            [
                ("Keyword.DDL", "CREATE"),
                ("Whitespace", " "),
                ("Keyword", "PROCEDURE"),
                ("Whitespace", " "),
                ("Name", "p"),
                ("Whitespace", " "),
                ("Keyword", "AS"),
                ("Whitespace", " "),
                ("Keyword", "BEGIN"),
                ("Whitespace", " "),
                ("Keyword.DML", "SELECT"),
                ("Whitespace", " "),
                ("Literal.Number.Integer", "1"),
                ("Punctuation", ";"),
                ("Whitespace", " "),
                ("Keyword", "END"),
                ("Punctuation", ";"),
            ],
        ),
        (
            "GO 2",
            [("Keyword", "GO 2")],
        ),
    ],
)
def test_procedural_and_separator_tokens_match_reference(
    sql: str, expected_tokens: list[tuple[str, str]]
) -> None:
    reference = list(sqlparse.lexer.tokenize(sql))
    actual = fast_sqlparse._tokenize_native(sql)
    assert actual == reference

    def token_name(token_type: object) -> str:
        name = str(token_type).removeprefix("Token.")
        return name.removeprefix("Text.")

    assert [
        (token_name(token_type), value) for token_type, value in reference
    ] == expected_tokens


def test_custom_keyword_configuration_falls_back() -> None:
    default_lexer = owned_lexer.Lexer.get_default_instance()
    default_lexer.add_keywords({"SELECT": owned_tokens.Name})
    try:
        result = fast_sqlparse.split("SELECT 1;")
        assert result == sqlparse.split("SELECT 1;")
        assert fast_sqlparse._split_with_backend("SELECT 1;")[1] == "owned"
    finally:
        default_lexer.default_initialization()


def test_native_call_failure_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    sql = "SELECT 1; SELECT 2;"
    monkeypatch.setattr(fast_sqlparse._native, "_characters", object())

    result, backend = fast_sqlparse._split_with_backend(sql)

    assert result == sqlparse.split(sql)
    assert backend == "owned"


def test_native_panic_exception_is_not_swallowed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    panic_exception = fast_sqlparse._native._PanicException
    assert issubclass(panic_exception, BaseException)
    assert not issubclass(panic_exception, Exception)

    def panic(*args: object) -> None:
        raise panic_exception("simulated Rust panic")

    monkeypatch.setattr(fast_sqlparse._native, "split_if_supported", panic)

    with pytest.raises(panic_exception):
        fast_sqlparse._split_with_backend("SELECT 1;")


def test_invalid_input_matches_reference() -> None:
    with pytest.raises(TypeError):
        fast_sqlparse.split(object())


def test_customization_before_first_call_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    default_lexer = owned_lexer.Lexer.get_default_instance()
    monkeypatch.setattr(fast_sqlparse, "_DEFAULT_REGEX", None)
    monkeypatch.setattr(fast_sqlparse, "_DEFAULT_KEYWORDS", None)
    default_lexer.clear()
    try:
        result = fast_sqlparse.split("SELECT 1; SELECT 2;")
        assert result == fast_sqlparse._split_owned("SELECT 1; SELECT 2;")
        assert (
            fast_sqlparse._split_with_backend("SELECT 1; SELECT 2;")[1] == "owned"
        )
    finally:
        default_lexer.default_initialization()


@pytest.mark.parametrize("mutate_before_import", [False, True])
def test_default_keyword_mutation_before_first_split_in_fresh_process(
    mutate_before_import: bool,
) -> None:
    script = f"""
        import sqlparse
        from sqlparse import keywords, tokens

        sql = "BEGIN SELECT 1; SELECT 2; END;"
        original = keywords.KEYWORDS["BEGIN"]
        if {mutate_before_import!r}:
            keywords.KEYWORDS["BEGIN"] = tokens.Name
        import fast_sqlparse
        from fast_sqlparse import keywords as owned_keywords, tokens as owned_tokens

        # Neither package's mutable defaults may contaminate split's baseline.
        owned_keywords.KEYWORDS["BEGIN"] = owned_tokens.Name
        keywords.KEYWORDS["BEGIN"] = tokens.Name
        expected = fast_sqlparse._split_owned(sql)
        assert expected == ["BEGIN SELECT 1;", "SELECT 2;", "END;"]
        assert fast_sqlparse._split_with_backend(sql) == (expected, "owned")

        owned_keywords.KEYWORDS["BEGIN"] = owned_tokens.Keyword
        keywords.KEYWORDS["BEGIN"] = original
        assert fast_sqlparse._split_with_backend(sql) == (sqlparse.split(sql), "native")
    """
    subprocess.run([sys.executable, "-c", textwrap.dedent(script)], check=True)


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        (("SELECT 1;",), {}),
        (("SELECT 1;", "utf-8"), {}),
        (("SELECT 1;", None, True), {}),
        ((), {"sql": "SELECT 1;", "encoding": None, "strip_semicolon": True}),
    ],
)
def test_public_binding_and_result_type_match_reference(
    args: tuple, kwargs: dict
) -> None:
    actual = fast_sqlparse.split(*args, **kwargs)
    expected = sqlparse.split(*args, **kwargs)
    assert type(actual) is type(expected) is list
    assert actual == expected


@pytest.mark.parametrize("value", [1, "", [], object()])
def test_non_boolean_option_truthiness_matches_reference(value: object) -> None:
    class Truthy:
        def __bool__(self) -> bool:
            raise RuntimeError("option truthiness evaluated")

    candidate = Truthy() if type(value) is object else value
    calls = (
        lambda: fast_sqlparse.split("SELECT 1;", strip_semicolon=candidate),
        lambda: sqlparse.split("SELECT 1;", strip_semicolon=candidate),
    )
    outcomes = []
    for call in calls:
        try:
            outcomes.append(("return", call()))
        except Exception as error:
            outcomes.append(("error", type(error), str(error)))
    assert outcomes[0] == outcomes[1]


def test_non_boolean_option_preserves_truthiness_evaluation_count() -> None:
    class CountingTruthy:
        def __init__(self) -> None:
            self.calls = 0

        def __bool__(self) -> bool:
            self.calls += 1
            return True

    counts = []
    for function in (fast_sqlparse.split, sqlparse.split):
        option = CountingTruthy()
        assert function("SELECT 1;", strip_semicolon=option) == ["SELECT 1"]
        counts.append(option.calls)
    assert counts[0] == counts[1]
    assert counts[0] > 0


@pytest.mark.parametrize(
    "sql,encoding",
    [
        (b"SELECT 1;", None),
        (b"SELECT 1;", "utf-8"),
        (b"SELECT \xff;", None),
        (b"SELECT \xff;", "utf-8"),
        (io.StringIO("prefix SELECT 1; SELECT 2;"), None),
        (object(), None),
        ("SELECT \x00; SELECT 2;", None),
        ("SELECT \ud800;", None),
    ],
)
def test_input_outcomes_match_reference(sql: object, encoding: str | None) -> None:
    def outcome(function):
        candidate = (
            io.StringIO("prefix SELECT 1; SELECT 2;")
            if type(sql) is io.StringIO
            else sql
        )
        try:
            result = function(candidate, encoding=encoding)
            return "return", type(result), result
        except Exception as error:
            return "error", type(error), str(error)

    assert outcome(fast_sqlparse.split) == outcome(sqlparse.split)


def test_text_stream_nonzero_position_matches_reference() -> None:
    actual_stream = io.StringIO("prefix SELECT 1; SELECT 2;")
    reference_stream = io.StringIO("prefix SELECT 1; SELECT 2;")
    actual_stream.seek(7)
    reference_stream.seek(7)
    assert fast_sqlparse.split(actual_stream) == sqlparse.split(reference_stream)


def test_customization_methods_and_same_size_mutation_route_to_reference() -> None:
    default_lexer = owned_lexer.Lexer.get_default_instance()
    sql = "SELECT 1;"
    mutations = [
        lambda: default_lexer.clear(),
        lambda: default_lexer.set_SQL_REGEX([(r"SELECT", owned_tokens.Name)]),
        lambda: default_lexer.add_keywords({"SELECT": owned_tokens.Name}),
    ]
    try:
        for mutate in mutations:
            default_lexer.default_initialization()
            mutate()
            assert fast_sqlparse._split_with_backend(sql)[1] == "owned"
        default_lexer.default_initialization()
        fast_sqlparse._split_with_backend(sql)
        keywords = default_lexer._keywords[0]
        key = next(iter(keywords))
        old_value = keywords[key]
        keywords[key] = owned_tokens.Name
        assert fast_sqlparse._split_with_backend(sql)[1] == "owned"
        keywords[key] = old_value
        assert fast_sqlparse._split_with_backend(sql)[1] == "native"
        default_lexer.add_keywords({"SELECT": owned_tokens.Name})
        assert fast_sqlparse._split_with_backend(sql)[1] == "owned"
    finally:
        default_lexer.default_initialization()
    assert fast_sqlparse._split_with_backend(sql)[1] == "native"


def test_public_split_signature_matches_reference() -> None:
    actual = inspect.signature(fast_sqlparse.split)
    expected = inspect.signature(sqlparse.split)
    assert tuple(actual.parameters) == tuple(expected.parameters)
    assert tuple(parameter.kind for parameter in actual.parameters.values()) == tuple(
        parameter.kind for parameter in expected.parameters.values()
    )
    assert tuple(
        parameter.default for parameter in actual.parameters.values()
    ) == tuple(parameter.default for parameter in expected.parameters.values())
