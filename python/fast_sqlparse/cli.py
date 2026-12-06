# Copyright (C) 2009-2020 the sqlparse authors and contributors
# <see AUTHORS file>
#
# This module is part of python-sqlparse and is released under
# the BSD License: https://opensource.org/licenses/BSD-3-Clause

"""SQL formatting command line and callable parser APIs."""

import argparse
import sys
from importlib.metadata import version
from io import TextIOWrapper

import fast_sqlparse
from fast_sqlparse import formatter
from fast_sqlparse.exceptions import SQLParseError


def create_parser():
    case_choices = ['upper', 'lower', 'capitalize']
    parser = argparse.ArgumentParser(
        prog='fast-sqlformat',
        description='Format FILE according to OPTIONS. Use "-" as FILE '
                    'to read from stdin.',
        usage='%(prog)s [OPTIONS] FILE [FILE ...]',
    )
    parser.add_argument('filename', nargs='+',
                        help='file(s) to format (use "-" for stdin)')
    parser.add_argument('-o', '--outfile', dest='outfile', metavar='FILE',
                        help='write output to FILE (defaults to stdout)')
    parser.add_argument('--in-place', dest='inplace', action='store_true',
                        default=False,
                        help='format files in-place (overwrite existing files)')
    parser.add_argument('--version', action='version', version=version('fast-sqlparse'))
    group = parser.add_argument_group('Formatting Options')
    group.add_argument('-k', '--keywords', metavar='CHOICE', dest='keyword_case',
                       choices=case_choices, help='change case of keywords, CHOICE is '
                       'one of {}'.format(', '.join(f'"{x}"' for x in case_choices)))
    group.add_argument('-i', '--identifiers', metavar='CHOICE', dest='identifier_case',
                       choices=case_choices, help='change case of identifiers, CHOICE '
                       'is one of {}'.format(', '.join(f'"{x}"' for x in case_choices)))
    group.add_argument('-l', '--language', metavar='LANG', dest='output_format',
                       choices=['python', 'php'], help='output a snippet in programming'
                       ' language LANG, choices are "python", "php"')
    group.add_argument('--strip-comments', dest='strip_comments', action='store_true',
                       default=False, help='remove comments')
    group.add_argument('-r', '--reindent', dest='reindent', action='store_true',
                       default=False, help='reindent statements')
    group.add_argument('--indent_width', dest='indent_width', default=2, type=int,
                       help='indentation width (defaults to 2 spaces)')
    group.add_argument('--indent_after_first', dest='indent_after_first',
                       action='store_true', default=False,
                       help='indent after first line of statement (e.g. SELECT)')
    group.add_argument('--indent_columns', dest='indent_columns', action='store_true',
                       default=False,
                       help='indent all columns by indent_width instead of keyword '
                       'length')
    group.add_argument('-a', '--reindent_aligned', action='store_true', default=False,
                       help='reindent statements to aligned format')
    group.add_argument('-s', '--use_space_around_operators', action='store_true',
                       default=False, help='place spaces around mathematical operators')
    group.add_argument('--wrap_after', dest='wrap_after', default=0, type=int,
                       help='Column after which lists should be wrapped')
    group.add_argument('--comma_first', dest='comma_first', default=False, type=bool,
                       help='Insert linebreak before comma (default False)')
    group.add_argument('--compact', dest='compact', default=False, type=bool,
                       help='Try to produce more compact output (default False)')
    group.add_argument('--encoding', dest='encoding', default='utf-8',
                       help='Specify the input encoding (default utf-8)')
    return parser


def _error(msg):
    sys.stderr.write(f'[ERROR] {msg}\n')
    return 1


def _process_file(filename, args):
    if filename == '-' and args.inplace:
        return _error('Cannot use --in-place with stdin')
    if filename == '-':
        wrapper = TextIOWrapper(sys.stdin.buffer, encoding=args.encoding)
        try:
            data = wrapper.read()
        finally:
            wrapper.detach()
    else:
        try:
            with open(filename, encoding=args.encoding) as stream:
                data = ''.join(stream.readlines())
        except OSError as error:
            return _error(f'Failed to read {filename}: {error}')

    # Format before opening the destination, so failures cannot truncate it.
    try:
        options = formatter.validate_options(vars(args))
    except SQLParseError as error:
        return _error(f'Invalid options: {error}')
    # File controls have already been applied to the decoded text. Keep them out
    # of the formatter's option bundle, including the now-irrelevant encoding.
    format_options = {key: value for key, value in options.items()
                      if key not in {'filename', 'outfile', 'inplace', 'encoding'}}
    try:
        result = fast_sqlparse.format(data, **format_options)
    except SQLParseError as error:
        return _error(f'Failed to format {filename}: {error}')

    if args.inplace:
        outfile = filename
    elif args.outfile:
        outfile = args.outfile
    else:
        sys.stdout.write(result)
        sys.stdout.flush()
        return 0
    try:
        with open(outfile, 'w', encoding=args.encoding) as stream:
            stream.write(result)
    except OSError as error:
        return _error(f'Failed to open {outfile}: {error}')
    return 0


def main(args=None):
    args = create_parser().parse_args(args)
    if len(args.filename) > 1:
        if args.outfile:
            return _error('Cannot use -o/--outfile with multiple files')
        if not args.inplace:
            return _error('Multiple files require --in-place flag')
    exit_code = 0
    for filename in args.filename:
        result = _process_file(filename, args)
        if result != 0:
            exit_code = result
    return exit_code
