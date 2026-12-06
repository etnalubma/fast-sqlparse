#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Grouping passes for the owned mutable token tree.

The pass order and public pass functions follow the pinned sqlparse grouping
contract. These functions mutate the supplied tree and return ``None``;
``group`` returns the original statement after applying all passes.
"""

from .. import sql, tokens as T
from ..exceptions import SQLParseError
from ..utils import imt, recurse

MAX_GROUPING_DEPTH = 100
MAX_GROUPING_TOKENS = 10000
T_NUMERICAL = (T.Number, T.Number.Integer, T.Number.Float)
T_STRING = (T.String, T.String.Single, T.String.Symbol)
T_NAME = (T.Name, T.Name.Placeholder)
_DELIMITED_GROUPS = (sql.Parenthesis, sql.SquareBrackets, sql.Case,
                     sql.If, sql.For, sql.Begin)
_IDENTIFIER_LIST_CLASSES = (
    sql.Function, sql.Case, sql.Identifier, sql.Comparison,
    sql.IdentifierList, sql.Operation,
)

# Private investigations stay disabled. The cluster's rollout gates are tracked
# in issue #114; unsupported trees/configurations always retain the owned passes.
_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED = False
_NATIVE_GROUP_PLAN_ENABLED = False
_NATIVE_GROUP_CLUSTER_ENABLED = True


def _check_limits(tlist, depth):
    if MAX_GROUPING_DEPTH is not None and depth > MAX_GROUPING_DEPTH:
        raise SQLParseError(f'Maximum grouping depth exceeded ({MAX_GROUPING_DEPTH}).')
    if MAX_GROUPING_TOKENS is not None and len(tlist.tokens) > MAX_GROUPING_TOKENS:
        raise SQLParseError(
            f'Maximum number of tokens exceeded ({MAX_GROUPING_TOKENS}).'
        )


def _group_matching(tlist, cls, depth=0):
    _check_limits(tlist, depth)
    opens = []
    offset = 0
    for index, token in enumerate(list(tlist)):
        current = index - offset
        if current < 0:
            continue
        if token.is_whitespace:
            continue
        if token.is_group and not isinstance(token, cls):
            _group_matching(token, cls, depth + 1)
        elif token.match(*cls.M_OPEN):
            opens.append(current)
        elif token.match(*cls.M_CLOSE) and opens:
            start = opens.pop()
            tlist.group_tokens(cls, start, current)
            offset += current - start


def group_brackets(tlist): _group_matching(tlist, sql.SquareBrackets)
def group_parenthesis(tlist): _group_matching(tlist, sql.Parenthesis)
def group_case(tlist): _group_matching(tlist, sql.Case)
def group_if(tlist): _group_matching(tlist, sql.If)
def group_for(tlist): _group_matching(tlist, sql.For)
def group_begin(tlist): _group_matching(tlist, sql.Begin)


def _is_delimiter(tlist, token):
    return (token is not None and isinstance(tlist, _DELIMITED_GROUPS)
            and (token is tlist.tokens[0] or token is tlist.tokens[-1]))


def _group(tlist, cls, match, valid_prev=lambda token: True,
           valid_next=lambda token: True, post=None, extend=True,
           recurse_children=True, depth=0):
    _check_limits(tlist, depth)
    offset = 0
    previous_index, previous = None, None
    for index, token in enumerate(list(tlist)):
        current = index - offset
        if current < 0:
            continue
        if token.is_whitespace:
            continue
        if recurse_children and token.is_group and not isinstance(token, cls):
            _group(token, cls, match, valid_prev, valid_next, post, extend,
                   True, depth + 1)
        if match(token):
            next_index, following = tlist.token_next(current)
            if (previous is not None and valid_prev(previous)
                    and valid_next(following)
                    and not _is_delimiter(tlist, previous)
                    and not _is_delimiter(tlist, following)):
                start, end = post(tlist, previous_index, current, next_index)
                grouped = tlist.group_tokens(cls, start, end, extend=extend)
                offset += end - start
                previous_index, previous = start, grouped
                continue
        previous_index, previous = current, token


def group_typecasts(tlist):
    _group(tlist, sql.Identifier, lambda tk: tk.match(T.Punctuation, '::'),
           lambda tk: tk is not None, lambda tk: tk is not None,
           lambda _l, p, _t, n: (p, n))


def group_tzcasts(tlist):
    _group(tlist, sql.Identifier, lambda tk: tk.ttype is T.Keyword.TZCast,
           lambda tk: tk is not None,
           lambda tk: tk is not None and (tk.is_whitespace or tk.match(T.Keyword, 'AS')
                                          or tk.match(*sql.TypedLiteral.M_CLOSE)),
           lambda _l, p, _t, n: (p, n))


def group_typed_literal(tlist):
    def match(tk):
        return imt(tk, m=sql.TypedLiteral.M_OPEN)

    _group(tlist, sql.TypedLiteral, match, lambda tk: tk is not None,
           lambda tk: tk is not None and tk.match(*sql.TypedLiteral.M_CLOSE),
           lambda _l, p, t, n: (t, n), extend=False)
    _group(tlist, sql.TypedLiteral, lambda tk: isinstance(tk, sql.TypedLiteral),
           lambda tk: tk is not None,
           lambda tk: tk is not None and tk.match(*sql.TypedLiteral.M_EXTEND),
           lambda _l, _p, t, n: (t, n))


def group_period(tlist):
    def match(tk):
        return any(tk.match(kind, value) for kind, value in
                   ((T.Punctuation, '.'), (T.Operator, '->'), (T.Operator, '->>')))
    def previous(tk):
        return imt(tk, i=(sql.SquareBrackets, sql.Identifier),
                   t=(T.Name, T.String.Symbol))
    def post(tl, p, t, n):
        nxt = tl[n] if n is not None else None
        valid_next = imt(nxt, i=(sql.SquareBrackets, sql.Function),
                         t=(T.Name, T.String.Symbol, T.Wildcard, T.String.Single))
        return (p, n) if valid_next else (p, t)
    _group(tlist, sql.Identifier, match, previous, lambda _tk: True, post)


def group_as(tlist):
    _group(tlist, sql.Identifier, lambda tk: tk.is_keyword and tk.normalized == 'AS',
           lambda tk: tk.normalized == 'NULL' or not tk.is_keyword,
           lambda tk: tk is not None and not imt(tk, t=(T.DML, T.DDL, T.CTE)),
           lambda _l, p, _t, n: (p, n))


def group_assignment(tlist):
    def post(tl, p, _t, n):
        index, _ = tl.token_next_by(m=(T.Punctuation, ';'), idx=n)
        return p, index or n
    def valid(tk):
        return tk is not None and tk.ttype is not T.Keyword

    _group(tlist, sql.Assignment, lambda tk: tk.match(T.Assignment, ':='),
           valid, valid, post)


def group_comparison(tlist):
    def valid(tk):
        valid_class = imt(
            tk, t=T_NUMERICAL + T_STRING + T_NAME,
            i=(sql.Parenthesis, sql.Function, sql.Identifier, sql.Operation,
               sql.TypedLiteral),
        )
        return bool(valid_class or (
            tk is not None and tk.is_keyword and tk.normalized == 'NULL'
        ))
    _group(tlist, sql.Comparison, lambda tk: tk.ttype is T.Operator.Comparison,
           valid, valid, lambda _l, p, _t, n: (p, n), extend=False)


@recurse(sql.Identifier)
def group_identifier(tlist):
    index, token = tlist.token_next_by(t=(T.String.Symbol, T.Name))
    while token:
        tlist.group_tokens(sql.Identifier, index, index)
        index, token = tlist.token_next_by(t=(T.String.Symbol, T.Name), idx=index)


@recurse(sql.Over)
def group_over(tlist):
    index, token = tlist.token_next_by(m=sql.Over.M_OPEN)
    while token:
        next_index, following = tlist.token_next(index)
        if imt(following, i=sql.Parenthesis, t=T.Name):
            tlist.group_tokens(sql.Over, index, next_index)
        index, token = tlist.token_next_by(m=sql.Over.M_OPEN, idx=index)


def group_arrays(tlist):
    def valid_prev(tk):
        return imt(tk, i=(sql.SquareBrackets, sql.Identifier, sql.Function),
                   t=(T.Name, T.String.Symbol))

    _group(tlist, sql.Identifier, lambda tk: isinstance(tk, sql.SquareBrackets),
           valid_prev, lambda _tk: True, lambda _l, p, t, _n: (p, t),
           recurse_children=False)


def group_operator(tlist):
    def valid(tk):
        is_group_or_value = imt(
            tk, i=(sql.SquareBrackets, sql.Parenthesis, sql.Function,
                   sql.Identifier, sql.Operation, sql.TypedLiteral),
            t=T_NUMERICAL + T_STRING + T_NAME,
        )
        current_time = ('CURRENT_DATE', 'CURRENT_TIME', 'CURRENT_TIMESTAMP')
        return is_group_or_value or (
            tk is not None and tk.match(T.Keyword, current_time)
        )

    def post(tl, p, t, n):
        tl[t].ttype = T.Operator
        return p, n
    _group(tlist, sql.Operation, lambda tk: imt(tk, t=(T.Operator, T.Wildcard)),
           valid, valid, post, extend=False)


def _group_identifier_list_python(tlist):
    def valid(tk):
        return imt(
            tk, i=(sql.Function, sql.Case, sql.Identifier, sql.Comparison,
                   sql.IdentifierList, sql.Operation),
            m=(T.Keyword, ('null', 'role')),
            t=T_NUMERICAL + T_STRING + T_NAME + (T.Keyword, T.Comment,
                                                 T.Wildcard),
        )
    _group(tlist, sql.IdentifierList, lambda tk: tk.match(T.Punctuation, ','),
           valid, valid, lambda _l, p, _t, n: (p, n))


def group_identifier_list(tlist):
    if (_NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED
            and MAX_GROUPING_DEPTH == 100 and MAX_GROUPING_TOKENS == 10000):
        from .. import _native

        if (_native is not None
                and _native.group_identifier_list_candidate(
                    tlist,
                    sql.TokenList,
                    sql.IdentifierList,
                    _IDENTIFIER_LIST_CLASSES,
                    _DELIMITED_GROUPS,
                )):
            return None
    return _group_identifier_list_python(tlist)


@recurse(sql.Comment)
def group_comments(tlist):
    index, token = tlist.token_next_by(t=T.Comment)
    while token:
        end, _ = tlist.token_not_matching(
            lambda tk: imt(tk, t=T.Comment) or tk.is_newline, index
        )
        if end is None:
            break
        end, _ = tlist.token_prev(end, skip_ws=False)
        tlist.group_tokens(sql.Comment, index, end)
        index, token = tlist.token_next_by(t=T.Comment, idx=index)


@recurse(sql.Where)
def group_where(tlist):
    index, token = tlist.token_next_by(m=sql.Where.M_OPEN)
    while token:
        end, close = tlist.token_next_by(m=sql.Where.M_CLOSE, idx=index)
        if close is None:
            end = tlist.token_index(tlist._groupable_tokens[-1])
        else:
            end -= 1
        tlist.group_tokens(sql.Where, index, end)
        index, token = tlist.token_next_by(m=sql.Where.M_OPEN, idx=index)


@recurse()
def group_aliased(tlist):
    classes = (sql.Parenthesis, sql.Function, sql.Case, sql.Identifier,
               sql.Operation, sql.Comparison)
    index, token = tlist.token_next_by(i=classes, t=T.Number)
    while token:
        next_index, following = tlist.token_next(index)
        if isinstance(following, sql.Identifier):
            tlist.group_tokens(sql.Identifier, index, next_index, extend=True)
        index, token = tlist.token_next_by(i=classes, t=T.Number, idx=index)


@recurse(sql.Function)
def group_functions(tlist):
    words = {token.value.upper() for token in tlist.tokens}
    if {'CREATE', 'TABLE'} <= words and 'AS' not in words:
        return
    index, token = tlist.token_next_by(t=T.Name)
    while token:
        next_index, following = tlist.token_next(index)
        if isinstance(following, sql.Parenthesis):
            over_index, over = tlist.token_next(next_index)
            end_index = (
                over_index if over and isinstance(over, sql.Over) else next_index
            )
            tlist.group_tokens(sql.Function, index, end_index)
        index, token = tlist.token_next_by(t=T.Name, idx=index)


@recurse(sql.Identifier)
def group_order(tlist):
    index, token = tlist.token_next_by(t=T.Keyword.Order)
    while token:
        previous_index, previous = tlist.token_prev(index)
        if imt(previous, i=sql.Identifier, t=T.Number):
            tlist.group_tokens(sql.Identifier, previous_index, index)
            index = previous_index
        index, token = tlist.token_next_by(t=T.Keyword.Order, idx=index)


@recurse()
def align_comments(tlist):
    index, token = tlist.token_next_by(i=sql.Comment)
    while token:
        previous_index, previous = tlist.token_prev(index)
        if isinstance(previous, sql.TokenList):
            tlist.group_tokens(sql.TokenList, previous_index, index, extend=True)
            index = previous_index
        index, token = tlist.token_next_by(i=sql.Comment, idx=index)


def group_values(tlist):
    index, token = tlist.token_next_by(m=(T.Keyword, 'VALUES'))
    start = index
    end = -1
    while token:
        if isinstance(token, sql.Parenthesis):
            end = index
        index, token = tlist.token_next(index)
    if end != -1:
        tlist.group_tokens(sql.Values, start, end, extend=True)


def group(statement):
    return _group_with_plan(statement, 0)


def _group_with_plan(statement, skip_mask):
    cluster_used = False
    for index, function in enumerate((group_comments, group_brackets, group_parenthesis,
                     group_case, group_if, group_for, group_begin, group_over,
                     group_functions, group_where, group_period, group_arrays,
                     group_identifier, group_order, group_typecasts,
                     group_tzcasts, group_typed_literal, group_operator,
                     group_comparison, group_as, group_aliased,
                     group_assignment, align_comments, group_identifier_list,
                       group_values)):
        if index == 10 and _NATIVE_GROUP_CLUSTER_ENABLED and not skip_mask:
            from .. import _native
            if (type(MAX_GROUPING_DEPTH) is int and MAX_GROUPING_DEPTH == 100
                    and type(MAX_GROUPING_TOKENS) is int
                    and MAX_GROUPING_TOKENS == 10000
                    and _native is not None and _native_cluster_pristine()):
                cluster_used = _native.group_cluster_candidate(
                    statement, sql, T, SQLParseError
                )
        if cluster_used and 10 <= index <= 23:
            continue
        if not (skip_mask & (1 << index)):
            function(statement)
    return statement


def _native_cluster_pristine():
    """Do not bypass customized pass predicates, constructors or navigation."""
    return (
        all(globals().get(name) is value
            for name, value in _DEFAULT_CLUSTER_FUNCTIONS.items())
        and all(getattr(sql, name, None) is cls
                and _unchanged_class(cls, attributes)
                for name, cls, attributes in _DEFAULT_CLUSTER_CLASSES)
        and all(len(marker) == len(items)
                and all(current is original
                        for current, original in zip(marker, items, strict=True))
                for marker, items in _DEFAULT_CLUSTER_LIST_ITEMS)
        and all(getattr(T, name, None) is value
                for name, value in _DEFAULT_CLUSTER_TYPES.items())
        and all(getattr(owner, name, None) is value
                for owner, name, value in _DEFAULT_CLUSTER_TYPE_MEMBERS)
        and _unchanged_class(T._TokenType, _DEFAULT_TOKEN_TYPE_ATTRIBUTES)
    )


def _unchanged_class(cls, attributes):
    # copyreg caches slot names after deepcopy of token trees and token types;
    # this metadata changes no rule, constructor or navigation behavior.
    current = vars(cls)
    return (current.keys() - {'__slotnames__'} == attributes.keys()
            and all(current[key] is value for key, value in attributes.items()))


_DEFAULT_CLUSTER_FUNCTIONS = {
    name: value for name, value in globals().copy().items()
    if name.startswith('group_') or name in {
        'group', 'align_comments', '_group', '_check_limits', '_is_delimiter',
        '_group_with_plan', '_group_identifier_list_python', 'imt', 'recurse',
        'T_NUMERICAL', 'T_STRING', 'T_NAME', '_DELIMITED_GROUPS',
        '_IDENTIFIER_LIST_CLASSES', 'SQLParseError',
    }
}
_DEFAULT_CLUSTER_CLASSES = tuple(
    (name, cls, {key: value for key, value in vars(cls).items()
                 if key != '__slotnames__'}) for name, cls in vars(sql).items()
    if isinstance(cls, type) and issubclass(cls, sql.Token)
)
# Default list-valued markers contain immutable tuples. Preserve their entries
# independently: class-attribute identity alone cannot detect in-place edits.
_DEFAULT_CLUSTER_LIST_ITEMS = tuple(
    (value, tuple(value)) for _, _, attributes in _DEFAULT_CLUSTER_CLASSES
    for value in attributes.values() if type(value) is list
)
_DEFAULT_CLUSTER_TYPES = {
    name: getattr(T, name) for name in (
        '_TokenType', 'Token', 'Number', 'String', 'Name', 'Keyword',
        'Punctuation', 'Assignment', 'Wildcard', 'Operator', 'Comment',
        'DML', 'DDL', 'CTE',
    )
}
_DEFAULT_CLUSTER_TYPE_MEMBERS = tuple(
    (owner, name, getattr(owner, name)) for owner, name in (
        (T.Keyword, 'Order'), (T.Keyword, 'TZCast'), (T.String, 'Symbol'),
        (T.String, 'Single'), (T.Operator, 'Comparison'),
    )
)
_DEFAULT_TOKEN_TYPE_ATTRIBUTES = {
    key: value for key, value in vars(T._TokenType).items() if key != '__slotnames__'
}
