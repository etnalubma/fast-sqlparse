"""Observable complete-parse contracts for the parked cohesive pass planner."""

import pytest
import sqlparse

import fast_sqlparse as fast
from benchmarks.tree_comparison import check_parent_links, tree_shape
from fast_sqlparse import tokens
from fast_sqlparse.engine import grouping


@pytest.fixture(autouse=True)
def defaults(monkeypatch):
    current = fast.lexer.Lexer.get_default_instance()
    current.default_initialization()
    monkeypatch.setattr(grouping, "_NATIVE_GROUP_PLAN_ENABLED", True)
    yield
    current.default_initialization()


@pytest.mark.parametrize("text", [
    "SELECT a, b FROM t WHERE a = 1;",
    "SELECT t.a + 1 AS x, t.b + 2 AS y FROM t; SELECT z;",
    "SELECT café, '🐙;漢字' FROM 表; -- tail\nSELECT NULL;",
    "SELECT a::text, DATE '2020-01-01', x AT TIME ZONE 'UTC' FROM t;",
    "SELECT a ORDER BY a DESC; x := 1;",
    "SELECT /*+ hint */ a -- comment\nFROM t;",
    "SELECT (a, b) FROM t; SELECT CASE WHEN x THEN 1 END;",
    "SELECT x OVER window FROM t;",
    "FOREACH foo in bar LOOP foobar END LOOP",
    "SELECT x + TIMESTAMP '2020-01-01';",
])
def test_planner_preserves_recursive_public_trees_and_identity(text, monkeypatch):
    original = fast._native.grouping_plan
    calls = []

    def capture(text):
        mask = original(text)
        calls.append(mask)
        return mask

    monkeypatch.setattr(fast._native, "grouping_plan", capture)
    actual = fast.parse(text)
    expected = sqlparse.parse(text)
    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in expected
    ]
    assert len(calls) == len(actual)
    for statement in actual:
        check_parent_links(statement)
        leaf = next(statement.flatten())
        parent = leaf.parent
        leaf.value = "MUTATED"
        assert next(statement.flatten()) is leaf and leaf.parent is parent
    if "(" in text or "CASE" in text or "FOREACH" in text:
        assert None in calls
    else:
        assert all(mask is not None for mask in calls)


def test_custom_lexer_and_changed_limits_bypass_planner(monkeypatch):
    def unexpected(_text):
        raise AssertionError("planner must not run")

    monkeypatch.setattr(fast._native, "grouping_plan", unexpected)
    current = fast.lexer.Lexer.get_default_instance()
    current.add_keywords({"CUSTOMWITNESS": tokens.Keyword})
    assert fast.parse("SELECT customwitness;")
    current.default_initialization()
    monkeypatch.setattr(grouping, "MAX_GROUPING_TOKENS", 0)
    with pytest.raises(fast.exceptions.SQLParseError, match="Maximum number of tokens"):
        fast.parse("SELECT (a);")


def test_planner_failure_is_not_hidden_by_owned_fallback(monkeypatch):
    def unexpected(_text):
        raise RuntimeError("unexpected planner failure")

    monkeypatch.setattr(fast._native, "grouping_plan", unexpected)
    with pytest.raises(RuntimeError, match="unexpected planner failure"):
        fast.parse("SELECT a;")


def test_flat_operation_depth_error_matches_reference():
    text = "SELECT " + " + ".join("a" for _ in range(120)) + ";"
    with pytest.raises(sqlparse.exceptions.SQLParseError) as reference:
        sqlparse.parse(text)
    with pytest.raises(fast.exceptions.SQLParseError) as actual:
        fast.parse(text)
    assert str(actual.value) == str(reference.value)
