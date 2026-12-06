"""Pinned-reference witnesses for each native grouping token predicate."""

import pytest
import sqlparse
from sqlparse.engine import grouping as reference_grouping

import fast_sqlparse as fast
from benchmarks.m3_c_grouping import GROUPING_PASSES
from benchmarks.tree_comparison import check_parent_links, tree_shape
from fast_sqlparse import sql, tokens
from fast_sqlparse.engine import grouping


@pytest.fixture(autouse=True)
def enable_kernel(monkeypatch):
    current = fast.lexer.Lexer.get_default_instance()
    current.default_initialization()
    monkeypatch.setattr(grouping, "_NATIVE_GROUP_CLUSTER_ENABLED", True)
    yield
    current.default_initialization()


def _leaf(value, *type_path):
    return tuple(type_path), value


def _group(class_name, *children):
    return "group", class_name, children


def _materialize(package, part):
    if part[0] == "group":
        _, class_name, children = part
        return getattr(package.sql, class_name)(
            [_materialize(package, child) for child in children]
        )

    type_path, value = part
    token_type = (
        package.tokens.Token if "." in type_path[0] else package.tokens
    )
    for component in type_path:
        token_type = getattr(token_type, component)
    return package.sql.Token(token_type, value)


def _statement(package, parts):
    return package.sql.Statement([_materialize(package, part) for part in parts])


# Each fixture is a minimal selected-pass witness. The `changes` bit confirms the
# pinned reference operation made the intended positive/negative distinction;
# expected trees themselves always come from that independent operation.
PREDICATE_WITNESSES = (
    # group_period: Token.match uses exact token-type identity for each marker.
    ("period-punctuation-trigger", 10, (
        _leaf("left", "Name"), _leaf(".", "Punctuation"), _leaf("right", "Name"),
    ), True),
    ("period-arrow-trigger", 10, (
        _leaf("left", "Name"), _leaf("->>", "Operator"),
        _leaf("right", "Name"),
    ), True),
    ("period-punctuation-descendant-is-not-trigger", 10, (
        _leaf("left", "Name"), _leaf(".", "Punctuation", "Custom"),
        _leaf("right", "Name"),
    ), False),
    # imt(t=(...)) is exact tuple membership, not hierarchical membership.
    ("period-previous-placeholder-not-name-member", 10, (
        _leaf(":value", "Name", "Placeholder"), _leaf(".", "Punctuation"),
        _leaf("field", "Name"),
    ), False),
    ("period-following-placeholder-stays-out-of-identifier-end", 10, (
        _leaf("left", "Name"), _leaf(".", "Punctuation"),
        _leaf(":value", "Name", "Placeholder"),
    ), True),
    # group_arrays uses the same exact (Name, String.Symbol) tuple for prev.
    ("arrays-previous-name-member", 11, (
        _leaf("array", "Name"),
        _group("SquareBrackets", _leaf("[", "Punctuation"),
               _leaf("1", "Number", "Integer"), _leaf("]", "Punctuation")),
    ), True),
    ("arrays-previous-placeholder-not-name-member", 11, (
        _leaf(":array", "Name", "Placeholder"),
        _group("SquareBrackets", _leaf("[", "Punctuation"),
               _leaf("1", "Number", "Integer"), _leaf("]", "Punctuation")),
    ), False),
    # group_identifier's t=(String.Symbol, Name) is exact tuple membership.
    ("identifier-canonical-name", 12, (_leaf("name", "Name"),), True),
    ("identifier-placeholder-is-not-name-parent", 12, (
        _leaf(":name", "Name", "Placeholder"),
    ), False),
    ("identifier-dotted-name-component-is-not-path", 12, (
        _leaf(":name", "Name.Placeholder"),
    ), False),
    # group_order uses token_next_by(t=Keyword.Order): hierarchical membership.
    ("order-canonical-type", 13, (
        _group("Identifier", _leaf("field", "Name")),
        _leaf(" ", "Whitespace"), _leaf("DESC", "Keyword", "Order"),
    ), True),
    ("order-immediate-canonical-descendant", 13, (
        _group("Identifier", _leaf("field", "Name")),
        _leaf(" ", "Whitespace"),
        _leaf("DESC", "Keyword", "Order", "Custom"),
    ), True),
    ("order-nested-canonical-descendant", 13, (
        _group("Identifier", _leaf("field", "Name")),
        _leaf(" ", "Whitespace"),
        _leaf("DESC", "Keyword", "Order", "Custom", "Nested"),
    ), True),
    ("order-dotted-component-is-not-canonical-path", 13, (
        _group("Identifier", _leaf("field", "Name")),
        _leaf(" ", "Whitespace"), _leaf("DESC", "Keyword", "Order.Custom"),
    ), False),
    ("order-number-parent-membership-is-hierarchical", 13, (
        _leaf("2", "Number", "Integer", "Custom"),
        _leaf(" ", "Whitespace"), _leaf("DESC", "Keyword", "Order"),
    ), True),
    # Typecast and timezone-cast marker tests preserve exact matching.
    ("typecast-canonical-punctuation", 14, (
        _leaf("value", "Name"), _leaf("::", "Punctuation"),
        _leaf("text", "Name"),
    ), True),
    ("typecast-punctuation-descendant-is-not-trigger", 14, (
        _leaf("value", "Name"), _leaf("::", "Punctuation", "Custom"),
        _leaf("text", "Name"),
    ), False),
    ("tzcast-canonical-type", 15, (
        _leaf("value", "Name"), _leaf("AT TIME ZONE", "Keyword", "TZCast"),
        _leaf("'UTC'", "String", "Single"),
    ), True),
    ("tzcast-descendant-is-not-exact-equality", 15, (
        _leaf("value", "Name"),
        _leaf("AT TIME ZONE", "Keyword", "TZCast", "Custom"),
        _leaf("'UTC'", "String", "Single"),
    ), False),
    ("tzcast-following-keyword-match-is-exact", 15, (
        _leaf("value", "Name"), _leaf("AT TIME ZONE", "Keyword", "TZCast"),
        _leaf("AS", "Keyword"),
    ), True),
    ("tzcast-following-keyword-descendant-does-not-match", 15, (
        _leaf("value", "Name"), _leaf("AT TIME ZONE", "Keyword", "TZCast"),
        _leaf("AS", "Keyword", "Custom"),
    ), False),
    # TypedLiteral M_OPEN/M_CLOSE/M_EXTEND use exact Token.match predicates.
    ("typed-literal-builtin-open", 16, (
        _leaf("x", "Name"), _leaf(" ", "Whitespace"),
        _leaf("DATE", "Name", "Builtin"), _leaf("'2020-01-01'", "String", "Single"),
    ), True),
    ("typed-literal-timestamp-keyword-open", 16, (
        _leaf("x", "Name"), _leaf(" ", "Whitespace"),
        _leaf("TIMESTAMP", "Keyword"), _leaf("'2020-01-01'", "String", "Single"),
    ), True),
    ("typed-literal-timestamp-descendant-not-open", 16, (
        _leaf("x", "Name"), _leaf(" ", "Whitespace"),
        _leaf("TIMESTAMP", "Keyword", "Custom"),
        _leaf("'2020-01-01'", "String", "Single"),
    ), False),
    ("typed-literal-single-string-close-is-exact", 16, (
        _leaf("x", "Name"), _leaf(" ", "Whitespace"),
        _leaf("DATE", "Name", "Builtin"),
        _leaf("'2020-01-01'", "String", "Single", "Custom"),
    ), False),
    ("typed-literal-extension-keyword-exact", 16, (
        _leaf("x", "Name"), _leaf(" ", "Whitespace"),
        _leaf("INTERVAL", "Name", "Builtin"), _leaf("'1'", "String", "Single"),
        _leaf("DAY", "Keyword"),
    ), True),
    ("typed-literal-extension-descendant-is-not-match", 16, (
        _leaf("x", "Name"), _leaf(" ", "Whitespace"),
        _leaf("INTERVAL", "Name", "Builtin"), _leaf("'1'", "String", "Single"),
        _leaf("DAY", "Keyword", "Custom"),
    ), True),
    # Operator and Comparison share exact operand tuple membership but have
    # different marker predicates (tuple membership versus TokenType equality).
    ("operator-canonical-trigger-and-placeholder-operand", 17, (
        _leaf(":left", "Name", "Placeholder"), _leaf("+", "Operator"),
        _leaf("2", "Number", "Integer"),
    ), True),
    ("operator-wildcard-trigger-is-exact-member", 17, (
        _leaf("left", "Name"), _leaf("*", "Wildcard"), _leaf("right", "Name"),
    ), True),
    ("operator-descendant-not-exact-tuple-member", 17, (
        _leaf("left", "Name"), _leaf("+", "Operator", "Arithmetic"),
        _leaf("right", "Name"),
    ), False),
    ("operator-following-name-descendant-not-tuple-member", 17, (
        _leaf("left", "Name"), _leaf("+", "Operator"),
        _leaf("right", "Name", "Custom"),
    ), False),
    ("operator-current-time-keyword-match-is-exact", 17, (
        _leaf("CURRENT_DATE", "Keyword"), _leaf("+", "Operator"),
        _leaf("1", "Number", "Integer"),
    ), True),
    ("operator-current-time-keyword-descendant-is-not-match", 17, (
        _leaf("CURRENT_DATE", "Keyword", "Custom"), _leaf("+", "Operator"),
        _leaf("1", "Number", "Integer"),
    ), False),
    ("comparison-canonical-trigger-and-placeholder-operands", 18, (
        _leaf(":left", "Name", "Placeholder"),
        _leaf("=", "Operator", "Comparison"),
        _leaf(":right", "Name", "Placeholder"),
    ), True),
    ("comparison-marker-descendant-is-not-equal", 18, (
        _leaf("1", "Number", "Integer"),
        _leaf("=", "Operator", "Comparison", "Custom"),
        _leaf("2", "Number", "Integer"),
    ), False),
    ("comparison-hex-number-is-not-in-numerical-tuple", 18, (
        _leaf("0x1", "Number", "Hexadecimal"),
        _leaf("=", "Operator", "Comparison"), _leaf("2", "Number", "Integer"),
    ), False),
    ("comparison-null-keyword-descendant-uses-is-keyword", 18, (
        _leaf("NULL", "Keyword", "Custom"),
        _leaf("=", "Operator", "Comparison"), _leaf("2", "Number", "Integer"),
    ), True),
    # group_as has hierarchical is_keyword checks but exact DML/DDL/CTE tuple
    # membership in valid_next.
    ("as-keyword-descendant-trigger-is-hierarchical", 19, (
        _leaf("alias", "Name"), _leaf("AS", "Keyword", "Custom"),
        _leaf("label", "Name"),
    ), True),
    ("as-previous-keyword-null-is-special-case", 19, (
        _leaf("NULL", "Keyword", "Custom"), _leaf("AS", "Keyword"),
        _leaf("label", "Name"),
    ), True),
    ("as-previous-other-keyword-descendant-is-rejected", 19, (
        _leaf("SELECT", "Keyword", "Custom"), _leaf("AS", "Keyword"),
        _leaf("label", "Name"),
    ), False),
    ("as-following-canonical-dml-is-excluded", 19, (
        _leaf("alias", "Name"), _leaf("AS", "Keyword"),
        _leaf("SELECT", "Keyword", "DML"),
    ), False),
    ("as-following-dml-descendant-is-not-tuple-member", 19, (
        _leaf("alias", "Name"), _leaf("AS", "Keyword"),
        _leaf("SELECT", "Keyword", "DML", "Custom"),
    ), True),
    ("as-following-dotted-dml-component-is-not-path", 19, (
        _leaf("alias", "Name"), _leaf("AS", "Keyword"),
        _leaf("SELECT", "Keyword", "DML.Custom"),
    ), True),
    # group_aliased uses hierarchical membership in T.Number.
    ("aliased-canonical-number", 20, (
        _leaf("2", "Number", "Integer"),
        _group("Identifier", _leaf("label", "Name")),
    ), True),
    ("aliased-nested-number-descendant", 20, (
        _leaf("2", "Number", "Integer", "Custom"),
        _group("Identifier", _leaf("label", "Name")),
    ), True),
    ("aliased-dotted-number-component-is-not-path", 20, (
        _leaf("2", "Literal", "Number.Integer"),
        _group("Identifier", _leaf("label", "Name")),
    ), False),
    # Assignment's marker is exact; its Keyword exclusion is exact tuple
    # membership, so Keyword descendants are valid on either side.
    ("assignment-canonical-marker", 21, (
        _leaf("x", "Name"), _leaf(":=", "Assignment"), _leaf("1", "Number", "Integer"),
    ), True),
    ("assignment-marker-descendant-is-not-exact", 21, (
        _leaf("x", "Name"), _leaf(":=", "Assignment", "Custom"),
        _leaf("1", "Number", "Integer"),
    ), False),
    ("assignment-previous-canonical-keyword-is-excluded", 21, (
        _leaf("SELECT", "Keyword"), _leaf(":=", "Assignment"),
        _leaf("1", "Number", "Integer"),
    ), False),
    ("assignment-previous-keyword-descendant-is-not-tuple-member", 21, (
        _leaf("SELECT", "Keyword", "DML", "Custom"), _leaf(":=", "Assignment"),
        _leaf("1", "Number", "Integer"),
    ), True),
    ("assignment-following-canonical-keyword-is-excluded", 21, (
        _leaf("x", "Name"), _leaf(":=", "Assignment"), _leaf("SELECT", "Keyword"),
    ), False),
    ("assignment-following-keyword-descendant-is-not-tuple-member", 21, (
        _leaf("x", "Name"), _leaf(":=", "Assignment"),
        _leaf("SELECT", "Keyword", "DML", "Custom"),
    ), True),
    # IdentifierList uses an exact comma marker and exact operand type tuples.
    ("identifier-list-canonical-comma-and-placeholder", 23, (
        _leaf(":left", "Name", "Placeholder"), _leaf(",", "Punctuation"),
        _leaf("2", "Number", "Integer"),
    ), True),
    ("identifier-list-comma-descendant-is-not-trigger", 23, (
        _leaf("left", "Name"), _leaf(",", "Punctuation", "Custom"),
        _leaf("right", "Name"),
    ), False),
    ("identifier-list-hex-number-is-not-in-numerical-tuple", 23, (
        _leaf("left", "Name"), _leaf(",", "Punctuation"),
        _leaf("0x1", "Number", "Hexadecimal"),
    ), False),
    ("identifier-list-role-keyword-exact-match", 23, (
        _leaf("left", "Name"), _leaf(",", "Punctuation"), _leaf("role", "Keyword"),
    ), True),
    ("identifier-list-role-keyword-descendant-does-not-match", 23, (
        _leaf("left", "Name"), _leaf(",", "Punctuation"),
        _leaf("role", "Keyword", "Custom"),
    ), False),
    ("identifier-list-canonical-wildcard-member", 23, (
        _leaf("left", "Name"), _leaf(",", "Punctuation"), _leaf("*", "Wildcard"),
    ), True),
    ("identifier-list-canonical-comment-member", 23, (
        _leaf("left", "Name"), _leaf(",", "Punctuation"),
        _leaf("comment", "Comment"),
    ), True),
)


@pytest.mark.parametrize(
    ("name", "selection", "parts", "changes"),
    PREDICATE_WITNESSES,
    ids=[case[0] for case in PREDICATE_WITNESSES],
)
def test_selected_native_predicate_matches_pinned_reference(
    name, selection, parts, changes
):
    actual = _statement(fast, parts)
    expected = _statement(sqlparse, parts)
    leaves = tuple(actual.flatten())
    before = tree_shape(expected)

    getattr(reference_grouping, GROUPING_PASSES[selection])(expected)
    expected_shape = tree_shape(expected)
    assert (expected_shape != before) is changes, name

    assert fast._native.group_cluster_candidate(
        actual, sql, tokens, fast.exceptions.SQLParseError, selection
    ) is True
    assert tree_shape(actual) == expected_shape
    assert tuple(actual.flatten()) == leaves
    check_parent_links(actual)


def test_public_grouping_rejects_unsupported_tree_before_owned_fallback(monkeypatch):
    actual = sql.Statement([
        sql.Token(tuple(tokens.Name), "value"),
        sql.Token(tokens.Punctuation, "."),
        sql.Token(tokens.Name, "field"),
        sql.Token(tokens.Whitespace, " "),
        sql.Token(tokens.Name, "a"),
        sql.Token(tokens.Operator, "+"),
        sql.Token(tokens.Name, "b"),
    ])
    expected = sqlparse.sql.Statement([
        sqlparse.sql.Token(tuple(sqlparse.tokens.Name), "value"),
        sqlparse.sql.Token(sqlparse.tokens.Punctuation, "."),
        sqlparse.sql.Token(sqlparse.tokens.Name, "field"),
        sqlparse.sql.Token(sqlparse.tokens.Whitespace, " "),
        sqlparse.sql.Token(sqlparse.tokens.Name, "a"),
        sqlparse.sql.Token(sqlparse.tokens.Operator, "+"),
        sqlparse.sql.Token(sqlparse.tokens.Name, "b"),
    ])
    leaves = tuple(actual.flatten())
    calls = []
    original = fast._native.group_cluster_candidate

    def reject_before_mutation(statement, *args):
        before = tree_shape(statement)
        children = statement.tokens
        retained = tuple(children)
        used = original(statement, *args)
        calls.append(used)
        if not used:
            assert statement.tokens is children
            assert tuple(children) == retained
            assert tree_shape(statement) == before
        return used

    monkeypatch.setattr(fast._native, "group_cluster_candidate", reject_before_mutation)
    grouping.group(actual)
    reference_grouping.group(expected)

    assert calls and calls[0] is False
    assert tuple(actual.flatten()) == leaves
    assert tree_shape(actual) == tree_shape(expected)
