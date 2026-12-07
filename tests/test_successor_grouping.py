"""Owned parse and grouping behavior against the pinned reference."""

import inspect
from contextlib import redirect_stdout
from io import StringIO

import pytest
from sqlparse import (
    parse as reference_parse,
    sql as reference_sql,
    tokens as reference_tokens,
)
from sqlparse.engine import (
    FilterStack as ReferenceFilterStack,
    grouping as reference_grouping,
)
from sqlparse.exceptions import SQLParseError as ReferenceSQLParseError

import fast_sqlparse
from benchmarks.tree_comparison import tree_shape
from fast_sqlparse import engine, sql, tokens
from fast_sqlparse.engine import FilterStack, grouping
from fast_sqlparse.exceptions import SQLParseError


@pytest.mark.parametrize('text', [
    'select a, b + 2 as total from t where x = 1 order by a desc;',
    'WITH c AS (SELECT id FROM t) SELECT f(c.id), c.id::text FROM c;',
    'select case when a > 2 then (b + 1) else 0 end from t;',
    'insert into t(a, b) values (1, 2), (3, 4);',
    'select /* leading */ a -- tail\nfrom t;',
    'select arr[1], data->>\'name\' from t;',
    'select x at time zone \'UTC\' from t;',
    'select (a from t;',
    'select 1; select 2',
    'select 😀, 1',
])
def test_parse_recursive_shape_matches_reference(text):
    expected = reference_parse(text)
    actual = fast_sqlparse.parse(text)
    assert type(actual) is tuple
    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in expected
    ]
    assert all(type(item) is sql.Statement for item in actual)


def parse_partial_identifier(parse, identifier_class, error_token, text):
    """Exercise the completion parser's identifier and quote-retry flow."""
    parse_inputs = []
    while True:
        parse_inputs.append(text)
        statements = parse(text)
        if not statements:
            return None, tuple(parse_inputs)

        statement = statements[0]
        if (len(statement.tokens) == 1
                and isinstance(statement.tokens[0], identifier_class)):
            identifier = statement.tokens[0]
            return (
                str(identifier), identifier.get_name(),
                identifier.get_parent_name(),
            ), tuple(parse_inputs)

        if statement.token_next_by(m=(error_token, '"'))[1] is None:
            return None, tuple(parse_inputs)
        text += '"'


@pytest.mark.parametrize(("text", "expected_parse_inputs", "expected_identifier"), [
    (
        "ledger_data.month_total",
        ("ledger_data.month_total",),
        ("ledger_data.month_total", "month_total", "ledger_data"),
    ),
    (
        '"ledger data"."month total"',
        ('"ledger data"."month total"',),
        ('"ledger data"."month total"', "month total", "ledger data"),
    ),
    (
        "ledger_data.",
        ("ledger_data.",),
        ("ledger_data.", None, "ledger_data"),
    ),
    (
        '"ledger dat',
        ('"ledger dat', '"ledger dat"'),
        ('"ledger dat"', "ledger dat", None),
    ),
    (
        'ledger_data."month_tot',
        ('ledger_data."month_tot', 'ledger_data."month_tot"'),
        ('ledger_data."month_tot"', "month_tot", "ledger_data"),
    ),
    ("SELECT", ("SELECT",), None),
])
def test_partial_identifier_completion_flow_matches_reference(
    text, expected_parse_inputs, expected_identifier,
):
    expected, reference_inputs = parse_partial_identifier(
        reference_parse, reference_sql.Identifier, reference_tokens.Error, text
    )
    actual, actual_inputs = parse_partial_identifier(
        fast_sqlparse.parse, sql.Identifier, tokens.Error, text
    )

    assert reference_inputs == expected_parse_inputs
    assert expected == expected_identifier
    assert actual_inputs == expected_parse_inputs
    assert actual == expected_identifier
    assert actual == expected


def test_parse_and_stream_inputs_and_owned_class_identity():
    statements = fast_sqlparse.parse('select 1; select 2;')
    assert [str(item) for item in statements] == ['select 1; ', 'select 2;']
    assert all(type(item) is sql.Statement for item in statements)
    streamed = fast_sqlparse.parsestream(StringIO('select 1; select 2;'))
    assert iter(streamed) is streamed
    assert [str(item) for item in streamed] == ['select 1; ', 'select 2;']
    assert engine.grouping is grouping
    assert grouping.group.__module__ == 'fast_sqlparse.engine.grouping'
    assert tuple(inspect.signature(fast_sqlparse.parse).parameters) == (
        'sql', 'encoding'
    )
    assert tuple(inspect.signature(fast_sqlparse.parsestream).parameters) == (
        'stream', 'encoding'
    )


def test_all_individually_callable_grouping_passes_are_exported():
    names = (
        'group_brackets', 'group_parenthesis', 'group_case', 'group_if',
        'group_for', 'group_begin', 'group_over', 'group_functions',
        'group_where', 'group_period', 'group_arrays', 'group_identifier',
        'group_order', 'group_typecasts', 'group_tzcasts',
        'group_typed_literal', 'group_operator', 'group_comparison',
        'group_as', 'group_aliased', 'group_assignment', 'align_comments',
        'group_identifier_list', 'group_values', 'group_comments',
    )
    assert len(names) == 25
    assert all(callable(getattr(grouping, name)) for name in names)
    assert all(getattr(grouping, name) is not getattr(reference_grouping, name)
               for name in names)


DIRECT_PASS_CASES = {
    'group_brackets': ('arr[1]', (), sql.SquareBrackets),
    'group_parenthesis': ('f(1)', (), sql.Parenthesis),
    'group_case': ('case when x then y end', (), sql.Case),
    'group_if': ('IF x THEN y END IF', (), sql.If),
    'group_for': ('FOR x IN y LOOP z END LOOP', (), sql.For),
    'group_begin': ('BEGIN x; END', (), sql.Begin),
    'group_over': ('foo() over (partition by x)',
                   ('group_parenthesis',), sql.Over),
    'group_functions': ('foo(1)', ('group_parenthesis',), sql.Function),
    'group_where': ('select x where a = 1 order by x', (), sql.Where),
    'group_period': ('foo.bar', ('group_identifier',), sql.Identifier),
    'group_arrays': ('foo[1]', ('group_brackets', 'group_identifier'), sql.Identifier),
    'group_identifier': ('foo', (), sql.Identifier),
    'group_order': ('x DESC', ('group_identifier',), sql.Identifier),
    'group_typecasts': ('x::int', ('group_identifier',), sql.Identifier),
    'group_tzcasts': ("x AT TIME ZONE 'UTC'", ('group_identifier',), sql.Identifier),
    'group_typed_literal': ("x + DATE '2020-01-01'", (), sql.TypedLiteral),
    'group_operator': ('a + b', ('group_identifier',), sql.Operation),
    'group_comparison': ('a = 1', ('group_identifier',), sql.Comparison),
    'group_as': ('foo AS bar', (), sql.Identifier),
    'group_aliased': (
        '(1) foo', ('group_parenthesis', 'group_identifier'), sql.Identifier
    ),
    'group_assignment': ('foo := 1', ('group_identifier',), sql.Assignment),
    'align_comments': ('foo -- c\nbar',
                       ('group_identifier', 'group_comments'), sql.TokenList),
    'group_identifier_list': ('a, b', ('group_identifier',), sql.IdentifierList),
    'group_values': ('VALUES (1), (2)', ('group_parenthesis',), sql.Values),
    'group_comments': ('foo -- c\nbar', (), sql.Comment),
}


def contains_group(token, cls):
    return ((isinstance(token, cls))
            or (token.is_group and any(contains_group(child, cls)
                                       for child in token.tokens)))


@pytest.mark.parametrize('name', tuple(DIRECT_PASS_CASES))
def test_each_direct_grouping_pass_matches_reference(name):
    sample, prerequisites, expected_group = DIRECT_PASS_CASES[name]
    owned = next(FilterStack().run(sample))
    expected = next(ReferenceFilterStack().run(sample))
    for prerequisite in prerequisites:
        getattr(grouping, prerequisite)(owned)
        getattr(reference_grouping, prerequisite)(expected)
    actual_result = getattr(grouping, name)(owned)
    expected_result = getattr(reference_grouping, name)(expected)
    assert actual_result is expected_result is None
    assert tree_shape(owned) == tree_shape(expected)
    assert contains_group(owned, expected_group), f'{name} did not group its witness'


def normalize_public_value(value):
    if isinstance(value, tuple):
        return tuple(normalize_public_value(item) for item in value)
    return value


def test_grouping_data_and_match_attributes_are_read_compatible():
    for name in ('T_NUMERICAL', 'T_STRING', 'T_NAME'):
        assert normalize_public_value(getattr(grouping, name)) == (
            normalize_public_value(getattr(reference_grouping, name))
        )

    classes = ('TypedLiteral', 'Parenthesis', 'SquareBrackets', 'If', 'For',
               'Where', 'Over', 'Having', 'Case', 'Begin')
    for name in classes:
        owned_class = getattr(sql, name)
        reference_class = getattr(reference_sql, name)
        for attr in ('M_OPEN', 'M_CLOSE', 'M_EXTEND'):
            if hasattr(reference_class, attr):
                assert normalize_public_value(getattr(owned_class, attr)) == (
                    normalize_public_value(getattr(reference_class, attr))
                )
    assert grouping.MAX_GROUPING_DEPTH == reference_grouping.MAX_GROUPING_DEPTH
    assert grouping.MAX_GROUPING_TOKENS == reference_grouping.MAX_GROUPING_TOKENS


@pytest.mark.parametrize('kwargs', [
    {},
    {'max_depth': 0},
    {'max_depth': 1, 'depth': 1, '_pre': 'prefix'},
    {'depth': 3, '_pre': '|- '},
    {'f': None, '_pre': 'none-file'},
])
def test_pprint_tree_arguments_output_and_return_match_reference(kwargs):
    text = 'select (a + b) as value from t'
    owned = fast_sqlparse.parse(text)[0]
    expected = reference_parse(text)[0]
    owned_output = StringIO()
    expected_output = StringIO()
    actual_kwargs = dict(kwargs)
    expected_kwargs = dict(kwargs)
    if kwargs.get('f') is None:
        with redirect_stdout(owned_output):
            actual_result = owned._pprint_tree(**actual_kwargs)
        with redirect_stdout(expected_output):
            expected_result = expected._pprint_tree(**expected_kwargs)
    else:
        actual_kwargs['f'] = owned_output
        expected_kwargs['f'] = expected_output
        actual_result = owned._pprint_tree(**actual_kwargs)
        expected_result = expected._pprint_tree(**expected_kwargs)
    assert actual_result is expected_result is None
    assert owned_output.getvalue() == expected_output.getvalue()


def test_grouping_limits_and_none_disable_match_reference_errors(monkeypatch):
    owned = next(FilterStack().run('select (a)'))
    expected = next(ReferenceFilterStack().run('select (a)'))
    monkeypatch.setattr(grouping, 'MAX_GROUPING_TOKENS', 0)
    monkeypatch.setattr(reference_grouping, 'MAX_GROUPING_TOKENS', 0)
    with pytest.raises(SQLParseError) as actual_error:
        grouping.group_parenthesis(owned)
    with pytest.raises(ReferenceSQLParseError) as expected_error:
        reference_grouping.group_parenthesis(expected)
    assert type(actual_error.value).__name__ == type(expected_error.value).__name__
    assert str(actual_error.value) == str(expected_error.value)

    monkeypatch.setattr(grouping, 'MAX_GROUPING_TOKENS', None)
    statement = next(FilterStack().run('select (a)'))
    grouping.group_parenthesis(statement)
    assert isinstance(statement.tokens[2], sql.Parenthesis)

    monkeypatch.setattr(grouping, 'MAX_GROUPING_DEPTH', None)
    deeply_nested = 'SELECT ' + '(' * 110 + '1' + ')' * 110
    statement = next(FilterStack().run(deeply_nested))
    grouping.group_parenthesis(statement)
    assert isinstance(statement.tokens[2], sql.Parenthesis)


@pytest.mark.parametrize('text', [
    'SELECT ' + '(' * 200 + '1' + ')' * 200,
    'SELECT ' + ', '.join(f'col{index}' for index in range(15000)) + ' FROM t',
    'SELECT (' + ', '.join(f'({index}, {index + 1})' for index in range(5000)) + ')',
])
def test_parse_enforces_reference_grouping_resource_limits(text):
    message = 'Maximum (grouping depth|number of tokens) exceeded'
    with pytest.raises(SQLParseError, match=message):
        fast_sqlparse.parse(text)


def test_group_mutates_and_returns_same_statement():
    statement = next(FilterStack().run('select a + b from t'))
    original_leaves = list(statement.flatten())
    identity = id(statement)
    assert grouping.group(statement) is statement
    assert id(statement) == identity
    assert statement.tokens
    assert all(token.parent is statement for token in statement.tokens)
    assert list(statement.flatten()) == original_leaves
    assert all(actual is original for actual, original in zip(
        statement.flatten(), original_leaves, strict=True
    ))

    def parent_links(parent):
        for token in parent.tokens:
            assert token.parent is parent
            if token.is_group:
                parent_links(token)

    parent_links(statement)


def test_multiple_assignments_do_not_revisit_indices_removed_by_grouping():
    text = ('SELECT @min_price:=MIN(price), @max_price:=MAX(price) '
            'FROM shop;')
    assert tree_shape(fast_sqlparse.parse(text)[0]) == tree_shape(
        reference_parse(text)[0]
    )
