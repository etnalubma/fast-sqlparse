"""Disabled issue #113 prototype; Python retains compatibility and public objects."""

from itertools import chain

from . import (
    _NATIVE_TOKEN_TYPES,
    _default_configuration,
    _has_surrogate,
    _native,
    _native_parse_eligible,
    _parse_route_report,
    lexer,
    sql,
)
from .engine.statement_splitter import StatementSplitter


def public_tokens(current, text, encoding):
    """Observe live configuration on every public token pull, never prefetch."""
    eligible = (
        _native is not None
        and type(text) is str
        and encoding is None
        and type(current) is lexer.Lexer
        and not _has_surrogate(text)
        and _default_configuration(current)
    )
    if not eligible:
        yield from current._get_tokens_owned(text, encoding)
        return
    cursor = _native.TokenCursor(text, _native._characters)
    position = 0
    while _default_configuration(current):
        pair = cursor.next_token()
        if pair is None:
            return
        kind, value = pair
        position += len(value)
        yield _NATIVE_TOKEN_TYPES[kind], value
    yield from current._get_tokens_owned(text, encoding, _start=position)


class StatementSource:
    """Statement batches with unchanged lookahead and full-source continuation."""

    def __init__(self, text, encoding):
        self.text = text
        self.encoding = encoding
        self._native_tokens = 0
        self._owned_tokens = 0
        self._native_statements = 0
        self._owned_statements = 0
        self._cursor = None

    def _count_owned(self, pairs):
        for pair in pairs:
            self._owned_tokens += 1
            yield pair

    def _owned_statements_from(self, pairs):
        for statement in StatementSplitter().process(pairs):
            self._owned_statements += 1
            yield statement

    def statements(self):
        current = lexer.Lexer.get_default_instance()
        if not _native_parse_eligible(self.text, self.encoding, current):
            yield from self._owned_statements_from(
                self._count_owned(lexer.tokenize(self.text, self.encoding))
            )
            return
        self._cursor = _native.TokenCursor(self.text, _native._characters)
        position = 0
        while True:
            pairs = self._cursor.next_statement()
            if pairs is None:
                return
            position += sum(len(value) for _, value in pairs)
            self._native_tokens += len(pairs)
            statement = sql.Statement(
                [sql.Token(_NATIVE_TOKEN_TYPES[kind], value) for kind, value in pairs]
            )
            self._native_statements += 1
            yield statement
            if not _default_configuration(current):
                pending = self._cursor.next_token()
                prefix = []
                if pending is not None:
                    kind, value = pending
                    position += len(value)
                    self._native_tokens += 1
                    prefix.append((_NATIVE_TOKEN_TYPES[kind], value))
                remainder = current._get_tokens_owned(self.text, _start=position)
                yield from self._owned_statements_from(
                    chain(prefix, self._count_owned(remainder))
                )
                return

    def route_report(self):
        report = _parse_route_report(
            scan=(
                "native resumable Rust cursor"
                if self._cursor is not None
                else "owned Python Lexer.get_tokens"
            ),
            native_used=self._cursor is not None,
            native_tokens=self._native_tokens,
            owned_tokens=self._owned_tokens,
        )
        report["stages"]["statement_segmentation"] = (
            "native SplitState statement batches"
            if self._native_statements
            else "Python StatementSplitter"
        )
        if self._owned_statements and self._native_statements:
            report["stages"]["statement_segmentation"] += "; then Python continuation"
            report["stages"]["scan"] += "; then owned Python continuation"
        report["statements"] = {
            "native_segmented": self._native_statements,
            "owned_segmented": self._owned_statements,
        }
        return report
