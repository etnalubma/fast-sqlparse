"""Private owned split-path differentials against sqlparse 0.6.1."""

from __future__ import annotations

from io import BytesIO, StringIO
from types import SimpleNamespace

import pytest
import sqlparse
from sqlparse import keywords as reference_keywords, lexer as reference_lexer

import fast_sqlparse
from fast_sqlparse import (
    keywords as owned_keywords,
    lexer as owned_lexer,
    tokens as owned_tokens,
)
from fast_sqlparse.engine import FilterStack, StatementSplitter
from fast_sqlparse.exceptions import SQLParseError
from fast_sqlparse.sql import Statement, Token


def _outcome(call):
    try:
        return "return", call()
    except Exception as error:
        return "error", type(error), str(error)


@pytest.mark.parametrize(
    ("factory", "encoding"),
    [
        (lambda: "SELECT 1; SELECT 2;", None),
        (lambda: b"SELECT 1; SELECT 2;", None),
        (lambda: b"SELECT \xe9;", "latin-1"),
        (lambda: b"SELECT \xff;", "utf-8"),
        (lambda: b"SELECT \xff;", None),
        (lambda: b"SELECT 1;", "not-an-encoding"),
        (lambda: StringIO("prefix SELECT 1; SELECT 2;"), None),
        (lambda: BytesIO(b"SELECT 1; SELECT 2;"), None),
        (lambda: "SELECT \ud800;", None),
        (lambda: "SELECT \x00; SELECT 2;", None),
        (lambda: object(), None),
        (lambda: 3, None),
    ],
)
@pytest.mark.parametrize("strip_semicolon", [False, True])
def test_owned_split_matches_reference_inputs_and_failures(
    factory, encoding, strip_semicolon
):
    owned_input = factory()
    reference_input = factory()
    if isinstance(owned_input, StringIO):
        owned_input.seek(7)
        reference_input.seek(7)

    actual = _outcome(
        lambda: fast_sqlparse._split_owned(
            owned_input, encoding=encoding, strip_semicolon=strip_semicolon
        )
    )
    expected = _outcome(
        lambda: sqlparse.split(
            reference_input, encoding=encoding, strip_semicolon=strip_semicolon
        )
    )

    assert actual == expected
    if isinstance(owned_input, (StringIO, BytesIO)):
        assert owned_input.tell() == reference_input.tell()


@pytest.mark.parametrize("strip_semicolon", [False, True])
def test_owned_split_matches_reference_for_side_effectful_truthiness(strip_semicolon):
    class CountingTruthy:
        def __init__(self):
            self.calls = 0

        def __bool__(self):
            self.calls += 1
            return strip_semicolon

    owned_option = CountingTruthy()
    reference_option = CountingTruthy()
    sql = "SELECT 1; SELECT 2;"
    assert fast_sqlparse._split_owned(
        sql, strip_semicolon=owned_option
    ) == sqlparse.split(sql, strip_semicolon=reference_option)
    assert owned_option.calls == reference_option.calls


def test_owned_split_evaluates_strip_truthiness_before_reading_stream():
    def observe(function):
        events = []

        class ObservedStream(StringIO):
            def read(self, *args, **kwargs):
                events.append("read")
                return super().read(*args, **kwargs)

        class ObservedOption:
            def __bool__(self):
                events.append("truthiness")
                return False

        result = function(
            ObservedStream("SELECT 1;"), strip_semicolon=ObservedOption()
        )
        return result, events

    owned_result, owned_events = observe(fast_sqlparse._split_owned)
    reference_result, reference_events = observe(sqlparse.split)
    assert owned_result == reference_result == ["SELECT 1;"]
    assert owned_events == reference_events == ["truthiness", "read"]


def test_owned_split_does_not_call_reference_split(monkeypatch):
    def reference_path_is_forbidden(*args, **kwargs):
        pytest.fail("the private owned split path called the reference splitter")

    monkeypatch.setattr(sqlparse, "split", reference_path_is_forbidden)
    assert fast_sqlparse._split_owned("SELECT 1; SELECT 2;") == [
        "SELECT 1;",
        "SELECT 2;",
    ]


def test_owned_split_chain_uses_owned_runtime_classes():
    assert FilterStack.__module__ == "fast_sqlparse.engine.filter_stack"
    assert StatementSplitter.__module__ == "fast_sqlparse.engine.statement_splitter"
    assert Statement.__module__ == "fast_sqlparse.sql"
    assert Token.__module__ == "fast_sqlparse.sql"
    assert SQLParseError.__module__ == "fast_sqlparse.exceptions"
    assert owned_lexer.Lexer is not reference_lexer.Lexer
    assert owned_tokens._TokenType is not sqlparse.tokens._TokenType


def test_owned_split_recursion_error_translation(monkeypatch):
    def recurse(*args, **kwargs):
        raise RecursionError("deep owned split")
        yield  # Make the failure occur during lazy iteration, as in FilterStack.

    monkeypatch.setattr(StatementSplitter, "process", recurse)
    with pytest.raises(
        SQLParseError, match="^Maximum recursion depth exceeded$"
    ) as caught:
        fast_sqlparse._split_owned("SELECT 1;")
    assert isinstance(caught.value.__cause__, RecursionError)


def test_owned_and_reference_lexers_are_configured_independently():
    own_keyword_map = owned_keywords.KEYWORDS
    reference_keyword_map = reference_keywords.KEYWORDS
    original_owned = own_keyword_map["BEGIN"]
    original_reference = reference_keyword_map["BEGIN"]
    sql = "BEGIN SELECT 1; SELECT 2; END;"
    try:
        own_keyword_map["BEGIN"] = owned_tokens.Name
        assert fast_sqlparse._split_owned(sql) == [
            "BEGIN SELECT 1;",
            "SELECT 2;",
            "END;",
        ]
        assert sqlparse.split(sql) == ["BEGIN SELECT 1; SELECT 2; END;"]
        own_keyword_map["BEGIN"] = original_owned

        reference_keyword_map["BEGIN"] = sqlparse.tokens.Name
        assert fast_sqlparse._split_owned(sql) == ["BEGIN SELECT 1; SELECT 2; END;"]
        assert sqlparse.split(sql) == [
            "BEGIN SELECT 1;",
            "SELECT 2;",
            "END;",
        ]
    finally:
        own_keyword_map["BEGIN"] = original_owned
        reference_keyword_map["BEGIN"] = original_reference


def test_public_split_uses_owned_if_native_extension_is_missing(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_native", None)
    sql = "SELECT 1; SELECT 2;"
    assert fast_sqlparse._split_with_backend(sql) == (sqlparse.split(sql), "owned")


@pytest.mark.parametrize("native_behavior", ["exception", "none"])
def test_public_split_uses_owned_fallback_for_native_failures(
    monkeypatch, native_behavior
):
    if native_behavior == "exception":
        def split_if_supported(sql, strip):
            raise RuntimeError("native failure")
    else:
        def split_if_supported(sql, strip):
            return None

    monkeypatch.setattr(
        fast_sqlparse,
        "_native",
        SimpleNamespace(split_if_supported=split_if_supported),
    )
    sql = "SELECT 1; SELECT 2;"
    assert fast_sqlparse._split_with_backend(sql) == (sqlparse.split(sql), "owned")
