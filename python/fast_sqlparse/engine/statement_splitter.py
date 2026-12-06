#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Split owned token streams into token-preserving statements."""

from .. import sql, tokens as T


class StatementSplitter:
    """Filter that splits a token stream at individual statements."""

    def __init__(self):
        self._reset()

    def _reset(self):
        self._block_stack = []
        self._parenthesis_level = 0
        self._unconfirmed_start = None
        self._is_create = False
        self._seen_begin = False
        self.consume_ws = False
        self.tokens = []
        self.level = 0

    def _handle_nested_block(self, unified):
        if unified in ('FOR', 'WHILE'):
            self._unconfirmed_start = unified
            return 0
        if unified in ('LOOP', 'DO'):
            if self._unconfirmed_start in ('FOR', 'WHILE'):
                self._block_stack.append(self._unconfirmed_start)
                self._unconfirmed_start = None
                return 1
            if unified == 'LOOP':
                self._block_stack.append('LOOP')
                return 1
        if unified in ('IF', 'CASE'):
            self._block_stack.append(unified)
            return 1
        return None

    def _handle_closing_keyword(self, unified):
        closings = {
            'END IF': ('IF',),
            'END FOR': ('FOR',),
            'END WHILE': ('WHILE',),
            'END LOOP': ('LOOP', 'FOR', 'WHILE'),
            'END CASE': ('CASE',),
        }
        if unified in closings:
            if self._block_stack and self._block_stack[-1] in closings[unified]:
                self._block_stack.pop()
                return -1
            return 0
        if unified == 'END':
            if self._block_stack:
                self._block_stack.pop()
            return -1
        return 0

    def _change_splitlevel(self, ttype, value):
        if ttype is T.Punctuation and value == ';':
            self._unconfirmed_start = None
            if self._seen_begin:
                self._seen_begin = False
                if self._block_stack and self._block_stack[-1] == 'BEGIN':
                    self._block_stack.pop()
                    return -1
            return 0

        if ttype is T.Punctuation and value == '(':
            self._parenthesis_level += 1
            return 1
        if ttype is T.Punctuation and value == ')':
            self._parenthesis_level = max(0, self._parenthesis_level - 1)
            return -1
        if ttype not in T.Keyword:
            return 0

        unified = value.upper()
        if ttype is T.Keyword.DDL and unified.startswith('CREATE'):
            self._is_create = True
            return 0
        if unified == 'DECLARE' and self._is_create and not self._block_stack:
            self._block_stack.append('DECLARE')
            return 1
        if unified == 'BEGIN':
            self._seen_begin = True
            if self._block_stack and self._block_stack[-1] == 'DECLARE':
                self._block_stack[-1] = 'BEGIN'
                return 0
            self._block_stack.append('BEGIN')
            return 1

        if (self._seen_begin and ttype in (T.Keyword, T.Name)
                and unified in ('TRANSACTION', 'WORK', 'TRAN', 'DISTRIBUTED',
                                'DEFERRED', 'IMMEDIATE', 'EXCLUSIVE')):
            self._seen_begin = False
            if self._block_stack and self._block_stack[-1] == 'BEGIN':
                self._block_stack.pop()
                return -1
            return 0

        if 'BEGIN' in self._block_stack:
            result = self._handle_nested_block(unified)
            if result is not None:
                return result
        return self._handle_closing_keyword(unified)

    def process(self, stream):
        end_types = (T.Whitespace, T.Comment.Single)
        for ttype, value in stream:
            if self.consume_ws and ttype not in end_types:
                yield sql.Statement(self.tokens)
                resume = getattr(stream, "_statement_resumed", None)
                if resume is not None:
                    resume()
                self._reset()

            self.level += self._change_splitlevel(ttype, value)
            self.tokens.append(sql.Token(ttype, value))
            if ttype is T.Punctuation and value == ';':
                self._seen_begin = False
                if self.level <= 0 and 'BEGIN' not in self._block_stack:
                    self.consume_ws = True
            elif ttype is T.Keyword and value.split()[0] == 'GO':
                self.consume_ws = True
            elif (ttype not in (T.Whitespace, T.Newline, T.Comment.Single,
                                T.Comment.Multiline)
                    and not (ttype is T.Keyword and value.upper() == 'BEGIN')):
                self._seen_begin = False

        if self.tokens and not all(token.is_whitespace for token in self.tokens):
            yield sql.Statement(self.tokens)
