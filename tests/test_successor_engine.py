"""Owned statement segmentation and filter-stack differential evidence."""

from io import BytesIO
from pathlib import Path

import pytest
from sqlparse import sql as reference_sql, tokens as reference_tokens
from sqlparse.engine import FilterStack as ReferenceFilterStack
from sqlparse.engine.statement_splitter import StatementSplitter as ReferenceSplitter
from sqlparse.lexer import tokenize as reference_tokenize

import fast_sqlparse
from fast_sqlparse import engine, lexer, sql, tokens
from fast_sqlparse.engine.filter_stack import FilterStack
from fast_sqlparse.engine.statement_splitter import StatementSplitter


def token_signature(statement):
    return [(tuple(token.ttype) if token.ttype is not None else None,
             token.value) for token in statement.tokens]


def reference_signature(statement):
    return [(tuple(token.ttype) if token.ttype is not None else None,
             token.value) for token in statement.tokens]


def test_engine_exports_share_owned_classes_and_origins():
    root = Path(fast_sqlparse.__file__).resolve().parent
    assert engine.FilterStack is FilterStack
    assert engine.StatementSplitter is StatementSplitter
    assert FilterStack.__module__ == 'fast_sqlparse.engine.filter_stack'
    assert StatementSplitter.__module__ == 'fast_sqlparse.engine.statement_splitter'
    assert Path(engine.__file__).resolve().is_relative_to(root)
    assert FilterStack is not ReferenceFilterStack
    assert StatementSplitter is not ReferenceSplitter


@pytest.mark.parametrize('text', [
    'select 1;select 2;',
    '  select 1;  -- next\nselect 2  ',
    'select (1; 2); select 3',
    'select 1',
    'select 1; -- trailing comment',
    'select \'unterminated; select 2',
    'select /* unterminated; select 2',
    'BEGIN; SELECT 1; END; SELECT 2;',
    'CREATE PROCEDURE p AS BEGIN SELECT 1; SELECT 2; END; SELECT 3;',
    'select 1\nGO\nselect 2',
    '  \n  ',
])
def test_owned_splitter_retains_reference_token_segmentation(text):
    reference = list(ReferenceSplitter().process(reference_tokenize(text)))
    owned = list(StatementSplitter().process(lexer.tokenize(text)))
    assert [reference_signature(item) for item in owned] == [
        reference_signature(item) for item in reference
    ]
    assert [str(item) for item in owned] == [str(item) for item in reference]
    assert all(type(item) is sql.Statement for item in owned)
    assert all(type(token) is sql.Token for stmt in owned for token in stmt.tokens)
    assert all(token.ttype is not None for stmt in owned for token in stmt.tokens)


@pytest.mark.parametrize('value,encoding', [
    (b'select 1; select 2', None),
    (b'select \xe9', 'latin-1'),
    (b'select \xff', 'utf-8'),
    (b'select 1', 'not-an-encoding'),
    (123, None),
])
def test_stack_input_and_encoding_errors_match_reference(value, encoding):
    def outcome(stack_type, argument):
        try:
            return ('ok', [str(stmt) for stmt in stack_type().run(argument, encoding)])
        except Exception as error:  # compare the public failure boundary
            return (type(error), str(error))

    assert outcome(FilterStack, value) == outcome(ReferenceFilterStack, value)


def test_stack_translates_lazy_recursion_errors_like_reference():
    class RecursiveFilter:
        def process(self, stream):
            raise RecursionError('filter recursion')

    def outcome(stack_type):
        stack = stack_type()
        stack.preprocess.append(RecursiveFilter())
        iterator = stack.run('select 1')
        with pytest.raises(Exception) as captured:
            next(iterator)
        error = captured.value
        cause = error.__cause__
        return (
            type(error).__name__, str(error),
            type(cause).__name__ if cause else None,
            str(cause) if cause else None,
        )

    assert outcome(FilterStack) == outcome(ReferenceFilterStack)


def test_filter_order_mutation_replacement_state_and_lazy_iteration():
    events = []

    class Preprocess:
        def process(self, stream):
            events.append('preprocess-start')
            yield from stream
            events.append('preprocess-end')

    class StatementFilter:
        def __init__(self):
            self.calls = 0

        def process(self, statement):
            self.calls += 1
            events.append(('statement', self.calls))
            statement.tokens.append(sql.Token(tokens.Whitespace, ' '))

    class Postprocess:
        def process(self, statement):
            events.append(('postprocess', str(statement)))
            return sql.Statement([sql.Token(tokens.Name, 'replacement')])

    stack = FilterStack()
    statement_filter = StatementFilter()
    stack.preprocess.append(Preprocess())
    stack.stmtprocess.append(statement_filter)
    stack.postprocess.append(Postprocess())
    result = stack.run('select 1; select 2;')
    assert events == []
    iterator = iter(result)
    first = next(iterator)
    assert str(first) == 'replacement'
    assert events[0] == 'preprocess-start'
    assert events[-1][0] == 'postprocess'
    second = next(iterator)
    assert str(second) == 'replacement'
    assert statement_filter.calls == 2
    with pytest.raises(StopIteration):
        next(iterator)
    assert events.count('preprocess-start') == 1
    assert events.count('preprocess-end') == 1


def test_custom_filter_lifecycle_differential_with_reference():
    def exercise(stack_type, sql_module, token_module):
        events = []

        class Preprocess:
            def process(self, stream):
                for ttype, value in stream:
                    yield ttype, ('9' if value == '1' else value)

        class StatementFilter:
            def __init__(self):
                self.calls = 0

            def process(self, statement):
                self.calls += 1
                events.append(('statement', self.calls, str(statement)))
                statement.tokens.append(sql_module.Token(token_module.Whitespace, ' '))

        class Postprocess:
            def process(self, statement):
                events.append(('postprocess', str(statement)))
                return sql_module.Statement(
                    [sql_module.Token(token_module.Name, f'replaced-{len(events)}')]
                )

        stack = stack_type()
        statement_filter = StatementFilter()
        stack.preprocess.append(Preprocess())
        stack.stmtprocess.append(statement_filter)
        stack.postprocess.append(Postprocess())
        iterator = stack.run('select 1; select 2;')
        assert events == []
        result = list(iterator)
        return events, [str(statement) for statement in result], statement_filter.calls

    assert exercise(FilterStack, sql, tokens) == exercise(
        ReferenceFilterStack, reference_sql, reference_tokens
    )


def test_filter_stack_strip_semicolon_and_statement_edge_whitespace():
    statements = list(FilterStack(strip_semicolon=True).run('  select 1;  select 2;  '))
    assert [str(statement) for statement in statements] == ['  select 1', 'select 2']
    assert all(type(statement) is sql.Statement for statement in statements)


def test_lazy_tokenizer_failure_occurs_when_iteration_starts():
    for bad_input in (object(), BytesIO(b'\xff')):
        stack = FilterStack()
        result = stack.run(bad_input, encoding='utf-8')
        assert iter(result) is result
        with pytest.raises((TypeError, UnicodeDecodeError)):
            next(result)


def test_preprocess_can_replace_tokens_without_upstream_or_retokenization():
    class Replace:
        def process(self, stream):
            for ttype, value in stream:
                if value == '1':
                    yield tokens.Number.Integer, '9'
                else:
                    yield ttype, value

    stack = FilterStack()
    stack.preprocess.append(Replace())
    statements = list(stack.run('select 1;'))
    assert str(statements[0]) == 'select 9;'
    assert token_signature(statements[0]) == [
        (tuple(tokens.Keyword.DML), 'select'),
        (tuple(tokens.Whitespace), ' '),
        (tuple(tokens.Number.Integer), '9'),
        (tuple(tokens.Punctuation), ';'),
    ]


def test_grouping_is_deferred_until_grouped_iteration():
    stack = FilterStack()
    stack.enable_grouping()
    result = stack.run('select 1')
    assert iter(result) is result
    assert isinstance(next(result), sql.Statement)


def test_statement_splitter_accepts_an_iterable_lazily():
    events = []

    def stream():
        events.append('started')
        yield from lexer.tokenize('select 1; select 2')

    result = StatementSplitter().process(stream())
    assert events == []
    assert str(next(result)) == 'select 1; '
    assert events == ['started']
