"""M3-C experimental native identifier-list grouping comparisons."""

import pytest
from sqlparse import (
    parse as reference_parse,
    sql as reference_sql,
    tokens as reference_T,
)
from sqlparse.engine import (
    FilterStack as ReferenceFilterStack,
    grouping as reference_grouping,
)

import fast_sqlparse
from benchmarks import m3_c_grouping
from benchmarks.tree_comparison import check_parent_links, tree_shape
from fast_sqlparse import sql, tokens as T
from fast_sqlparse.engine import FilterStack, grouping


def flatten(token):
    yield token
    if token.is_group:
        for child in token.tokens:
            yield from flatten(child)


def test_m3_c_harness_keeps_native_token_delivery_out_of_candidate_comparison(
    monkeypatch,
):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_PARSE_ENABLED", True)
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", False
    )
    # set_backend configures every private grouping switch. Restore the active
    # production cluster as well as this experiment's switch after the witness.
    for name in ("_NATIVE_GROUP_PLAN_ENABLED", "_NATIVE_GROUP_CLUSTER_ENABLED"):
        monkeypatch.setattr(grouping, name, getattr(grouping, name))

    m3_c_grouping.set_backend(fast_sqlparse, "candidate")

    route = fast_sqlparse._parse_route("parse", "SELECT a, b FROM t;")
    assert fast_sqlparse._NATIVE_PARSE_ENABLED is False
    assert route["backend"] == "owned"
    assert route["stages"]["scan"] == "owned Python Lexer.get_tokens"
    assert grouping._NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED is True


@pytest.mark.parametrize("text", [
    "SELECT a, b, c FROM t WHERE x=1;",
    "SELECT f(a, b), c FROM t; SELECT x, y FROM u;",
    "SELECT (a, b), c FROM t;",
    "INSERT INTO t(a, b) VALUES (1, 2), (3, 4);",
    "CREATE TABLE t (p_a VARCHAR, p_b INTEGER);",
    "SELECT a, /* attached */ b FROM t;",
    "SELECT a, b FROM t WHERE x = ;",
])
def test_native_identifier_list_candidate_parse_matches_reference(monkeypatch, text):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )

    actual = fast_sqlparse.parse(text)
    expected = reference_parse(text)

    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in expected
    ]
    for statement in actual:
        assert type(statement) is sql.Statement
        check_parent_links(statement)


def test_native_identifier_list_candidate_mutates_existing_tree_and_retains_leaves(
    monkeypatch,
):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )
    actual = next(FilterStack().run("a, b, c"))
    expected = next(ReferenceFilterStack().run("a, b, c"))
    leaves = tuple(actual.flatten())
    statement_identity = id(actual)

    assert grouping.group_identifier_list(actual) is None
    assert reference_grouping.group_identifier_list(expected) is None
    assert id(actual) == statement_identity
    assert tree_shape(actual) == tree_shape(expected)
    assert tuple(actual.flatten()) == leaves
    assert all(new is old for new, old in zip(actual.flatten(), leaves, strict=True))
    check_parent_links(actual)
    assert isinstance(actual.tokens[0], sql.IdentifierList)


def test_candidate_tree_navigation_and_following_mutation_match_reference(monkeypatch):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )
    actual = next(FilterStack().run("a, b, c"))
    expected = next(ReferenceFilterStack().run("a, b, c"))
    grouping.group_identifier_list(actual)
    reference_grouping.group_identifier_list(expected)

    actual_group = actual.tokens[0]
    expected_group = expected.tokens[0]
    actual_inserted = sql.Token(T.Name, "tail")
    expected_inserted = reference_sql.Token(reference_T.Name, "tail")
    actual_group.insert_after(0, actual_inserted)
    expected_group.insert_after(0, expected_inserted)

    assert tree_shape(actual) == tree_shape(expected)
    assert actual_group.token_next(0)[1] is actual_inserted
    assert expected_group.token_next(0)[1] is expected_inserted
    assert actual_inserted.parent is actual_group
    assert expected_inserted.parent is expected_group
    check_parent_links(actual)
    check_parent_links(expected)


def test_native_candidate_preserves_custom_filter_lifecycle(monkeypatch):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )

    class RewriteName:
        def process(self, stream):
            for token_type, value in stream:
                yield token_type, "renamed" if value == "a" else value

    actual_stack = FilterStack()
    actual_stack.enable_grouping()
    actual_stack.preprocess.append(RewriteName())
    expected_stack = ReferenceFilterStack()
    expected_stack.enable_grouping()
    expected_stack.preprocess.append(RewriteName())

    actual = list(actual_stack.run("SELECT a, b FROM t;"))
    expected = list(expected_stack.run("SELECT a, b FROM t;"))

    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in expected
    ]
    check_parent_links(actual[0])


def test_unsupported_subclass_uses_owned_direct_pass(monkeypatch):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )

    class TrackingList(sql.TokenList):
        calls = 0

        def group_tokens(self, *args, **kwargs):
            self.calls += 1
            return super().group_tokens(*args, **kwargs)

    token_list = TrackingList([
        sql.Token(T.Name, "a"),
        sql.Token(T.Punctuation, ","),
        sql.Token(T.Name, "b"),
    ])

    assert grouping.group_identifier_list(token_list) is None
    assert token_list.calls == 1
    assert isinstance(token_list.tokens[0], sql.IdentifierList)
    check_parent_links(token_list)


def test_native_candidate_respects_mutable_grouping_limits(monkeypatch):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )
    monkeypatch.setattr(grouping, "MAX_GROUPING_TOKENS", None)
    statement = next(FilterStack().run("a, b"))

    assert grouping.group_identifier_list(statement) is None
    assert isinstance(statement.tokens[0], sql.IdentifierList)


def test_native_candidate_parse_keeps_lazy_statement_iteration(monkeypatch):
    monkeypatch.setattr(
        grouping, "_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED", True
    )
    stream = fast_sqlparse.parsestream("SELECT a, b; SELECT c, d;")

    first = next(stream)
    second = next(stream)

    assert [str(first), str(second)] == ["SELECT a, b; ", "SELECT c, d;"]
    check_parent_links(first)
    check_parent_links(second)
