#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Composable processing pipeline for owned SQL token streams."""

from .. import lexer
from ..exceptions import SQLParseError
from .statement_splitter import StatementSplitter


class _StripTrailingSemicolonFilter:
    def process(self, statement):
        while statement.tokens and (
            statement.tokens[-1].is_whitespace
            or statement.tokens[-1].value == ';'
        ):
            statement.tokens.pop()
        return statement


class FilterStack:
    """Run preprocess, statement and postprocess filters over owned tokens."""

    def __init__(self, strip_semicolon=False):
        self.preprocess = []
        self.stmtprocess = []
        self.postprocess = []
        self._grouping = False
        self._native_token_delivery = False
        self._token_source = None
        if strip_semicolon:
            self.stmtprocess.append(_StripTrailingSemicolonFilter())

    def enable_grouping(self):
        self._grouping = True

    def _group_statement(self, statement, grouping):
        from .. import (
            _default_configuration,
            _native,
            _parse_pipeline_pristine,
        )

        source = self._token_source
        eligible = (
            source is not None
            and source._native_tokens > 0 and source._owned_tokens == 0
            and not self.preprocess and _parse_pipeline_pristine()
            and grouping.MAX_GROUPING_DEPTH == 100
            and grouping.MAX_GROUPING_TOKENS == 10000
            and _default_configuration()
        )
        if eligible:
            skip_mask = _native.grouping_plan(statement.value)
            if skip_mask is not None:
                return grouping._group_with_plan(statement, skip_mask)
        return grouping.group(statement)

    def run(self, sql, encoding=None):
        try:
            if self._native_token_delivery and not self.preprocess:
                from .. import _native_token_stream

                self._token_source = _native_token_stream(sql, encoding)
                stream = self._token_source
            else:
                stream = lexer.tokenize(sql, encoding)
            for filter_ in self.preprocess:
                stream = filter_.process(stream)

            # Only the private factory's source may bypass token segmentation;
            # extension-provided iterables may have unrelated metadata/methods.
            if (self._token_source is not None and stream is self._token_source
                    and hasattr(self._token_source, "statements")):
                stream = stream.statements()
            else:
                stream = StatementSplitter().process(stream)
            for statement in stream:
                if self._grouping:
                    # Grouping is delivered in S6; keep its dependency deferred
                    # so the ungrouped S5 pipeline is independently usable.
                    from . import grouping

                    if grouping._NATIVE_GROUP_PLAN_ENABLED:
                        statement = self._group_statement(statement, grouping)
                    else:
                        statement = grouping.group(statement)

                for filter_ in self.stmtprocess:
                    filter_.process(statement)
                for filter_ in self.postprocess:
                    statement = filter_.process(statement)
                yield statement
        except RecursionError as error:
            raise SQLParseError('Maximum recursion depth exceeded') from error
