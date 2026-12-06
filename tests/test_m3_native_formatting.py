import pytest
import sqlparse

import fast_sqlparse
from benchmarks import m3_b_formatting
from fast_sqlparse import filters, lexer, tokens
from fast_sqlparse.engine import grouping
from fast_sqlparse.exceptions import SQLParseError


@pytest.mark.parametrize(
    ("statement", "expected"),
    [
        (
            "select id from items where id=1;",
            "SELECT id\nFROM items\nWHERE id=1;",
        ),
        (
            "select id, value from items where id=0;\n"
            "select id, value from items where id=1;",
            "SELECT id,\n       value\nFROM items\nWHERE id=0;\n\n\n"
            "SELECT id,\n       value\nFROM items\nWHERE id=1;",
        ),
        (
            "select t.c0+0 as value_0, t.c1+1 as value_1 from orders t where t.id=1;",
            "SELECT t.c0+0 AS value_0,\n       t.c1+1 AS value_1\n"
            "FROM orders t\nWHERE t.id=1;",
        ),
    ],
)
def test_native_flat_select_format_matches_reference(statement, expected, monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    options = {"reindent": True, "keyword_case": "upper"}

    assert fast_sqlparse.format(statement, **options) == expected
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )
    assert fast_sqlparse._format_route(statement, **options)["backend"] == "native"


def test_non_candidate_sql_uses_owned_formatting_without_changing_output(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    statement = "select case when id=1 then 1 else 0 end from items;"
    options = {"reindent": True, "keyword_case": "upper"}

    assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )


def test_other_option_bundles_keep_owned_filter_routes(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    statement = "select a+b /* note */ from t where x=1;"
    bundles = (
        {"keyword_case": "upper"},
        {"keyword_case": "upper", "use_space_around_operators": True},
        {"keyword_case": "upper", "strip_comments": True},
        {"keyword_case": "upper", "reindent_aligned": True},
        {"keyword_case": "upper", "output_format": "python"},
        {"keyword_case": "upper", "output_format": "php"},
    )

    for options in bundles:
        assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
        assert fast_sqlparse.format(statement, **options) == sqlparse.format(
            statement, **options
        )

    statement = "select id from items where id=1;"
    options = {"keyword_case": "upper"}
    assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )


def test_custom_lexer_configuration_keeps_the_owned_route(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    instance = lexer.Lexer.get_default_instance()
    instance.add_keywords({"ID": tokens.Keyword})
    try:
        statement = "select id from items where id=1;"
        options = {"reindent": True, "keyword_case": "upper"}

        assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
        assert fast_sqlparse.format(statement, **options) == (
            "SELECT ID\nFROM items\nWHERE ID=1;"
        )
    finally:
        instance.default_initialization()


def test_custom_reindent_filter_lifecycle_keeps_the_owned_route(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    calls = []
    original_filter = filters.ReindentFilter

    class CustomReindentFilter(original_filter):
        def process(self, statement):
            calls.append(statement)
            return super().process(statement)

    monkeypatch.setattr(filters, "ReindentFilter", CustomReindentFilter)
    statement = "select id from items where id=1;"
    options = {"reindent": True, "keyword_case": "upper"}

    assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )
    assert calls


def test_custom_grouping_limits_keep_the_owned_route(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    monkeypatch.setattr(grouping, "MAX_GROUPING_TOKENS", None)
    statement = "select id from items where id=1;"
    options = {"reindent": True, "keyword_case": "upper"}

    assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )


def test_native_candidate_does_not_bypass_owned_token_limit(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    columns = ", ".join(f"c{index} AS value_{index}" for index in range(2000))
    statement = f"select {columns} from items where id=1;"

    with pytest.raises(
        SQLParseError, match=r"Maximum number of tokens exceeded \(10000\)"
    ):
        fast_sqlparse.format(statement, reindent=True, keyword_case="upper")


def test_native_failure_is_not_hidden_by_owned_fallback(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    def fail(_sql):
        raise RuntimeError("native formatter failure")

    monkeypatch.setattr(fast_sqlparse._native, "format_simple_select", fail)
    with pytest.raises(RuntimeError, match="native formatter failure"):
        fast_sqlparse.format(
            "select id from items where id=1;",
            reindent=True,
            keyword_case="upper",
        )


def test_active_right_margin_failure_remains_owned_and_unchanged(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    statement = "select id from items where id=1;"
    options = {"right_margin": 20}

    assert fast_sqlparse._format_route(statement, **options)["backend"] == "owned"
    with pytest.raises(NotImplementedError):
        fast_sqlparse.format(statement, **options)


def test_accepted_flat_select_activates_public_native_dispatch():
    statement = "select id from items where id=1;"
    options = {"reindent": True, "keyword_case": "upper"}

    assert fast_sqlparse._NATIVE_FORMAT_ENABLED is True
    assert fast_sqlparse._format_route(statement, **options)["backend"] == "native"
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )


def test_candidate_preflight_labels_the_actual_public_result(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)
    statement = "select id from items where id=1;"
    options = {"reindent": True, "keyword_case": "upper"}
    manifest = {
        "bundles": {"primary": {"options": options, "cases": ["single"]}}
    }
    cases = {
        "single": {
            "sql": statement,
            "input_bytes": len(statement.encode("utf-8")),
            "input_sha256": "test-input",
        }
    }

    comparison = m3_b_formatting.compare_set(
        fast_sqlparse, sqlparse, cases, manifest
    )[0]

    assert comparison["route"]["backend"] == "native"
    assert "fast_sqlparse_public_call" in comparison
    assert "owned_public_call" not in comparison
    assert comparison["equal"]


def test_route_reporter_requires_the_package_route_diagnostic(monkeypatch):
    monkeypatch.delattr(fast_sqlparse, "_format_route")

    with pytest.raises(RuntimeError, match="_format_route is required"):
        m3_b_formatting.route_details(
            fast_sqlparse,
            "select id from items where id=1;",
            {"reindent": True, "keyword_case": "upper"},
        )
