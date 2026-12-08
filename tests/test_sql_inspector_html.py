"""Consumer-style HTML rendering and grouping-limit recovery differentials."""

import re
from html import escape

import sqlparse
from sqlparse import filters as reference_filters
from sqlparse.engine import (
    FilterStack as ReferenceFilterStack,
    grouping as reference_grouping,
)
from sqlparse.exceptions import SQLParseError as ReferenceSQLParseError

from fast_sqlparse import filters, sql, tokens
from fast_sqlparse.engine import FilterStack, grouping
from fast_sqlparse.exceptions import SQLParseError

SQL_INSPECTOR_FIXTURE = (
    'SELECT "readings"."station_id", "readings"."label" '
    'FROM "readings" '
    'WHERE "readings"."label" = \'café < east & west >\' '
    'ORDER BY "readings"."station_id"'
)

GROUPING_LIMIT_FIXTURE = (
    "SELECT " + "(" * 101 + "'<tag & value>'" + ")" * 101
    + " AS label FROM records WHERE record_id = 7"
)
DISPLAY_MARKER = '<span class="query-label">SQL</span> '
HTML_INDENT = re.compile(r"<br/>(?:&nbsp;)*")


def _build_sql_inspector_stack(stack_type, sql_module, token_types, indent_filter):
    marker = sql_module.Token(token_types.Other, DISPLAY_MARKER)

    class LabelQuery:
        def process(self, statement):
            statement.insert_before(0, marker)

    class EscapedHTMLSerializer:
        def process(self, statement):
            parts = []
            for token in statement.flatten():
                if token is marker or (
                    token.is_whitespace and HTML_INDENT.fullmatch(token.value)
                ):
                    parts.append(token.value)
                else:
                    parts.append(escape(token.value, quote=False))
            return "".join(parts)

    stack = stack_type()
    stack.enable_grouping()
    stack.stmtprocess.append(indent_filter(char="&nbsp;", n="<br/>"))
    stack.stmtprocess.append(LabelQuery())
    stack.postprocess.append(EscapedHTMLSerializer())
    return stack


def _fast_sql_inspector_stack():
    return _build_sql_inspector_stack(
        FilterStack, sql, tokens, filters.AlignedIndentFilter
    )


def _reference_sql_inspector_stack():
    return _build_sql_inspector_stack(
        ReferenceFilterStack,
        sqlparse.sql,
        sqlparse.tokens,
        reference_filters.AlignedIndentFilter,
    )


def _render(stack, statement):
    return "".join(stack.run(statement))


def _render_with_grouping_recovery(stack_factory, error_type, statement):
    grouped_stack = stack_factory()
    try:
        return None, _render(grouped_stack, statement)
    except error_type as error:
        retry_stack = stack_factory()
        retry_stack._grouping = False
        return str(error), _render(retry_stack, statement)


def test_sql_inspector_html_render_matches_reference_exactly():
    actual = _render(_fast_sql_inspector_stack(), SQL_INSPECTOR_FIXTURE)
    expected = _render(_reference_sql_inspector_stack(), SQL_INSPECTOR_FIXTURE)

    assert actual == expected
    assert actual.startswith(DISPLAY_MARKER + "SELECT ")
    assert "<br/>" in actual
    assert "&nbsp;" in actual
    assert "café &lt; east &amp; west &gt;" in actual


def test_grouping_limit_recovery_renders_same_query_as_reference():
    assert grouping.MAX_GROUPING_DEPTH == reference_grouping.MAX_GROUPING_DEPTH == 100
    assert (
        grouping.MAX_GROUPING_TOKENS
        == reference_grouping.MAX_GROUPING_TOKENS
        == 10000
    )

    actual_error, actual = _render_with_grouping_recovery(
        _fast_sql_inspector_stack, SQLParseError, GROUPING_LIMIT_FIXTURE
    )
    expected_error, expected = _render_with_grouping_recovery(
        _reference_sql_inspector_stack,
        ReferenceSQLParseError,
        GROUPING_LIMIT_FIXTURE,
    )

    assert actual_error == expected_error
    assert actual_error == "Maximum grouping depth exceeded (100)."
    assert actual == expected
    assert actual.startswith(DISPLAY_MARKER + "SELECT ")
    assert "&lt;tag &amp; value&gt;" in actual
