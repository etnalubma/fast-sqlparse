"""Verify installed native formatting, artifact bytes and CLI activation."""

import argparse
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

SQL = 'select id from items where id=1;'
EXPECTED = 'SELECT id\nFROM items\nWHERE id=1;'
OPTIONS = {'reindent': True, 'keyword_case': 'upper'}

# Used by console/module probes and the existing independent pre-commit probe.
CLI_GUARD = '''\
import atexit, json, os, sys
arguments = getattr(sys, 'orig_argv', [])
is_module = any(arguments[i:i+2] == ['-m', 'fast_sqlparse']
                for i in range(len(arguments)))
if os.path.basename(sys.argv[0]) == 'fast-sqlformat' or is_module:
    import fast_sqlparse as package
    original = package._native.format_simple_select
    calls = []
    def counted(text):
        result = original(text)
        calls.append(result[0] is not None)
        return result
    package._native.format_simple_select = counted
    def record():
        with open(os.environ['NATIVE_FORMAT_RECEIPT'], 'w') as stream:
            json.dump({'python': sys.executable, 'package': package.__file__,
                       'extension': package._native.__file__,
                       'binding_calls': len(calls),
                       'native_results': sum(calls)}, stream)
    atexit.register(record)
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_wheel(package, wheel):
    prefix = Path(sys.prefix).resolve()
    package_path = Path(package.__file__).resolve().parent
    extension = Path(package._native.__file__).resolve()
    assert package_path.is_relative_to(prefix)
    assert extension.is_relative_to(prefix)
    assert extension.parent == package_path
    files = {}
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.startswith('fast_sqlparse/') and (
                name.endswith(('.py', '.so', '/py.typed'))
            ):
                actual = package_path.parent / name
                expected = archive.read(name)
                assert actual.read_bytes() == expected, name
                files[name] = sha(expected)
    assert f'fast_sqlparse/{extension.name}' in files
    assert 'fast_sqlparse/__init__.py' in files
    assert 'fast_sqlparse/py.typed' in files
    return files


def check_public(package):
    original = package._native.format_simple_select
    calls = []

    def counted(text):
        result = original(text)
        calls.append(result[0] is not None)
        return result

    package._native.format_simple_select = counted
    try:
        assert package._NATIVE_FORMAT_ENABLED is True
        assert package.format(SQL, **OPTIONS) == EXPECTED
        assert calls == [True], 'Public formatting must activate without opt-in'
        assert package._format_route(SQL, **OPTIONS)['backend'] == 'native'
        for value, encoding in ((SQL.encode(), None), (io.StringIO(SQL), None),
                                (SQL, 'utf-8')):
            before = len(calls)
            assert package.format(value, encoding=encoding, **OPTIONS) == EXPECTED
            assert len(calls) == before
        return {'native_public_calls': 1, 'route': 'native', 'compatibility_inputs': 3}
    finally:
        package._native.format_simple_select = original


def check_customization(package, reference):
    from fast_sqlparse import filters, lexer, tokens

    custom = 'SELECT ID\nFROM items\nWHERE ID=1;'
    instance = lexer.Lexer.get_default_instance()
    instance.add_keywords({'ID': tokens.Keyword})
    try:
        assert package._format_route(SQL, **OPTIONS)['backend'] == 'owned'
        assert package.format(SQL, **OPTIONS) == custom
        if reference is not None:
            assert reference.format(SQL, **OPTIONS) == EXPECTED
    finally:
        instance.default_initialization()
    assert package._format_route(SQL, **OPTIONS)['backend'] == 'native'
    if reference is not None:
        original_lexer = reference.lexer.Lexer.get_default_instance()
        original_lexer.add_keywords({'ID': reference.tokens.Keyword})
        try:
            assert reference.format(SQL, **OPTIONS) == custom
            assert package.format(SQL, **OPTIONS) == EXPECTED
            assert package._format_route(SQL, **OPTIONS)['backend'] == 'native'
        finally:
            original_lexer.default_initialization()
    original_filter = filters.ReindentFilter
    calls = []

    class CustomFilter(original_filter):
        def process(self, statement):
            calls.append(True)
            return super().process(statement)

    filters.ReindentFilter = CustomFilter
    try:
        assert package._format_route(SQL, **OPTIONS)['backend'] == 'owned'
        assert package.format(SQL, **OPTIONS) == EXPECTED
        assert calls
    finally:
        filters.ReindentFilter = original_filter
    try:
        package.format(SQL, right_margin=20)
    except NotImplementedError:
        pass
    else:
        raise AssertionError('Reference right_margin failure was not preserved')
    return {'lexer_isolation': True, 'filter_lifecycle': True,
            'right_margin': 'preserved'}


def check_cli(package, work):
    receipts = []
    with tempfile.TemporaryDirectory(prefix='native-format-', dir=work) as temporary:
        directory = Path(temporary)
        (directory / 'sitecustomize.py').write_text(CLI_GUARD)
        source = directory / 'input.sql'
        source.write_text(SQL)
        report = directory / 'receipt.json'
        env = {**os.environ, 'PYTHONPATH': str(directory),
               'NATIVE_FORMAT_RECEIPT': str(report)}
        env.pop('PYTHONHOME', None)
        commands = ([str(Path(sys.executable).parent / 'fast-sqlformat')],
                    [sys.executable, '-m', 'fast_sqlparse'])
        for command in commands:
            report.unlink(missing_ok=True)
            result = subprocess.run([*command, str(source), '-r', '-k', 'upper'],
                                    cwd=directory, env=env, text=True,
                                    capture_output=True, check=True)
            assert result.stdout == EXPECTED and result.stderr == ''
            receipt = json.loads(report.read_text())
            assert receipt['binding_calls'] == receipt['native_results'] == 1
            assert Path(receipt['package']).resolve() == (
                Path(package.__file__).resolve())
            assert Path(receipt['extension']).resolve() == (
                Path(package._native.__file__).resolve())
            receipts.append({'command': command, **receipt})
    return receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wheel', type=Path, required=True)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', action='store_true')
    args = parser.parse_args()
    if not args.reference:
        assert importlib.util.find_spec('sqlparse') is None
    import fast_sqlparse as package

    reference = None
    if args.reference:
        import sqlparse as reference
        assert reference.__version__ == '0.6.1'
    record = {'python': sys.version, 'package': package.__file__,
              'extension': package._native.__file__, 'wheel': str(args.wheel),
              'wheel_sha256': sha(args.wheel.read_bytes()),
              'installed_files': verify_wheel(package, args.wheel),
              'public': check_public(package),
              'customization': check_customization(package, reference),
              'cli': check_cli(package, args.work_dir)}
    with args.output.open('x') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print('Installed native formatter activation/artifact/isolation probe passed')


if __name__ == '__main__':
    main()
