"""Observe public native parsing and live lexer changes without the oracle."""

from __future__ import annotations

from contextlib import contextmanager
from io import StringIO

import fast_sqlparse as fast
from fast_sqlparse import lexer, tokens


@contextmanager
def observe_sources():
    """Capture sources used by the public calls, rather than predict eligibility."""
    original = fast._native_token_stream
    sources = []

    def capture(text, encoding):
        source = original(text, encoding)
        sources.append(source)
        return source

    fast._native_token_stream = capture
    try:
        yield sources
    finally:
        fast._native_token_stream = original


def shape(token):
    if token.is_group:
        assert all(child.parent is token for child in token.tokens)
    return (
        type(token).__name__,
        tuple(token.ttype) if token.ttype is not None else None,
        token.value,
        tuple(shape(child) for child in token.tokens) if token.is_group else None,
    )


def public_call(operation, text, encoding=None):
    with observe_sources() as sources:
        result = tuple(getattr(fast, operation)(text, encoding))
    assert len(sources) == 1, "public operation bypassed native token delivery"
    return result, sources[0].route_report()


def check_default_calls():
    observations = {}
    for operation in ("parse", "parsestream"):
        text = "SELECT café, '🐙;漢字' FROM 表; -- tail\nSELECT (a + 1) FROM t;"
        expected, _ = fast._parse_complete_with_route(text, native_tokens=False)
        actual, route = public_call(operation, text)
        assert [shape(item) for item in actual] == [shape(item) for item in expected]
        assert route["backend"] == "hybrid"
        assert route["tokens"]["native"] > 0 and route["tokens"]["owned"] == 0
        leaf = next(actual[0].flatten())
        parent = leaf.parent
        leaf.value = "MUTATED"
        assert next(actual[0].flatten()) is leaf and leaf.parent is parent
        assert str(actual[0]).startswith("MUTATED")
        observations[operation] = route
    return observations


def check_lazy_change():
    current = lexer.Lexer.get_default_instance()
    try:
        with observe_sources() as sources:
            stream = fast.parsestream("SELECT 1; bridgewitness bridgewitness;")
            assert not sources, "parsestream consumed input before iteration"
            assert str(next(stream)) == "SELECT 1; "
            source = sources[0]
            assert source.route_report()["tokens"]["native"] > 0
            current.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
            second = next(stream)
            observed = [
                (item.value, tuple(item.ttype))
                for item in second.flatten() if item.value == "bridgewitness"
            ]
            assert observed == [
                ("bridgewitness", tuple(tokens.Name)),
                ("bridgewitness", tuple(tokens.Keyword)),
            ], "lookahead or resumed lexer configuration changed"
            assert list(stream) == []
        route = source.route_report()
        assert route["tokens"]["native"] > 0 and route["tokens"]["owned"] > 0
        return {"token_types": [kind for _, kind in observed], "route": route}
    finally:
        current.default_initialization()


def check_owned_inputs():
    observations = {}
    for label, text, encoding in (
        ("bytes", b"SELECT 1;", None),
        ("stream", StringIO("SELECT 1;"), None),
        ("encoding", b"SELECT '\xe9';", "latin-1"),
        ("surrogate", "SELECT '\ud800';", None),
    ):
        actual, route = public_call("parse", text, encoding)
        assert actual
        assert route["backend"] == "owned" and route["tokens"]["native"] == 0
        observations[label] = route
    current = lexer.Lexer.get_default_instance()
    try:
        current.add_keywords({"CUSTOMWITNESS": tokens.Keyword})
        actual, route = public_call("parse", "SELECT customwitness;")
        assert next(t.ttype for t in actual[0].flatten()
                    if t.value == "customwitness") is tokens.Keyword
        assert route["backend"] == "owned" and route["tokens"]["native"] == 0
        observations["custom_lexer"] = route
    finally:
        current.default_initialization()
    return observations


def check_grouping_kernel():
    from fast_sqlparse.engine import grouping

    original_setting = grouping._NATIVE_GROUP_CLUSTER_ENABLED
    assert original_setting, "automatic grouping kernel dispatcher is disabled"
    original_binding = fast._native.group_cluster_candidate
    calls = {"native": 0, "owned_fallback": 0}

    def capture(*args):
        used = original_binding(*args)
        calls["native" if used else "owned_fallback"] += 1
        return used

    text = "SELECT t.a + 1 AS first, t.b FROM t WHERE x = 1;"
    try:
        grouping._NATIVE_GROUP_CLUSTER_ENABLED = False
        owned, _ = fast._parse_complete_with_route(text, native_tokens=False)
        grouping._NATIVE_GROUP_CLUSTER_ENABLED = original_setting
        fast._native.group_cluster_candidate = capture
        routes = {}
        for operation in ("parse", "parsestream"):
            before = calls.copy()
            actual, route = public_call(operation, text)
            assert [shape(item) for item in actual] == [shape(item) for item in owned]
            observed = {name: calls[name] - before[name] for name in calls}
            assert observed == {"native": 1, "owned_fallback": 0}
            route["grouping_kernel_calls"] = observed
            route["stages"]["grouping"] = (
                "native 14-pass cluster; remaining 11 passes Python"
            )
            routes[operation] = route
        assert calls == {"native": 2, "owned_fallback": 0}
        # A canonical custom keyword mapping may use the same verified kernel.
        lexer.Lexer.get_default_instance().add_keywords({
            "SORTME": tokens.Keyword.Order.Custom,
        })
        before = calls.copy()
        custom, route = public_call("parse", "SELECT 2 SORTME;")
        assert str(custom[0]) == "SELECT 2 SORTME;"
        observed = {name: calls[name] - before[name] for name in calls}
        assert observed == {"native": 1, "owned_fallback": 0}
        route["grouping_kernel_calls"] = observed
        routes["custom_keywords"] = route
        assert calls == {"native": 3, "owned_fallback": 0}
        return {"calls": calls, "routes": routes, "default_enabled": original_setting}
    finally:
        fast._native.group_cluster_candidate = original_binding
        grouping._NATIVE_GROUP_CLUSTER_ENABLED = original_setting
        lexer.Lexer.get_default_instance().default_initialization()


def run():
    assert fast._native is not None
    assert fast._NATIVE_PARSE_ENABLED, "native parse dispatcher is disabled"
    lexer.Lexer.get_default_instance().default_initialization()
    return {
        "default": check_default_calls(),
        "lazy_change": check_lazy_change(),
        "owned": check_owned_inputs(),
        "grouping_kernel": check_grouping_kernel(),
    }
