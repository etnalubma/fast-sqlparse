"""CLI behavior and subprocess-origin checks, also usable against an installed wheel."""

import json
import os
import subprocess
import sys
import sysconfig
from importlib.metadata import version
from pathlib import Path

import pytest
import sqlparse.cli as reference_cli

import fast_sqlparse
from fast_sqlparse import cli


def test_parser_identity_options_defaults_and_bool_quirks():
    parser = cli.create_parser()
    reference = reference_cli.create_parser()
    assert parser.prog == 'fast-sqlformat'
    args = ['file.sql', '--comma_first', 'False', '--compact', '0', '-r']
    assert vars(parser.parse_args(args)) == vars(reference.parse_args(args))
    assert parser.parse_args(args).comma_first is True
    assert parser.parse_args(args).compact is True


def test_main_uses_process_argv_or_explicit_args(monkeypatch, tmp_path, capsys):
    source = tmp_path / 'input.sql'
    source.write_text('select 1', encoding='utf-8')
    monkeypatch.setattr(sys, 'argv', ['unrelated', str(source), '-k', 'upper'])
    assert cli.main() == 0
    assert capsys.readouterr().out == 'SELECT 1'
    assert cli.main([str(source)]) == 0
    assert capsys.readouterr().out == 'select 1'
    with pytest.raises(SystemExit) as error:
        cli.main([])
    assert error.value.code == 2


@pytest.fixture
def origin_probe(tmp_path):
    """Collect loaded modules and actual CLI/format calls in each process."""
    guard = tmp_path / 'sitecustomize.py'
    guard.write_text('''\
import atexit, json, os, sys
calls = []
def trace(frame, event, arg):
    if event == "call":
        module = frame.f_globals.get("__name__")
        name = frame.f_code.co_name
        if (module, name) in {
            ("fast_sqlparse.cli", "main"),
            ("fast_sqlparse", "format"),
            ("fast_sqlparse.formatter", "validate_options"),
            ("fast_sqlparse.formatter", "build_filter_stack"),
            ("fast_sqlparse.engine.filter_stack", "run"),
            ("sqlparse.cli", "main"),
            ("sqlparse", "format"),
        } or (module and module.startswith("sqlparse.") and name != "<module>"):
            calls.append([module, name, frame.f_code.co_filename])
sys.setprofile(trace)
def record():
    sys.setprofile(None)
    names = ("fast_sqlparse", "fast_sqlparse.cli", "fast_sqlparse.formatter",
             "sqlparse", "sqlparse.cli")
    data = {name: getattr(sys.modules.get(name), "__file__", None) for name in names}
    cli = sys.modules.get("fast_sqlparse.cli")
    data["formatter_module"] = getattr(
        getattr(cli, "formatter", None), "__name__", None)
    data["format_module"] = getattr(getattr(getattr(cli, "fast_sqlparse", None),
                                           "format", None), "__module__", None)
    data["calls"] = calls
    with open(os.environ["CLI_ORIGIN_REPORT"], "w", encoding="utf-8") as stream:
        json.dump(data, stream)
atexit.register(record)
''', encoding='utf-8')
    report = tmp_path / 'origin.json'
    env = os.environ.copy()
    env['CLI_ORIGIN_REPORT'] = str(report)
    env['PYTHONPATH'] = str(tmp_path)

    def run(command, *args, input_data=b''):
        report.unlink(missing_ok=True)
        result = subprocess.run(
            [*command, *map(str, args)], input=input_data, capture_output=True,
            cwd=tmp_path, env=env, check=False,
        )
        return result, json.loads(report.read_text(encoding='utf-8'))

    return run


def assert_owned_origin(report, *, formatted=True):
    root = Path(fast_sqlparse.__file__).resolve().parent
    for name in ('fast_sqlparse', 'fast_sqlparse.cli', 'fast_sqlparse.formatter'):
        assert report[name] is not None, f'{name} was not imported'
        assert Path(report[name]).resolve().is_relative_to(root), report
    assert report['formatter_module'] == 'fast_sqlparse.formatter'
    assert report['format_module'] == 'fast_sqlparse'
    calls = {(module, name, Path(path).resolve())
             for module, name, path in report['calls']}
    assert ('fast_sqlparse.cli', 'main', root / 'cli.py') in calls, report
    assert not any(
        module == 'sqlparse' or module.startswith('sqlparse.')
        for module, _, _ in calls
    ), report
    if formatted:
        assert ('fast_sqlparse', 'format', root / '__init__.py') in calls, report
        assert ('fast_sqlparse.formatter', 'validate_options',
                root / 'formatter.py') in calls, report
        assert ('fast_sqlparse.formatter', 'build_filter_stack',
                root / 'formatter.py') in calls, report
        assert ('fast_sqlparse.engine.filter_stack', 'run',
                root / 'engine' / 'filter_stack.py') in calls, report


def test_installed_entrypoints_and_negative_origin_control(origin_probe):
    executable = Path(sysconfig.get_path('scripts')) / 'fast-sqlformat'
    commands = ([str(executable)], [sys.executable, '-m', 'fast_sqlparse'])
    for command in commands:
        result, report = origin_probe(command, '-r', '-k', 'upper', '-',
                                      input_data=b'select a, b from t')
        assert result.returncode == 0, result.stderr
        assert result.stdout == b'SELECT a,\n       b\nFROM t'
        assert result.stderr == b''
        assert_owned_origin(report)
        result, report = origin_probe(command, '--version')
        assert result.returncode == 0
        assert result.stdout.decode() == version('fast-sqlparse') + '\n'
        assert_owned_origin(report, formatted=False)
        result, report = origin_probe(command, '--help')
        assert result.returncode == 0
        assert result.stdout.startswith(b'usage: fast-sqlformat ')
        assert_owned_origin(report, formatted=False)
    upstream, upstream_report = origin_probe([sys.executable, '-m', 'sqlparse'], '-',
                                             input_data=b'select 1')
    assert upstream.returncode == 0
    assert upstream_report['sqlparse.cli'] is not None
    with pytest.raises(AssertionError):
        assert_owned_origin(upstream_report)
    # Importing the successor alone must not make the upstream CLI pass the guard.
    upstream, upstream_report = origin_probe(
        [sys.executable, '-c',
         'import fast_sqlparse, runpy; '
         'runpy.run_module("sqlparse", run_name="__main__")'],
        '-', input_data=b'select 1',
    )
    assert upstream.returncode == 0
    assert upstream_report['fast_sqlparse.cli'] is not None
    assert any(
        call[:2] == ['sqlparse.cli', 'main'] for call in upstream_report['calls']
    )
    with pytest.raises(AssertionError):
        assert_owned_origin(upstream_report)


def test_origin_probe_rejects_stale_report(origin_probe):
    result, report = origin_probe([sys.executable, '-m', 'fast_sqlparse'], '--version')
    assert result.returncode == 0
    assert_owned_origin(report, formatted=False)
    with pytest.raises(FileNotFoundError):
        origin_probe([sys.executable, '-S', '-c', 'pass'])


def test_subprocess_file_encodings_and_continuation(origin_probe, tmp_path):
    command = [sys.executable, '-m', 'fast_sqlparse']
    source = tmp_path / 'input.sql'
    source.write_bytes('select café from t'.encode('cp1252'))
    output = tmp_path / 'output.sql'
    result, report = origin_probe(command, source, '--encoding', 'cp1252',
                                  '-k', 'upper', '-o', output)
    assert_owned_origin(report)
    assert result.returncode == 0 and result.stdout == result.stderr == b''
    assert output.read_bytes() == 'SELECT café FROM t'.encode('cp1252')
    result, _ = origin_probe(command, '-', '--encoding', 'cp1252', '-k', 'upper',
                             input_data='select café'.encode('cp1252'))
    assert result.returncode == 0 and result.stdout == 'SELECT café'.encode()

    second = tmp_path / 'second.sql'
    second.write_text('select 2', encoding='utf-8')
    missing = tmp_path / 'missing.sql'
    result, _ = origin_probe(command, source, missing, second, '--in-place',
                             '--encoding', 'cp1252', '-k', 'upper')
    assert result.returncode == 1 and b'Failed to read' in result.stderr
    assert source.read_bytes() == 'SELECT café FROM t'.encode('cp1252')
    assert second.read_text(encoding='utf-8') == 'SELECT 2'
    untouched = second.read_bytes()
    result, _ = origin_probe(command, second, '-o', output, '--indent_width', '0')
    assert result.returncode == 1 and b'Invalid options' in result.stderr
    assert second.read_bytes() == untouched
    assert output.read_bytes() == 'SELECT café FROM t'.encode('cp1252')


def test_subprocess_format_error_preserves_destination(origin_probe, tmp_path):
    command = [sys.executable, '-m', 'fast_sqlparse']
    source = tmp_path / 'wide.sql'
    text = 'select ' + 'a, ' * 6000 + 'a from t'
    source.write_text(text, encoding='utf-8')
    output = tmp_path / 'out.sql'
    output.write_text('unchanged', encoding='utf-8')
    result, report = origin_probe(command, source, '-r', '-o', output)
    assert_owned_origin(report)
    assert result.returncode == 1 and b'Failed to format' in result.stderr
    assert output.read_text(encoding='utf-8') == 'unchanged'
    result, _ = origin_probe(command, source, '-r', '--in-place')
    assert result.returncode == 1 and b'Failed to format' in result.stderr
    assert source.read_text(encoding='utf-8') == text
