#
# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""Owned formatting option validation and lexical filter configuration."""

from . import filters
from .exceptions import SQLParseError


def validate_options(options):
    """Validate and normalize options in the reference's observable order."""
    kwcase = options.get('keyword_case')
    if kwcase not in [None, 'upper', 'lower', 'capitalize']:
        raise SQLParseError(f'Invalid value for keyword_case: {kwcase!r}')
    idcase = options.get('identifier_case')
    if idcase not in [None, 'upper', 'lower', 'capitalize']:
        raise SQLParseError(f'Invalid value for identifier_case: {idcase!r}')
    ofrmt = options.get('output_format')
    if ofrmt not in [None, 'sql', 'python', 'php']:
        raise SQLParseError(f'Unknown output format: {ofrmt!r}')

    for key, label in [('strip_comments', 'strip_comments'),
                       ('use_space_around_operators', 'use_space_around_operators'),
                       ('strip_whitespace', 'strip_whitespace')]:
        value = options.get(key, False)
        if value not in [True, False]:
            raise SQLParseError(f'Invalid value for {label}: {value!r}')

    truncate_strings = options.get('truncate_strings')
    if truncate_strings is not None:
        try:
            truncate_strings = int(truncate_strings)
        except (ValueError, TypeError):
            raise SQLParseError(
                f'Invalid value for truncate_strings: {truncate_strings!r}'
            ) from None
        if truncate_strings <= 1:
            raise SQLParseError(
                f'Invalid value for truncate_strings: {truncate_strings!r}'
            )
        options['truncate_strings'] = truncate_strings
        options['truncate_char'] = options.get('truncate_char', '[...]')

    indent_columns = options.get('indent_columns', False)
    if indent_columns not in [True, False]:
        raise SQLParseError(f'Invalid value for indent_columns: {indent_columns!r}')
    elif indent_columns:
        options['reindent'] = True
    options['indent_columns'] = indent_columns

    reindent = options.get('reindent', False)
    if reindent not in [True, False]:
        raise SQLParseError(f'Invalid value for reindent: {reindent!r}')
    elif reindent:
        options['strip_whitespace'] = True

    reindent_aligned = options.get('reindent_aligned', False)
    if reindent_aligned not in [True, False]:
        raise SQLParseError(f'Invalid value for reindent: {reindent_aligned!r}')
    elif reindent_aligned:
        options['strip_whitespace'] = True

    indent_after_first = options.get('indent_after_first', False)
    if indent_after_first not in [True, False]:
        raise SQLParseError(
            f'Invalid value for indent_after_first: {indent_after_first!r}'
        )
    options['indent_after_first'] = indent_after_first

    indent_tabs = options.get('indent_tabs', False)
    if indent_tabs not in [True, False]:
        raise SQLParseError(f'Invalid value for indent_tabs: {indent_tabs!r}')
    options['indent_char'] = '\t' if indent_tabs else ' '

    for key, default, message, minimum in (
        ('indent_width', 2, 'indent_width requires an integer', 1),
        ('wrap_after', 0, 'wrap_after requires an integer', 0),
    ):
        try:
            value = int(options.get(key, default))
        except (TypeError, ValueError):
            raise SQLParseError(message) from None
        if value < minimum:
            raise SQLParseError(
                'indent_width requires a positive integer' if key == 'indent_width'
                else 'wrap_after requires a positive integer'
            )
        options[key] = value

    for key, message in (('comma_first', 'comma_first requires a boolean value'),
                         ('compact', 'compact requires a boolean value')):
        value = options.get(key, False)
        if value not in [True, False]:
            raise SQLParseError(message)
        options[key] = value

    right_margin = options.get('right_margin')
    if right_margin is not None:
        try:
            right_margin = int(right_margin)
        except (TypeError, ValueError):
            raise SQLParseError('right_margin requires an integer') from None
        if right_margin < 10:
            raise SQLParseError('right_margin requires an integer > 10')
    options['right_margin'] = right_margin
    return options


def build_filter_stack(stack, options):
    """Configure owned lexical and grouped filters in reference order."""
    if options.get('keyword_case'):
        stack.preprocess.append(filters.KeywordCaseFilter(options['keyword_case']))
    if options.get('identifier_case'):
        stack.preprocess.append(
            filters.IdentifierCaseFilter(options['identifier_case'])
        )
    if options.get('truncate_strings'):
        stack.preprocess.append(filters.TruncateStringFilter(
            width=options['truncate_strings'], char=options['truncate_char']))
    if options.get('use_space_around_operators'):
        stack.enable_grouping()
        stack.stmtprocess.append(filters.SpacesAroundOperatorsFilter())
    if options.get('strip_comments'):
        stack.enable_grouping()
        stack.stmtprocess.append(filters.StripCommentsFilter())
    if options.get('strip_whitespace') or options.get('reindent'):
        stack.enable_grouping()
        stack.stmtprocess.append(filters.StripWhitespaceFilter())
    if options.get('reindent'):
        stack.enable_grouping()
        stack.stmtprocess.append(filters.ReindentFilter(
            char=options['indent_char'], width=options['indent_width'],
            indent_after_first=options['indent_after_first'],
            indent_columns=options['indent_columns'], wrap_after=options['wrap_after'],
            comma_first=options['comma_first'], compact=options['compact']))
    if options.get('reindent_aligned'):
        stack.enable_grouping()
        stack.stmtprocess.append(filters.AlignedIndentFilter(char=options['indent_char']))
    if options.get('right_margin'):
        stack.enable_grouping()
        stack.stmtprocess.append(filters.RightMarginFilter(options['right_margin']))
    output_format = options.get('output_format')
    if output_format and output_format.lower() == 'php':
        stack.postprocess.append(filters.OutputPHPFilter())
    elif output_format and output_format.lower() == 'python':
        stack.postprocess.append(filters.OutputPythonFilter())
    return stack
