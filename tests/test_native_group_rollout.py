"""Automatic #114 activation, without candidate-enabling fixtures."""

import pytest
import sqlparse

import fast_sqlparse as fast
from benchmarks.tree_comparison import check_parent_links, tree_shape
from fast_sqlparse.engine import grouping
from scripts import probe_native_parsing as probe


@pytest.mark.parametrize("operation", ["parse", "parsestream"])
def test_default_public_operation_executes_native_cluster(monkeypatch, operation):
    assert grouping._NATIVE_GROUP_CLUSTER_ENABLED is True
    current = fast.lexer.Lexer.get_default_instance()
    current.default_initialization()
    original = fast._native.group_cluster_candidate
    observed = []

    def capture(*args):
        used = original(*args)
        observed.append(used)
        return used

    monkeypatch.setattr(fast._native, "group_cluster_candidate", capture)
    text = "SELECT t.a + 1 AS x, t.b FROM t; SELECT café FROM 表;"
    actual = tuple(getattr(fast, operation)(text))
    assert observed == [True, True]
    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in sqlparse.parse(text)
    ]
    for statement in actual:
        check_parent_links(statement)


def test_probe_requires_automatic_grouping_activation(monkeypatch):
    monkeypatch.setattr(grouping, "_NATIVE_GROUP_CLUSTER_ENABLED", False)
    with pytest.raises(AssertionError, match="automatic grouping"):
        probe.check_grouping_kernel()


@pytest.mark.parametrize("operation", ["parse", "parsestream"])
@pytest.mark.parametrize(
    "mutation", ["clear", "delete", "append", "replace", "reverse"]
)
def test_in_place_marker_mutations_stay_owned(monkeypatch, operation, mutation):
    fast.lexer.Lexer.get_default_instance().default_initialization()
    original = fast._native.group_cluster_candidate
    observed = []

    def capture(*args):
        used = original(*args)
        observed.append(used)
        return used

    monkeypatch.setattr(fast._native, "group_cluster_candidate", capture)
    markers = [fast.sql.TypedLiteral.M_OPEN, sqlparse.sql.TypedLiteral.M_OPEN]
    snapshots = [tuple(marker) for marker in markers]
    text = "SELECT TIMESTAMP '2020-01-01'; SELECT 'extra';"
    try:
        for module, marker in zip((fast, sqlparse), markers, strict=True):
            if mutation == "clear":
                marker.clear()
            elif mutation == "delete":
                marker.pop()
            elif mutation == "append":
                marker.append((module.tokens.Keyword, "SELECT"))
            elif mutation == "replace":
                marker[1] = (module.tokens.Keyword, "DATE")
            else:
                marker.reverse()
        assert fast.sql.TypedLiteral.M_OPEN is markers[0]
        assert not grouping._native_cluster_pristine()
        actual = tuple(getattr(fast, operation)(text))
        expected = tuple(getattr(sqlparse, operation)(text))
        assert observed == []
        assert [tree_shape(item) for item in actual] == [
            tree_shape(item) for item in expected
        ]
        for statement in actual:
            check_parent_links(statement)
    finally:
        for marker, snapshot in zip(markers, snapshots, strict=True):
            marker[:] = snapshot

    assert grouping._native_cluster_pristine()
    restored = tuple(getattr(fast, operation)(text))
    assert observed == [True, True]
    assert [tree_shape(item) for item in restored] == [
        tree_shape(item) for item in getattr(sqlparse, operation)(text)
    ]
