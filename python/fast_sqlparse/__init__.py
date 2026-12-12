# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Compatibility-first SQL splitting and owned parsing interfaces."""

from __future__ import annotations

from collections.abc import Generator
from importlib.metadata import version
from typing import IO, Any

from . import (
    engine as _owned_engine,
    filters as _owned_filters,
    formatter as _owned_formatter,
    lexer as _owned_lexer,
    sql as _owned_sql,
    tokens as T,
)

try:
    from . import _native
except ImportError:  # pragma: no cover - source checkout without a built extension
    _native = None

__all__ = [
    "split",
    "parse",
    "parsestream",
    "format",
    "cli",
    "engine",
    "filters",
    "formatter",
    "sql",
    "tokens",
]

__version__ = version("fast-sqlparse")

_DEFAULT_REGEX = None
_DEFAULT_KEYWORDS = None


def _snapshot_lexer(current: Any | None = None) -> tuple[Any, ...]:
    """Capture the owned lexer's configuration without modifying its singleton."""
    current = current or _owned_lexer.Lexer.get_default_instance()
    regex = tuple(
        (matcher.__self__.pattern, matcher.__self__.flags, action)
        for matcher, action in current._SQL_REGEX
    )
    return regex, current._keywords


def _pristine_owned_configuration() -> tuple[Any, ...]:
    """Snapshot independent defaults before callers can customize the owned lexer."""
    pristine = _owned_lexer.Lexer()
    pristine.default_initialization()
    regex, keywords = _snapshot_lexer(pristine)
    return regex, [dictionary.copy() for dictionary in keywords]


_PRISTINE_REGEX, _PRISTINE_KEYWORDS = _pristine_owned_configuration()

_NATIVE_FORMAT_OPTIONS = {
    "keyword_case": "upper",
    "identifier_case": None,
    "output_format": None,
    "strip_comments": False,
    "use_space_around_operators": False,
    "strip_whitespace": True,
    "indent_columns": False,
    "reindent": True,
    "reindent_aligned": False,
    "indent_after_first": False,
    "indent_char": " ",
    "indent_width": 2,
    "wrap_after": 0,
    "comma_first": False,
    "compact": False,
    "right_margin": None,
}
# The isolated formatter investment gate passed; dispatch remains grammar-bound.
_NATIVE_FORMAT_ENABLED = True


def _format_pipeline_components() -> tuple[Any, ...]:
    stack = _owned_engine.FilterStack
    splitter = _owned_engine.filter_stack.StatementSplitter
    components = (
        stack,
        splitter,
        _owned_filters.KeywordCaseFilter,
        _owned_filters.StripWhitespaceFilter,
        _owned_filters.ReindentFilter,
        _owned_filters.SerializerUnicode,
    )
    return (
        *components,
        _owned_formatter.validate_options,
        _owned_formatter.build_filter_stack,
        _owned_lexer.Lexer,
        _owned_lexer.tokenize,
        _owned_lexer.Lexer.get_tokens,
        _owned_lexer.Lexer._get_tokens_owned,
        _owned_lexer.Lexer.is_keyword,
        getattr(stack, "run", None),
        getattr(stack, "enable_grouping", None),
        getattr(splitter, "_reset", None),
        getattr(_owned_filters.KeywordCaseFilter, "ttype", None),
        *(getattr(component, attribute, None)
          for component in components for attribute in ("__init__", "process")),
    )


_DEFAULT_FORMAT_PIPELINE = _format_pipeline_components()
_DEFAULT_FORMAT_GROUPING = {
    name: function
    for name, function in vars(_owned_engine.grouping).items()
    if name.startswith("group_")
    or name in {"group", "align_comments", "_group", "_group_with_plan"}
}
_DEFAULT_PARSE_PIPELINE = (
    _owned_engine.FilterStack,
    _owned_engine.FilterStack.__init__,
    _owned_engine.FilterStack.run,
    _owned_engine.StatementSplitter,
    _owned_engine.StatementSplitter.__init__,
    _owned_engine.StatementSplitter._reset,
    _owned_engine.StatementSplitter.process,
    _owned_lexer.tokenize,
    _owned_lexer.Lexer.get_tokens,
    _owned_engine.grouping.group,
    _owned_sql.Token,
    _owned_sql.Statement,
    _owned_sql.TokenList.group_tokens,
)
_NATIVE_PARSE_ENABLED = True
# Private issue #113 prototype, not accepted production dispatch.
_NATIVE_SEGMENTATION_ENABLED = False
_NATIVE_TOKEN_TYPES = {
    "Whitespace": T.Whitespace,
    "Newline": T.Newline,
    "CommentSingle": T.Comment.Single,
    "CommentSingleHint": T.Comment.Single.Hint,
    "CommentMultiline": T.Comment.Multiline,
    "CommentMultilineHint": T.Comment.Multiline.Hint,
    "StringSingle": T.String.Single,
    "StringSymbol": T.String.Symbol,
    "Literal": T.Literal,
    "Placeholder": T.Name.Placeholder,
    "Command": T.Command,
    "Name": T.Name,
    "NameBuiltin": T.Name.Builtin,
    "NumberInteger": T.Number.Integer,
    "NumberFloat": T.Number.Float,
    "NumberHex": T.Number.Hexadecimal,
    "Punctuation": T.Punctuation,
    "Assignment": T.Assignment,
    "Wildcard": T.Wildcard,
    "Operator": T.Operator,
    "Comparison": T.Operator.Comparison,
    "Keyword": T.Keyword,
    "KeywordDML": T.Keyword.DML,
    "KeywordDDL": T.Keyword.DDL,
    "KeywordDCL": T.Keyword.DCL,
    "KeywordCTE": T.Keyword.CTE,
    "KeywordOrder": T.Keyword.Order,
    "KeywordTzCast": T.Keyword.TZCast,
    "Error": T.Error,
}


def _default_configuration(current: Any | None = None) -> bool:
    global _DEFAULT_REGEX, _DEFAULT_KEYWORDS
    if _DEFAULT_REGEX is None:
        _DEFAULT_REGEX, _DEFAULT_KEYWORDS = _PRISTINE_REGEX, _PRISTINE_KEYWORDS
    return _snapshot_lexer(current) == (_DEFAULT_REGEX, _DEFAULT_KEYWORDS)


def _parse_pipeline_pristine() -> bool:
    return (
        _owned_engine.FilterStack,
        _owned_engine.FilterStack.__init__,
        _owned_engine.FilterStack.run,
        _owned_engine.StatementSplitter,
        _owned_engine.StatementSplitter.__init__,
        _owned_engine.StatementSplitter._reset,
        _owned_engine.StatementSplitter.process,
        _owned_lexer.tokenize,
        _owned_lexer.Lexer.get_tokens,
        _owned_engine.grouping.group,
        _owned_sql.Token,
        _owned_sql.Statement,
        _owned_sql.TokenList.group_tokens,
    ) == _DEFAULT_PARSE_PIPELINE


def _native_parse_eligible(sql: Any, encoding: str | None, current: Any) -> bool:
    return (
        _native is not None
        and type(sql) is str
        and encoding is None
        and type(current) is _owned_lexer.Lexer
        and not _has_surrogate(sql)
        and _default_configuration(current)
        and _parse_pipeline_pristine()
    )


def _parse_route_report(
    *,
    operation: str = "parse",
    scan: str,
    native_used: bool,
    native_tokens: int | None = None,
    owned_tokens: int | None = None,
) -> dict[str, Any]:
    report = {
        "operation": operation,
        "backend": "hybrid" if native_used else "owned",
        "stages": {
            "scan": scan,
            "token_mapping": (
                "per-token native Kind to Python token type"
                if native_used
                else "owned Python token types"
            ),
            "statement_segmentation": "Python StatementSplitter",
            "grouping": (
                "Python orchestration; native 14-pass cluster requires separate "
                "binding observation"
            ),
            "tree_construction": "Python-owned mutable token/tree objects",
        },
    }
    if native_tokens is not None or owned_tokens is not None:
        report["tokens"] = {"native": native_tokens, "owned": owned_tokens}
    return report


class _NativeTokenStream:
    """Deliver native tokens lazily, switching to the live owned lexer if needed."""

    def __init__(self, sql: Any, encoding: str | None):
        self._sql = sql
        self._encoding = encoding
        self._started = False
        self._lexer = None
        self._cursor = None
        self._owned = None
        self._position = 0
        self._native_tokens = 0
        self._owned_tokens = 0
        self._route = "pending"
        self._check_configuration = False

    def __iter__(self):
        return self

    def __next__(self):
        if not self._started:
            self._started = True
            self._lexer = _owned_lexer.Lexer.get_default_instance()
            if _native_parse_eligible(self._sql, self._encoding, self._lexer):
                self._cursor = _native.TokenCursor(self._sql, _native._characters)
                self._route = "native"
            else:
                self._start_owned(self._sql, use_tokenize=True)

        if self._cursor is not None and self._check_configuration:
            self._check_configuration = False
            if not _default_configuration(self._lexer):
                self._start_owned(self._sql, start=self._position)
                self._route = "hybrid" if self._native_tokens else "owned"

        if self._cursor is not None:
            pair = self._cursor.next_token()
            if pair is None:
                raise StopIteration
            kind, value = pair
            self._position += len(value)
            self._native_tokens += 1
            return _NATIVE_TOKEN_TYPES[kind], value

        token = next(self._owned)
        self._owned_tokens += 1
        return token

    def _statement_resumed(self):
        self._check_configuration = True

    def _start_owned(
        self, sql: Any, *, use_tokenize: bool = False, start: int | None = None
    ):
        self._cursor = None
        if use_tokenize:
            self._owned = _owned_lexer.tokenize(sql, self._encoding)
        elif start is not None:
            # Keep the full source so custom regexes can inspect left context.
            self._owned = self._lexer._get_tokens_owned(
                sql, self._encoding, _start=start
            )
        else:
            self._owned = self._lexer.get_tokens(sql, self._encoding)
        if self._route == "pending":
            self._route = "owned"

    def route_report(self) -> dict[str, Any]:
        if self._native_tokens and self._owned_tokens:
            scan = "native resumable cursor, then owned Python continuation"
        elif self._native_tokens or self._route == "native":
            scan = "native resumable Rust cursor"
        else:
            scan = "owned Python Lexer.get_tokens"
        native_used = bool(self._native_tokens) or self._route == "native"
        return _parse_route_report(
            scan=scan,
            native_used=native_used,
            native_tokens=self._native_tokens,
            owned_tokens=self._owned_tokens,
        )


def _native_token_stream(sql: Any, encoding: str | None) -> _NativeTokenStream:
    if _NATIVE_SEGMENTATION_ENABLED:
        from ._token_pipeline import StatementSource

        return StatementSource(sql, encoding)
    return _NativeTokenStream(sql, encoding)


def _parse_stream_with_route(
    sql: Any, encoding: str | None = None, *, native_tokens: bool = False
):
    stack = _owned_engine.FilterStack()
    stack.enable_grouping()
    stack._native_token_delivery = native_tokens
    return stack.run(sql, encoding), stack


def _parse_complete_with_route(
    sql: Any, encoding: str | None = None, *, native_tokens: bool = False
):
    stream, stack = _parse_stream_with_route(
        sql, encoding, native_tokens=native_tokens
    )
    statements = tuple(stream)
    source = stack._token_source
    route = source.route_report() if source is not None else _parse_route_report(
        scan="owned Python Lexer.get_tokens",
        native_used=False,
        native_tokens=0,
        owned_tokens=None,
    )
    return statements, route


def _split_owned(
    sql: Any, encoding: str | None = None, strip_semicolon: Any = False
) -> list[str]:
    """Split through the private Python-owned lexer and statement pipeline."""
    from .engine import FilterStack

    stack = FilterStack(strip_semicolon=strip_semicolon)
    return [str(statement).strip() for statement in stack.run(sql, encoding)]


def split(
    sql: str, encoding: str | None = None, strip_semicolon: bool = False
) -> list[str]:
    """Split SQL statements with sqlparse 0.6.1-compatible behavior.

    Native execution is used for ordinary strings under the unmodified default
    lexer. All other supported inputs and custom lexer configurations use the
    owned Python implementation.
    """
    return _split_with_backend(sql, encoding, strip_semicolon)[0]


def parse(sql: str, encoding: str | None = None) -> tuple[_owned_sql.Statement, ...]:
    """Parse SQL into a tuple of owned, grouped statement trees."""
    stream, _stack = _parse_stream_with_route(
        sql, encoding, native_tokens=_NATIVE_PARSE_ENABLED
    )
    return tuple(stream)


def parsestream(
    stream: str | IO[str], encoding: str | None = None
) -> Generator[_owned_sql.Statement, None, None]:
    """Return a lazy iterator of owned, grouped statement trees."""
    result, _stack = _parse_stream_with_route(
        stream, encoding, native_tokens=_NATIVE_PARSE_ENABLED
    )
    return result


def _parse_route(
    operation: str = "parse",
    sql: Any = None,
    encoding: str | None = None,
    *,
    native_parse: bool | None = None,
) -> dict[str, Any]:
    """Report the route selected for a parsing operation and input shape."""
    if operation not in {"parse", "parsestream"}:
        raise ValueError(f"unknown parsing operation: {operation!r}")
    if native_parse is None:
        native_parse = _NATIVE_PARSE_ENABLED
    current = _owned_lexer.Lexer.get_default_instance()
    native_used = native_parse and _native_parse_eligible(sql, encoding, current)
    return _parse_route_report(
        operation=operation,
        scan=(
            "native resumable Rust cursor"
            if native_used
            else "owned Python Lexer.get_tokens"
        ),
        native_used=native_used,
    )


def format(sql: str, encoding: str | None = None, **options: Any) -> str:
    """Format the restricted flat-SELECT bundle natively, otherwise use owned Python."""
    options = _owned_formatter.validate_options(options)
    if _NATIVE_FORMAT_ENABLED and _format_native_eligible(sql, encoding, options):
        native_result, _scanned = _native.format_simple_select(sql)
        if native_result is not None:
            return native_result
    return _format_owned(sql, encoding, options)


def _format_owned(sql: str, encoding: str | None, options: dict[str, Any]) -> str:
    stack = _owned_engine.FilterStack()
    _owned_formatter.build_filter_stack(stack, options)
    stack.enable_grouping()
    stack.postprocess.append(_owned_filters.SerializerUnicode())
    return "".join(stack.run(sql, encoding))


def _format_pipeline_pristine() -> bool:
    return (
        _format_pipeline_components() == _DEFAULT_FORMAT_PIPELINE
        and all(getattr(_owned_engine.grouping, name, None) is function
                for name, function in _DEFAULT_FORMAT_GROUPING.items())
    )


def _format_lexer_pristine() -> bool:
    current = _owned_lexer.Lexer.get_default_instance()
    return (
        type(current) is _owned_lexer.Lexer
        and not any(name in vars(current)
                    for name in ("get_tokens", "_get_tokens_owned", "is_keyword"))
        and _default_configuration(current)
    )


def _format_options_match(options: dict[str, Any]) -> bool:
    for name, expected in _NATIVE_FORMAT_OPTIONS.items():
        value = options.get(name, expected)
        if type(value) is not type(expected) or value != expected:
            return False
    return True


def _format_input_candidate_shape(sql: Any, encoding: str | None) -> bool:
    if (
        _native is None
        or type(sql) is not str
        or encoding is not None
        or len(sql) < 7
        or sql[:6].lower() != "select"
        or not sql[6].isspace()
    ):
        return False
    cursor = 6
    while cursor < len(sql) and sql[cursor].isspace():
        cursor += 1
    if cursor == len(sql) or not (
        sql[cursor].isascii() and (sql[cursor].isalpha() or sql[cursor] == "_")
    ):
        return False
    end = cursor + 1
    while end < len(sql) and (sql[end].isalnum() or sql[end] == "_"):
        end += 1
    return (
        sql[cursor:end].lower() not in {"case", "distinct", "all", "top"}
        and sql.isascii()
    )


def _format_grouping_limits_pristine() -> bool:
    grouping = _owned_engine.grouping
    depth = getattr(grouping, "MAX_GROUPING_DEPTH", None)
    count = getattr(grouping, "MAX_GROUPING_TOKENS", None)
    return (
        type(depth) is int and depth == 100
        and type(count) is int and count == 10_000
    )


def _format_native_eligible(
    sql: Any, encoding: str | None, options: dict[str, Any]
) -> bool:
    return (
        _format_input_candidate_shape(sql, encoding)
        and options.get("reindent") is True
        and type(options.get("keyword_case")) is str
        and options.get("keyword_case") == "upper"
        and options.keys() <= _NATIVE_FORMAT_OPTIONS.keys()
        and _format_options_match(options)
        and _format_lexer_pristine()
        and _format_pipeline_pristine()
        and _format_grouping_limits_pristine()
    )


def _format_route(
    sql: str, encoding: str | None = None, **options: Any
) -> dict[str, Any]:
    """Report the actual native/owned formatting stages for one call shape."""
    normalized = _owned_formatter.validate_options(dict(options))
    owned_stages = {
        "scan": "python",
        "statement_segmentation": "python",
        "grouping": "python",
        "filters": "python",
        "serialization": "python",
    }
    if not _NATIVE_FORMAT_ENABLED or not _format_native_eligible(
        sql, encoding, normalized
    ):
        return {"operation": "format", "backend": "owned", "stages": owned_stages}

    output, scanned = _native.format_simple_select(sql)
    if output is not None:
        return {
            "operation": "format",
            "backend": "native",
            "candidate": (
                "restricted flat-SELECT formatter for keyword_case=upper "
                "and reindent=True"
            ),
            "stages": {
                "scan": "native",
                "statement_segmentation": "native flat-SELECT parser",
                "grouping": "native private flat SELECT-list representation",
                "filters": (
                    "native keyword-case and reindent transformations for the "
                    "recognized grammar"
                ),
                "serialization": "native Rust String",
            },
        }
    if scanned:
        return {
            "operation": "format",
            "backend": "hybrid",
            "candidate": (
                "native grammar probe rejected the input; owned formatter "
                "rescans and formats it"
            ),
            "stages": {
                "scan": "native candidate probe, then python owned scan",
                "statement_segmentation": "python",
                "grouping": "python",
                "filters": "python",
                "serialization": "python",
            },
        }
    return {
        "operation": "format",
        "backend": "owned",
        "candidate": "native byte prefilter rejected the input before token scanning",
        "stages": owned_stages,
    }


# Expose the callable CLI APIs on the package, like the reference package.
from . import cli as cli  # noqa: E402


def _split_with_backend(
    sql: Any, encoding: str | None = None, strip_semicolon: bool = False
) -> tuple[list[str], str]:
    if (
        _native is None
        or not isinstance(sql, str)
        or type(strip_semicolon) is not bool
        or not _default_configuration()
    ):
        return _split_owned(sql, encoding, strip_semicolon), "owned"
    try:
        result = _native.split_if_supported(sql, bool(strip_semicolon))
    except UnicodeEncodeError:
        # PyO3's `&str` extraction rejects lone surrogates during UTF-8
        # conversion. Let that boundary detect the uncommon fallback case
        # instead of scanning every ordinary input in Python first.
        return _split_owned(sql, encoding, strip_semicolon), "owned"
    except Exception:
        return _split_owned(sql, encoding, strip_semicolon), "owned"
    if result is None:
        return _split_owned(sql, encoding, strip_semicolon), "owned"
    return result, "native"


def _has_surrogate(value: str) -> bool:
    return any(0xD800 <= ord(character) <= 0xDFFF for character in value)


def _debug_backend() -> str | None:
    """Deprecated diagnostic retained without shared routing state."""
    return None


def _tokenize_native(sql: str) -> list[tuple[Any, str]]:
    """Private diagnostic tokenizer returning canonical token types and exact values."""
    if (
        _native is None
        or not isinstance(sql, str)
        or _has_surrogate(sql)
        or not _default_configuration()
    ):
        raise RuntimeError(
            "native tokenizer unavailable for this input or lexer configuration"
        )
    return [
        (_NATIVE_TOKEN_TYPES[kind], value) for kind, value in _native.tokenize(sql)
    ]
