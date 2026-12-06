import pytest
import sqlparse
from sqlparse import (
    filters as reference_filters,
    sql as reference_sql,
    tokens as reference_tokens,
)
from sqlparse.engine import FilterStack as ReferenceFilterStack

import fast_sqlparse
from fast_sqlparse import filters, formatter, sql, tokens
from fast_sqlparse.engine import FilterStack
from fast_sqlparse.exceptions import SQLParseError
from fast_sqlparse.filters import aligned_indent, reindent


def test_owned_lexical_formatting_differentials():
    assert fast_sqlparse.format('select foo from bar', keyword_case='upper') == (
        'SELECT foo FROM bar'
    )
    assert fast_sqlparse.format('select foo from bar', identifier_case='upper') == (
        'select FOO from BAR'
    )
    assert fast_sqlparse.format("select 'abcdefgh'", truncate_strings=3) == (
        "select 'abc[...]'"
    )
    assert fast_sqlparse.format(
        'select foo; select bar', output_format='python', keyword_case='upper'
    ) == "sql = 'SELECT foo; '\nsql2 = 'SELECT bar'"


@pytest.mark.parametrize(
    ('statement', 'options'),
    [
        (
            "select 'café-long-value' as résumé; select 東京 from 表",
            {
                'keyword_case': 'upper',
                'identifier_case': 'lower',
                'truncate_strings': 5,
                'output_format': 'python',
            },
        ),
        (
            "select '$variable' from 表; select 'long-quoted-value'",
            {'truncate_strings': 6, 'output_format': 'php'},
        ),
    ],
)
def test_supported_formatting_matches_reference(statement, options):
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )


def test_validate_options_mutates_mapping_and_keeps_unknown_keys():
    options = {'indent_tabs': True, 'truncate_strings': '3', 'custom': object()}
    assert formatter.validate_options(options) is options
    assert options['truncate_strings'] == 3
    assert options['truncate_char'] == '[...]'
    assert options['indent_char'] == '\t'
    assert options['custom'] is not None


def test_validation_order_and_coercion():
    with pytest.raises(SQLParseError, match='keyword_case'):
        formatter.validate_options({'keyword_case': 'invalid', 'indent_width': 'bad'})
    with pytest.raises(SQLParseError, match='indent_width requires an integer'):
        formatter.validate_options({'indent_width': 'bad'})


def test_validation_retains_mutations_before_a_later_failure():
    options = {'indent_columns': False, 'reindent': True, 'reindent_aligned': 'bad'}
    with pytest.raises(SQLParseError, match='Invalid value for reindent'):
        formatter.validate_options(options)
    assert options['indent_columns'] is False
    assert options['strip_whitespace'] is True


def test_build_filter_stack_directly_configures_supported_stages():
    options = formatter.validate_options(
        {'keyword_case': 'lower', 'output_format': 'php'}
    )
    stack = FilterStack()
    assert formatter.build_filter_stack(stack, options) is stack
    assert [type(filter_) for filter_ in stack.preprocess] == [
        filters.KeywordCaseFilter
    ]
    assert [type(filter_) for filter_ in stack.postprocess] == [
        filters.OutputPHPFilter
    ]


@pytest.mark.parametrize(
    ('statement', 'options'),
    [
        ('select a+b from t -- note\nwhere x=1', {'use_space_around_operators': True}),
        ('select a /* note */ from t', {'strip_comments': True}),
        ('select  a\n ,  b from t', {'strip_whitespace': True}),
        ('select a+b from t -- note\nwhere x=1', {
            'use_space_around_operators': True,
            'strip_comments': True,
            'strip_whitespace': True,
            'keyword_case': 'upper',
        }),
    ],
)
def test_grouped_filters_match_reference(statement, options):
    assert fast_sqlparse.format(statement, **options) == sqlparse.format(
        statement, **options
    )


def test_active_right_margin_preserves_observed_reference_failure():
    with pytest.raises(NotImplementedError):
        fast_sqlparse.format('select value from records', right_margin=20)


def test_right_margin_failure_occurs_when_a_statement_is_processed():
    options = formatter.validate_options({'right_margin': 20})
    stack = FilterStack()
    formatter.build_filter_stack(stack, options)
    assert list(stack.run('')) == []
    with pytest.raises(NotImplementedError):
        list(stack.run('select value'))


@pytest.mark.parametrize('option', ['reindent', 'reindent_aligned'])
def test_reindent_modes_match_reference(option):
    statement = 'select value, other from records where value > 1; select x from y'
    assert fast_sqlparse.format(statement, **{option: True}) == sqlparse.format(
        statement, **{option: True}
    )


def test_indent_filter_exports_and_helpers():
    assert filters.ReindentFilter is reindent.ReindentFilter
    assert filters.AlignedIndentFilter is aligned_indent.AlignedIndentFilter
    owned = filters.ReindentFilter(width=4, char='.', n='|', indent_after_first=True)
    reference = reference_filters.ReindentFilter(
        width=4, char='.', n='|', indent_after_first=True
    )
    owned.offset = reference.offset = -1
    assert owned.leading_ws == reference.leading_ws == 3
    for amount in (-10, 0, 3):
        token = owned.nl(amount)
        assert token.ttype is tokens.Whitespace
        assert token.value == reference.nl(amount).value
    aligned = filters.AlignedIndentFilter(char='.', n='|')
    ref_aligned = reference_filters.AlignedIndentFilter(char='.', n='|')
    for amount in (1, -10, 'SELECT'):
        token = aligned.nl(amount)
        assert token.ttype is tokens.Whitespace
        assert token.value == ref_aligned.nl(amount).value


def test_direct_filter_stack_enables_grouping_and_orders_filters():
    options = formatter.validate_options({
        'reindent': True, 'strip_comments': True,
        'use_space_around_operators': True,
    })
    stack = formatter.build_filter_stack(FilterStack(), options)
    assert [type(item) for item in stack.stmtprocess] == [
        filters.SpacesAroundOperatorsFilter, filters.StripCommentsFilter,
        filters.StripWhitespaceFilter, filters.ReindentFilter,
    ]
    stack.postprocess.append(filters.SerializerUnicode())
    text = 'select a+b /* comment */ from t where x=1'
    assert ''.join(map(str, stack.run(text))) == sqlparse.format(text, **options)


def test_custom_filters_run_around_grouped_formatting_like_reference():
    def exercise(stack_type, formatter_module, sql_module, token_module):
        events = []

        class StatementFilter:
            def process(self, statement):
                events.append(('statement', any(token.is_group for token in statement)))
                statement.tokens.append(sql_module.Token(token_module.Name, ' marker'))
                return sql_module.Statement(
                    [sql_module.Token(token_module.Name, 'ignored')]
                )

        class OutputFilter:
            def process(self, statement):
                events.append(('output', str(statement)))
                return sql_module.Statement(
                    [sql_module.Token(token_module.Name, 'replacement')]
                )

        stack = stack_type()
        options = formatter_module.validate_options({'reindent': True})
        formatter_module.build_filter_stack(stack, options)
        stack.stmtprocess.append(StatementFilter())
        stack.postprocess.append(OutputFilter())
        iterator = stack.run('select a, b from t; select c from u')
        assert events == []
        result = [str(item) for item in iterator]
        return events, result

    assert exercise(FilterStack, formatter, sql, tokens) == exercise(
        ReferenceFilterStack, sqlparse.formatter, reference_sql, reference_tokens
    )


def test_reference_python_multistatement_extra_whitespace_line():
    text = 'select * from foo; select 1 from dual'
    expected = ("sql = ('select * '\n       'from foo;')\n"
                "sql2 = (' '\n        '\nselect 1 '\n        'from dual')")
    assert sqlparse.format(text, output_format='python', reindent=True) == expected
    assert fast_sqlparse.format(text, output_format='python', reindent=True) == expected


def test_reference_comment_removal_preserves_newlines():
    text = '\n'.join([
        'Create table myTable', '(',
        '  myId TINYINT NOT NULL, --my special comment',
        '  myName VARCHAR2(100) NOT NULL', ')',
    ])
    expected = '\n'.join([
        'Create table myTable', '(', '  myId TINYINT NOT NULL,',
        '  myName VARCHAR2(100) NOT NULL', ')',
    ])
    assert sqlparse.format(text, strip_comments=True) == expected
    assert fast_sqlparse.format(text, strip_comments=True) == expected


def test_comment_replacement_retains_its_parent_link():
    statement = next(fast_sqlparse.parsestream('select a /* comment */ from t'))
    filters.StripCommentsFilter().process(statement)
    replacements = [
        token for token in statement.flatten()
        if token.is_whitespace and token.parent is not None
    ]
    assert replacements
    assert all(token in token.parent.tokens for token in replacements)


def test_output_filter_subclass_seam_and_class_identity():
    class PrefixFilter(filters.OutputFilter):
        def _process(self, stream, varname, has_nl):
            yield from stream
            yield sql.Token(tokens.Name, varname)

    assert filters.OutputFilter is __import__(
        'fast_sqlparse.filters.output', fromlist=['OutputFilter']
    ).OutputFilter
    statement = next(FilterStack().run('select 1'))
    result = PrefixFilter().process(statement)
    assert str(result).endswith('sql')

    class LazyFailureFilter(filters.OutputFilter):
        def _process(self, stream, varname, has_nl):
            raise RuntimeError('deferred filter failure')
            yield  # Make this a generator so the failure is lazy.

    statement = next(FilterStack().run('select 1'))
    deferred = LazyFailureFilter().process(statement)
    with pytest.raises(RuntimeError, match='deferred filter failure'):
        list(deferred.tokens)


def test_serializers_escape_python_and_php_payloads_and_keep_state():
    assert fast_sqlparse.format("SELECT '\\path'", output_format='python') == (
        r"sql = 'SELECT \'\\path\''"
    )
    assert fast_sqlparse.format("SELECT '$value'", output_format='php') == (
        r'''$sql = "SELECT '\$value'";'''
    )
    assert fast_sqlparse.format(
        'select 1; select 2', output_format='php'
    ) == '$sql = "select 1; ";\n$sql2 = "select 2";'
