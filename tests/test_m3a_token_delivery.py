"""Bounded M3-A evidence for resumable native token delivery."""

from __future__ import annotations

import gc
from io import StringIO

import pytest
from sqlparse import (
    lexer as reference_lexer_module,
    parse as reference_parse,
    parsestream as reference_parsestream,
    tokens as reference_tokens,
)
from sqlparse.engine import grouping as reference_grouping
from sqlparse.lexer import Lexer as ReferenceLexer, tokenize as reference_tokenize

import fast_sqlparse
from fast_sqlparse import lexer, sql, tokens
from fast_sqlparse.engine import grouping


@pytest.fixture(autouse=True)
def reset_default_lexer():
    current = lexer.Lexer.get_default_instance()
    reference = ReferenceLexer.get_default_instance()
    current.default_initialization()
    reference.default_initialization()
    yield
    current.default_initialization()
    reference.default_initialization()


def tree_shape(token):
    return (
        type(token).__name__,
        tuple(token.ttype) if token.ttype is not None else None,
        token.value,
        tuple(tree_shape(child) for child in token.tokens) if token.is_group else None,
    )


def tree_observations(root):
    result = []

    def visit(token, parent_index):
        index = len(result)
        result.append(
            (
                type(token).__name__,
                tuple(token.ttype) if token.ttype is not None else None,
                token.value,
                parent_index,
                token.is_group,
            )
        )
        if parent_index is None:
            assert token.parent is None
        if token.is_group:
            for child in token.tokens:
                assert child.parent is token
                visit(child, index)

    visit(root, None)
    return result


def test_native_cursor_delivers_exact_token_pairs_incrementally_and_keeps_input():
    text = "SELECT café, '$x$;--', /*+ hint */ $tag$漢$tag$;\nGO"
    cursor = fast_sqlparse._native.TokenCursor(text, fast_sqlparse._native._characters)
    del text
    gc.collect()

    pairs = []
    while (pair := cursor.next_token()) is not None:
        pairs.append(pair)
        assert cursor.position == len("".join(value for _, value in pairs).encode())

    assert "".join(value for _, value in pairs) == (
        "SELECT café, '$x$;--', /*+ hint */ $tag$漢$tag$;\nGO"
    )
    mapped = [(fast_sqlparse._NATIVE_TOKEN_TYPES[kind], value) for kind, value in pairs]
    expected = [
        (tuple(kind) if kind is not None else None, value)
        for kind, value in reference_tokenize(
            "SELECT café, '$x$;--', /*+ hint */ $tag$漢$tag$;\nGO"
        )
    ]
    assert [(tuple(kind), value) for kind, value in mapped] == expected


@pytest.mark.parametrize(
    "text",
    [
        "SELECT a, b FROM t WHERE a = 1;",
        "SELECT café, '🐙;漢字', e\u0301 FROM 表; -- fin\nSELECT 'á';",
        "SELECT a, b FROM tab WHERE a = 123;\n" * 8,
        "SELECT " + ", ".join(f"c{i}" for i in range(40)) + " FROM tab;",
        "SELECT " + "(" * 20 + "1" + ")" * 20 + ";",
        "BEGIN; SELECT 1; END; SELECT 2;",
        "select /* leading */ a -- tail\nfrom t;",
        "select (a from t;",
    ],
)
def test_complete_native_token_parse_matches_reference_tree_and_mutability(text):
    expected = reference_parse(text)
    actual, route = fast_sqlparse._parse_complete_with_route(
        text, native_tokens=True
    )

    assert [tree_shape(statement) for statement in actual] == [
        tree_shape(statement) for statement in expected
    ]
    assert [tree_observations(statement) for statement in actual] == [
        tree_observations(statement) for statement in expected
    ]
    assert all(type(statement) is sql.Statement for statement in actual)
    assert route["backend"] == "hybrid"
    assert route["stages"]["scan"] == "native resumable Rust cursor"
    assert route["stages"]["statement_segmentation"] == "Python StatementSplitter"
    assert route["tokens"]["native"] > 0
    assert route["tokens"]["owned"] == 0

    if actual:
        actual_leaf = next(actual[0].flatten())
        expected_leaf = next(expected[0].flatten())
        actual_parent = actual_leaf.parent
        expected_parent = expected_leaf.parent
        actual_leaf.value = "MUTATED"
        expected_leaf.value = "MUTATED"
        assert next(actual[0].flatten()) is actual_leaf
        assert next(expected[0].flatten()) is expected_leaf
        assert actual_leaf.parent is actual_parent
        assert expected_leaf.parent is expected_parent
        assert str(actual[0]) == str(expected[0])


def _second_statement_kind(native_tokens):
    current = lexer.Lexer.get_default_instance()
    current.default_initialization()
    stream, stack = fast_sqlparse._parse_stream_with_route(
        "SELECT 1; SELECT bridgewitness;", native_tokens=native_tokens
    )
    first = next(stream)
    source = stack._token_source
    if native_tokens:
        assert source.route_report()["tokens"]["native"] > 0
    current.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
    second = next(stream)
    kind = next(
        token.ttype for token in second.flatten() if token.value == "bridgewitness"
    )
    return first, kind, source.route_report() if source is not None else None


def test_cursor_observes_keyword_changes_after_reference_lookahead():
    _, owned_kind, _ = _second_statement_kind(native_tokens=False)
    _, candidate_kind, route = _second_statement_kind(native_tokens=True)

    assert owned_kind is tokens.Keyword
    assert candidate_kind is tokens.Keyword
    assert route["backend"] == "hybrid"
    assert route["tokens"]["native"] > 0
    assert route["tokens"]["owned"] > 0
    assert route["stages"]["scan"] == (
        "native resumable cursor, then owned Python continuation"
    )


def test_changed_keyword_does_not_reclassify_buffered_lookahead():
    text = "SELECT 1; lookaheadwitness lookaheadwitness;"

    def observe_fast(native_tokens):
        current = lexer.Lexer.get_default_instance()
        current.default_initialization()
        stream, stack = fast_sqlparse._parse_stream_with_route(
            text, native_tokens=native_tokens
        )
        next(stream)
        current.add_keywords({"LOOKAHEADWITNESS": tokens.Keyword})
        second = next(stream)
        observed = [
            (token.value, tuple(token.ttype))
            for token in second.flatten()
            if token.value == "lookaheadwitness"
        ]
        route = stack._token_source.route_report() if native_tokens else None
        return observed, route

    reference_lexer = ReferenceLexer.get_default_instance()
    reference_lexer.default_initialization()
    try:
        reference_stream = reference_parsestream(text)
        next(reference_stream)
        reference_lexer.add_keywords(
            {"LOOKAHEADWITNESS": reference_tokens.Keyword}
        )
        reference_second = next(reference_stream)
        expected = [
            (token.value, tuple(token.ttype))
            for token in reference_second.flatten()
            if token.value == "lookaheadwitness"
        ]
    finally:
        reference_lexer.default_initialization()

    owned, _ = observe_fast(native_tokens=False)
    candidate, route = observe_fast(native_tokens=True)
    assert expected == owned == candidate == [
        ("lookaheadwitness", tuple(reference_tokens.Name)),
        ("lookaheadwitness", tuple(reference_tokens.Keyword)),
    ]
    assert route["tokens"]["native"] > 0
    assert route["tokens"]["owned"] > 0


@pytest.mark.parametrize("first_statement", ["select 1;", "select 'é';"])
def test_public_parsestream_continuation_keeps_regex_lookbehind_context(
    monkeypatch, first_statement
):
    text = f"{first_statement} foo+bar;"
    current = lexer.Lexer.get_default_instance()
    reference_current = ReferenceLexer.get_default_instance()
    sources = []
    original_factory = fast_sqlparse._native_token_stream

    def capture_source(value, encoding):
        source = original_factory(value, encoding)
        sources.append(source)
        return source

    monkeypatch.setattr(fast_sqlparse, "_native_token_stream", capture_source)
    actual_stream = fast_sqlparse.parsestream(text)
    expected_stream = reference_parsestream(text)

    actual_first = next(actual_stream)
    expected_first = next(expected_stream)
    assert tree_shape(actual_first) == tree_shape(expected_first)
    assert sources[-1].route_report()["tokens"]["native"] > 0

    current.set_SQL_REGEX([(r"(?<=foo)\+", tokens.Keyword), *lexer.keywords.SQL_REGEX])
    reference_current.set_SQL_REGEX(
        [
            (r"(?<=foo)\+", reference_tokens.Keyword),
            *reference_lexer_module.keywords.SQL_REGEX,
        ]
    )

    actual_second = next(actual_stream)
    expected_second = next(expected_stream)
    actual_pairs = [
        (tuple(token.ttype), token.value) for token in actual_second.flatten()
    ]
    expected_pairs = [
        (tuple(token.ttype), token.value) for token in expected_second.flatten()
    ]

    assert actual_pairs == expected_pairs
    assert (tuple(tokens.Keyword), "+") in actual_pairs
    assert sources[-1].route_report()["tokens"]["owned"] > 0
    with pytest.raises(StopIteration):
        next(actual_stream)
    with pytest.raises(StopIteration):
        next(expected_stream)


def test_surrogate_input_falls_back_lazily_and_keeps_route(monkeypatch):
    text = "SELECT '\ud800'; SELECT 2;"
    sources = []
    original_factory = fast_sqlparse._native_token_stream

    def capture_source(value, encoding):
        source = original_factory(value, encoding)
        sources.append(source)
        return source

    monkeypatch.setattr(fast_sqlparse, "_native_token_stream", capture_source)
    stream = fast_sqlparse.parsestream(text)
    assert sources == []

    actual = tuple(stream)
    expected = reference_parse(text)
    assert [tree_shape(statement) for statement in actual] == [
        tree_shape(statement) for statement in expected
    ]
    assert len(sources) == 1
    route = sources[0].route_report()
    assert route["backend"] == "owned"
    assert route["tokens"]["native"] == 0
    assert route["tokens"]["owned"] > 0
    assert fast_sqlparse._parse_route("parsestream", text)["backend"] == "owned"


@pytest.mark.parametrize(
    "change,expected_kind",
    [
        ("add", tokens.Keyword),
        ("clear-and-reconfigure", tokens.Keyword),
        ("same-size-mutation", tokens.Keyword),
        ("reset", tokens.Name),
    ],
)
def test_supported_lexer_changes_between_lazy_iterations(change, expected_kind):
    current = lexer.Lexer.get_default_instance()
    stream, stack = fast_sqlparse._parse_stream_with_route(
        "SELECT 1; SELECT bridgewitness;", native_tokens=True
    )
    next(stream)

    if change == "add":
        current.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
    elif change == "clear-and-reconfigure":
        current.clear()
        current.set_SQL_REGEX(lexer.keywords.SQL_REGEX)
        current.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
    elif change == "same-size-mutation":
        dictionary = {"BRIDGEWITNESS": tokens.Name}
        current.add_keywords(dictionary)
        dictionary["BRIDGEWITNESS"] = tokens.Keyword
    else:
        current.default_initialization()

    second = next(stream)
    actual_kind = next(
        token.ttype for token in second.flatten() if token.value == "bridgewitness"
    )
    assert actual_kind is expected_kind
    route = stack._token_source.route_report()
    assert route["backend"] == "hybrid"
    assert route["tokens"]["native"] > 0
    if change == "reset":
        assert route["tokens"]["owned"] == 0
        assert route["stages"]["scan"] == "native resumable Rust cursor"
    else:
        assert route["tokens"]["owned"] > 0


def test_configuration_changed_before_first_pull_uses_owned_lexer():
    current = lexer.Lexer.get_default_instance()
    stream, stack = fast_sqlparse._parse_stream_with_route(
        "SELECT beforefirstpull;", native_tokens=True
    )
    current.add_keywords({"BEFOREFIRSTPULL": tokens.Keyword})
    statement = next(stream)

    assert next(
        token.ttype for token in statement.flatten() if token.value == "beforefirstpull"
    ) is tokens.Keyword
    route = stack._token_source.route_report()
    assert route["backend"] == "owned"
    assert route["tokens"] == {"native": 0, "owned": 4}


def test_custom_lexer_configuration_at_parse_start_uses_owned_route():
    lexer.Lexer.get_default_instance().add_keywords(
        {"CUSTOMATSTART": tokens.Keyword}
    )
    statements, route = fast_sqlparse._parse_complete_with_route(
        "SELECT customatstart;", native_tokens=True
    )

    assert next(
        token.ttype
        for token in statements[0].flatten()
        if token.value == "customatstart"
    ) is tokens.Keyword
    assert route["backend"] == "owned"
    assert route["tokens"]["native"] == 0
    assert route["tokens"]["owned"] > 0


def test_owned_input_error_stays_lazy_and_matches_reference():
    expected_stream = reference_parsestream(object())
    actual_stream, stack = fast_sqlparse._parse_stream_with_route(
        object(), native_tokens=True
    )
    assert stack._token_source is None

    with pytest.raises(TypeError) as expected_error:
        next(expected_stream)
    with pytest.raises(TypeError) as actual_error:
        next(actual_stream)

    assert str(actual_error.value) == str(expected_error.value)
    route = stack._token_source.route_report()
    assert route["backend"] == "owned"
    assert route["tokens"]["native"] == 0


@pytest.mark.parametrize(
    "value,encoding",
    [
        (b"select 1; select 2", None),
        (b"select \xe9", "latin-1"),
        ("stream", None),
        ("select \ud800", None),
    ],
)
def test_unsupported_candidate_inputs_preserve_owned_route(value, encoding):
    if value == "stream":
        value = StringIO("select 1; select 2")
    try:
        expected_value = (
            StringIO(value.getvalue()) if isinstance(value, StringIO) else value
        )
        expected = reference_parse(expected_value, encoding=encoding)
    except Exception as error:
        with pytest.raises(type(error), match=str(error)):
            fast_sqlparse._parse_complete_with_route(
                value, encoding, native_tokens=True
            )
        return

    actual, route = fast_sqlparse._parse_complete_with_route(
        StringIO(value.getvalue()) if isinstance(value, StringIO) else value,
        encoding,
        native_tokens=True,
    )
    assert [tree_shape(statement) for statement in actual] == [
        tree_shape(statement) for statement in expected
    ]
    assert route["backend"] == "owned"
    assert route["tokens"]["native"] == 0


def test_candidate_public_parse_and_parsestream_remain_lazy(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_PARSE_ENABLED", True)
    text = "SELECT 1; SELECT (2 + 3);"

    actual = fast_sqlparse.parse(text)
    expected = reference_parse(text)
    assert [tree_shape(statement) for statement in actual] == [
        tree_shape(statement) for statement in expected
    ]

    streamed = fast_sqlparse.parsestream(text)
    assert iter(streamed) is streamed
    assert tree_shape(next(streamed)) == tree_shape(expected[0])
    assert tree_shape(next(streamed)) == tree_shape(expected[1])
    with pytest.raises(StopIteration):
        next(streamed)


def test_default_public_parse_and_parsestream_use_the_native_cursor(monkeypatch):
    assert fast_sqlparse._NATIVE_PARSE_ENABLED
    sources = []
    original_factory = fast_sqlparse._native_token_stream

    def capture_source(value, encoding):
        source = original_factory(value, encoding)
        sources.append(source)
        return source

    monkeypatch.setattr(fast_sqlparse, "_native_token_stream", capture_source)
    text = "SELECT 1; SELECT 2;"

    assert [tree_shape(statement) for statement in fast_sqlparse.parse(text)] == [
        tree_shape(statement) for statement in reference_parse(text)
    ]
    parse_route = sources[-1].route_report()
    assert parse_route["tokens"]["native"] > 0
    assert parse_route["tokens"]["owned"] == 0

    streamed = fast_sqlparse.parsestream(text)
    assert tree_shape(next(streamed)) == tree_shape(reference_parse(text)[0])
    stream_route = sources[-1].route_report()
    assert stream_route["tokens"]["native"] > 0
    assert stream_route["tokens"]["owned"] == 0


def test_grouping_resource_error_still_occurs_in_python_after_native_scan(monkeypatch):
    monkeypatch.setattr(grouping, "MAX_GROUPING_TOKENS", 0)
    monkeypatch.setattr(reference_grouping, "MAX_GROUPING_TOKENS", 0)
    stream, stack = fast_sqlparse._parse_stream_with_route(
        "SELECT (a);", native_tokens=True
    )
    with pytest.raises(fast_sqlparse.exceptions.SQLParseError) as actual_error:
        next(stream)
    with pytest.raises(Exception) as expected_error:
        reference_parse("SELECT (a);")

    assert type(actual_error.value).__name__ == type(expected_error.value).__name__
    assert str(actual_error.value) == str(expected_error.value)
    route = stack._token_source.route_report()
    assert route["tokens"]["native"] > 0
