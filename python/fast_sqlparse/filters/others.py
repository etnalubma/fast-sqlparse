#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Output-stage filters available before grouped formatting (S8)."""

import re

from .. import sql, tokens as T
from ..utils import split_unquoted_newlines


class StripCommentsFilter:
    """Remove comments from grouped statements while retaining safe spacing."""

    @staticmethod
    def _replacement(token):
        match = re.search(r'([\r\n]+) *$', token.value)
        if match:
            return sql.Token(T.Whitespace.Newline, match.group(1))
        return sql.Token(T.Whitespace, ' ')

    def process(self, statement):
        for group in list(statement.get_sublists()):
            self.process(group)
        idx, token = statement.token_next_by(i=sql.Comment, t=T.Comment)
        while token:
            is_hint = token.ttype in (T.Comment.Multiline.Hint, T.Comment.Single.Hint)
            if isinstance(token, sql.Comment) and token.tokens:
                is_hint = token.tokens[0].ttype in (
                    T.Comment.Multiline.Hint, T.Comment.Single.Hint
                )
            if is_hint:
                idx, token = statement.token_next_by(
                    i=sql.Comment, t=T.Comment, idx=idx
                )
                continue
            previous_idx, previous = statement.token_prev(idx, skip_ws=False)
            _, following = statement.token_next(idx, skip_ws=False)
            if (previous is None or following is None or previous.is_whitespace
                    or previous.match(T.Punctuation, '(') or following.is_whitespace
                    or following.match(T.Punctuation, ')')):
                if previous is not None and not previous.match(T.Punctuation, '('):
                    statement.insert_before(idx, self._replacement(token))
                    idx += 1
                statement.tokens.remove(token)
                idx -= 1
            else:
                replacement = self._replacement(token)
                replacement.parent = statement
                statement.tokens[idx] = replacement
            idx, token = statement.token_next_by(i=sql.Comment, t=T.Comment, idx=idx)
        return statement


class SpacesAroundOperatorsFilter:
    def process(self, statement):
        for group in list(statement.get_sublists()):
            self.process(group)
        idx, token = statement.token_next_by(t=(T.Operator, T.Comparison))
        while token:
            _, following = statement.token_next(idx, skip_ws=False)
            if following and following.ttype != T.Whitespace:
                statement.insert_after(idx, sql.Token(T.Whitespace, ' '))
            _, previous = statement.token_prev(idx, skip_ws=False)
            if previous and previous.ttype != T.Whitespace:
                statement.insert_before(idx, sql.Token(T.Whitespace, ' '))
                idx += 1
            idx, token = statement.token_next_by(t=(T.Operator, T.Comparison), idx=idx)
        return statement


class StripWhitespaceFilter:
    """Normalize whitespace nodes, with the reference's group-specific rules."""

    @staticmethod
    def _normalize(statement):
        previous_ws = False
        first = True
        for token in statement.tokens:
            if token.is_whitespace:
                token.value = '' if previous_ws or first else ' '
            previous_ws = token.is_whitespace
            first = False

    def process(self, statement, depth=0):
        for group in list(statement.get_sublists()):
            self.process(group, depth + 1)
        if isinstance(statement, sql.IdentifierList):
            last_nl = None
            for token in list(statement.tokens):
                if last_nl and token.ttype is T.Punctuation and token.value == ',':
                    statement.tokens.remove(last_nl)
                last_nl = token if token.is_whitespace else None
        if (isinstance(statement, sql.Parenthesis)
                and len(statement.tokens) >= 2
                and statement.tokens[0].match(T.Punctuation, '(')
                and statement.tokens[-1].match(T.Punctuation, ')')):
            while statement.tokens[1].is_whitespace:
                statement.tokens.pop(1)
            while statement.tokens[-2].is_whitespace:
                statement.tokens.pop(-2)
            if statement.tokens[-2].is_group:
                nested = statement.tokens[-2]
                while nested.tokens and nested.tokens[-1].is_whitespace:
                    nested.tokens.pop()
        self._normalize(statement)
        if depth == 0 and statement.tokens and statement.tokens[-1].is_whitespace:
            statement.tokens.pop()
        return statement


class StripTrailingSemicolonFilter:
    def process(self, statement):
        while statement.tokens and (
            statement.tokens[-1].is_whitespace or statement.tokens[-1].value == ';'
        ):
            statement.tokens.pop()
        return statement


class SerializerUnicode:
    @staticmethod
    def process(stmt):
        lines = split_unquoted_newlines(stmt)
        return '\n'.join(line.rstrip() for line in lines)
