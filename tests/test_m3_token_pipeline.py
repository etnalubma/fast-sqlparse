"""Separate public-iteration and lazy token-preserving segmentation contracts."""

from io import StringIO

import pytest
import sqlparse as reference

import fast_sqlparse as fast
from benchmarks import m3_c_grouping as workloads
from benchmarks.tree_comparison import check_parent_links, tree_shape
from benchmarks.verification import generated_cases
from fast_sqlparse import lexer, tokens


@pytest.fixture(autouse=True)
def prototype(monkeypatch):
    current = lexer.Lexer.get_default_instance()
    expected = reference.lexer.Lexer.get_default_instance()
    current.default_initialization()
    expected.default_initialization()
    monkeypatch.setattr(fast, "_NATIVE_SEGMENTATION_ENABLED", True)
    # Accept the two API surfaces separately; tokenization is enabled only in
    # public-iteration witnesses, not implicitly by parse segmentation.
    yield
    current.default_initialization()
    expected.default_initialization()


def pairs(stream):
    return [(tuple(kind), value) for kind, value in stream]


def shapes(statements):
    for statement in statements:
        assert statement.parent is None
        check_parent_links(statement)
    return [tree_shape(s) for s in statements]


_, SHARED = workloads.load_inputs()
REVIEW_SQL = [
    "BEGIN (); SELECT 1; END; SELECT 2;",
    "BEGIN ( ); SELECT 1; END; SELECT 2;",
    "BEGIN ); SELECT 1; END; SELECT 2;",
    "BEGIN TRAN; SELECT 1; END; SELECT 2;",
    "BEGIN DISTRIBUTED; SELECT 1; END; SELECT 2;",
    "TRAN DISTRIBUTED",
]
TEXTS = (
    [case["sql"] for case in SHARED.values()]
    + [
        "",
        " \n\t",
        "SELECT 1; -- tail\n  /* next */ SELECT 2;",
        "SELECT 1;\nGO 2\nSELECT 3; go\nSELECT 4;",
        "BEGIN /*+ hint */; SELECT 1; END; SELECT 2;",
        "BEGIN --+ hint\n; SELECT 1; END; SELECT 2;",
        "CREATE FUNCTION x() BEGIN DECLARE x INT; WHILE x DO SELECT 1; END WHILE; END;",
        "SELECT ))(; END; SELECT 'unterminated;",
    ]
    + REVIEW_SQL
)


@pytest.mark.parametrize("text", TEXTS)
@pytest.mark.parametrize("operation", ["parse", "parsestream"])
def test_complete_trees_and_actual_stages(text, operation):
    actual = tuple(getattr(fast, operation)(text))
    expected = tuple(getattr(reference, operation)(text))
    assert shapes(actual) == shapes(expected)
    _, route = fast._parse_complete_with_route(text, native_tokens=True)
    assert route["tokens"]["owned"] == 0
    if actual:
        assert route["statements"]["native_segmented"] == len(actual)
        assert route["stages"]["statement_segmentation"] == (
            "native SplitState statement batches"
        )


@pytest.mark.parametrize("case", generated_cases(), ids=lambda case: case.id)
def test_existing_generated_reference_witnesses(case):
    assert shapes(fast.parse(case.sql)) == shapes(reference.parse(case.sql))


@pytest.mark.parametrize("entry", ["tokenize", "get_tokens"])
@pytest.mark.parametrize("text", TEXTS)
def test_public_tokens_exact_and_native(monkeypatch, entry, text):
    monkeypatch.setattr(lexer, "_NATIVE_TOKENIZE_ENABLED", True)
    calls = []
    cursor = fast._native.TokenCursor

    def capture(*args):
        result = cursor(*args)
        calls.append(result)
        return result

    monkeypatch.setattr(fast._native, "TokenCursor", capture)
    actual = (
        lexer.tokenize(text)
        if entry == "tokenize"
        else lexer.Lexer.get_default_instance().get_tokens(text)
    )
    assert not calls
    assert pairs(actual) == pairs(reference.lexer.tokenize(text))
    assert len(calls) == 1
    assert calls[0].position == len(text.encode())


def change_lexer(current, package, change):
    if change == "add":
        current.add_keywords({"WITNESS": package.tokens.Keyword})
    elif change == "in-place":
        # The dictionary is not shared with the module defaults.
        current._keywords = [dictionary.copy() for dictionary in current._keywords]
        current._keywords[0]["WITNESS"] = package.tokens.Keyword
    elif change == "regex":
        current.set_SQL_REGEX(
            [(r"(?<=;)witness", package.tokens.Keyword), *package.keywords.SQL_REGEX]
        )
    elif change == "clear":
        current.clear()
    elif change == "reconfigure":
        current.clear()
        current.set_SQL_REGEX(package.keywords.SQL_REGEX)
        current.add_keywords({"WITNESS": package.tokens.Keyword})
    else:
        current.default_initialization()


@pytest.mark.parametrize(
    "change", ["add", "in-place", "regex", "clear", "reconfigure", "reset"]
)
@pytest.mark.parametrize("before_first", [False, True])
def test_public_configuration_is_live_at_each_pull(monkeypatch, change, before_first):
    monkeypatch.setattr(lexer, "_NATIVE_TOKENIZE_ENABLED", True)
    current = lexer.Lexer.get_default_instance()
    expected = reference.lexer.Lexer.get_default_instance()
    actual_stream = lexer.tokenize(";witness witness;")
    expected_stream = reference.lexer.tokenize(";witness witness;")
    if not before_first:
        assert pairs([next(actual_stream)]) == pairs([next(expected_stream)])
    change_lexer(current, lexer, change)
    change_lexer(expected, reference.lexer, change)
    assert pairs(actual_stream) == pairs(expected_stream)


@pytest.mark.parametrize(
    "change", ["add", "in-place", "regex", "clear", "reconfigure", "reset"]
)
def test_lazy_lookahead_then_live_full_source_continuation(change):
    text = "SELECT 1; witness;witness witness; SELECT 3;"
    stream, stack = fast._parse_stream_with_route(text, native_tokens=True)
    expected_stream = reference.parsestream(text)
    first = next(stream)
    assert tree_shape(first) == tree_shape(next(expected_stream))
    current = lexer.Lexer.get_default_instance()
    expected = reference.lexer.Lexer.get_default_instance()
    change_lexer(current, lexer, change)
    change_lexer(expected, reference.lexer, change)
    actual = tuple(stream)
    wanted = tuple(expected_stream)
    assert shapes(actual) == shapes(wanted)
    # The consumed next-statement token retains its original classification.
    assert next(actual[0].flatten()).ttype is tokens.Name
    route = stack._token_source.route_report()
    assert route["tokens"]["native"] > 0
    assert route["statements"]["native_segmented"] >= 1
    if change != "reset":
        assert route["statements"]["owned_segmented"] > 0


def test_identity_navigation_and_mutations_across_lazy_resumption():
    actual_stream = fast.parsestream("SELECT a, b FROM t; SELECT c;")
    expected_stream = reference.parsestream("SELECT a, b FROM t; SELECT c;")
    actual, expected = next(actual_stream), next(expected_stream)
    retained_list = actual.tokens
    leaf = next(actual.flatten())
    parent = leaf.parent
    for root, package in ((actual, fast), (expected, reference)):
        first = next(root.flatten())
        assert root.token_index(first) == 0
        assert root.token_next(0)[0] == 2
        first.value = "MUTATED"
        root.insert_after(first, package.sql.Token(package.tokens.Name, "inserted"))
    assert shapes([actual]) == shapes([expected])
    assert actual.tokens is retained_list
    assert next(actual.flatten()) is leaf and leaf.parent is parent
    assert shapes(tuple(actual_stream)) == shapes(tuple(expected_stream))
    assert actual.tokens is retained_list and next(actual.flatten()) is leaf


@pytest.mark.parametrize(
    "value,encoding",
    [
        (b"select 1; select 2", None),
        (b"select \xe9", "latin-1"),
        ("select \ud800; select 2;", None),
        ("select 1", "utf-8"),
    ],
)
def test_unsupported_inputs_stay_owned(monkeypatch, value, encoding):
    monkeypatch.setattr(lexer, "_NATIVE_TOKENIZE_ENABLED", True)
    assert pairs(lexer.tokenize(value, encoding)) == pairs(
        reference.lexer.tokenize(value, encoding)
    )
    actual, route = fast._parse_complete_with_route(value, encoding, native_tokens=True)
    assert shapes(actual) == shapes(reference.parse(value, encoding))
    assert route["tokens"]["native"] == 0


def test_streams_subclasses_filters_and_lazy_errors(monkeypatch):
    monkeypatch.setattr(lexer, "_NATIVE_TOKENIZE_ENABLED", True)
    assert pairs(lexer.tokenize(StringIO("select 1"))) == pairs(
        reference.lexer.tokenize(StringIO("select 1"))
    )

    class Custom(lexer.Lexer):
        def is_keyword(self, value):
            return tokens.Name, value

    custom = Custom()
    custom.default_initialization()
    assert pairs(custom.get_tokens("witness")) == [(tuple(tokens.Name), "witness")]

    class Filter:
        def process(self, stream):
            for kind, value in stream:
                yield kind, value.replace("witness", "changed")

    stack = fast.engine.FilterStack()
    stack._native_token_delivery = True
    stack.preprocess.append(Filter())
    assert str(next(stack.run("select witness;"))) == "select changed;"
    assert stack._token_source is None
    for make in (lexer.tokenize, fast.parsestream):
        stream = make(object())
        with pytest.raises(TypeError, match="Expected text or file-like object"):
            next(stream)


def test_native_failure_propagates_lazily(monkeypatch):
    def broken(*args):
        raise RuntimeError("native witness")

    monkeypatch.setattr(fast._native, "TokenCursor", broken)
    for public_tokens in (False, True):
        monkeypatch.setattr(lexer, "_NATIVE_TOKENIZE_ENABLED", public_tokens)
        stream = (
            lexer.tokenize("select 1")
            if public_tokens
            else fast.parsestream("select 1")
        )
        with pytest.raises(RuntimeError, match="native witness"):
            next(stream)


def test_limits_remain_owned_and_lazy(monkeypatch):
    from sqlparse.engine import grouping as expected_grouping

    from fast_sqlparse.engine import grouping

    monkeypatch.setattr(grouping, "MAX_GROUPING_TOKENS", 0)
    monkeypatch.setattr(expected_grouping, "MAX_GROUPING_TOKENS", 0)
    stream = fast.parsestream("SELECT (a);")
    with pytest.raises(fast.exceptions.SQLParseError) as actual:
        next(stream)
    with pytest.raises(reference.exceptions.SQLParseError) as expected:
        reference.parse("SELECT (a);")
    assert str(actual.value) == str(expected.value)


@pytest.mark.parametrize("hint", ["/*+ hint */", "--+ hint\n"])
def test_shared_split_state_keeps_hint_type_membership_exact(hint):
    text = f"BEGIN {hint}; SELECT 1; END; SELECT 2;"
    result, route = fast._split_with_backend(text)
    assert route == "native"
    assert result == reference.split(text)


def test_cursor_retains_source_and_exactly_one_lookahead():
    text = "SELECT '漢'; witness later;"
    cursor = fast._native.TokenCursor(text, fast._native._characters)
    del text
    first = cursor.next_statement()
    assert "".join(value for _, value in first) == "SELECT '漢'; "
    assert cursor.position == len("SELECT '漢'; witness".encode())
    assert cursor.next_token() == ("Name", "witness")
    assert cursor.next_token() == ("Whitespace", " ")


def test_configured_lexer_before_parse_pull_stays_owned():
    stream, stack = fast._parse_stream_with_route("SELECT witness;", native_tokens=True)
    lexer.Lexer.get_default_instance().add_keywords({"WITNESS": tokens.Keyword})
    first = next(stream)
    assert (
        next(t for t in first.flatten() if t.value == "witness").ttype is tokens.Keyword
    )
    assert stack._token_source.route_report()["tokens"]["native"] == 0


@pytest.mark.parametrize("text", REVIEW_SQL)
@pytest.mark.parametrize("strip_semicolon", [False, True])
def test_review_split_witnesses_remain_exact_and_native(text, strip_semicolon):
    actual, route = fast._split_with_backend(text, strip_semicolon=strip_semicolon)
    assert route == "native"
    assert actual == reference.split(text, strip_semicolon=strip_semicolon)


@pytest.mark.parametrize("native_delivery", [False, True])
@pytest.mark.parametrize("metadata", ["filter metadata", lambda: ()])
def test_filter_token_metadata_never_selects_statement_delivery(
    monkeypatch, native_delivery, metadata
):
    monkeypatch.setattr(fast, "_NATIVE_SEGMENTATION_ENABLED", False)
    monkeypatch.setattr(lexer, "_NATIVE_TOKENIZE_ENABLED", False)

    class TokenPairs:
        def __init__(self, stream):
            self.stream = stream
            self.statements = metadata

        def __iter__(self):
            return iter(self.stream)

    class Filter:
        def process(self, stream):
            return TokenPairs(stream)

    actual_stack = fast.engine.FilterStack()
    actual_stack._native_token_delivery = native_delivery
    expected_stack = reference.engine.FilterStack()
    for stack in (actual_stack, expected_stack):
        stack.enable_grouping()
        stack.preprocess.append(Filter())
    text = "SELECT 1; SELECT 2;"
    actual = tuple(actual_stack.run(text))
    assert shapes(actual) == shapes(tuple(expected_stack.run(text)))
    assert [str(statement) for statement in actual] == ["SELECT 1; ", "SELECT 2;"]
    assert actual_stack._token_source is None
