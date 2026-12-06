#!/usr/bin/env python3
"""Exercise a SQL hook in a clean consumer and pre-commit environment.

By default, the working-tree manifest is used with a committed CLI dependency.
Pass --repository-hook to install the manifest from the specified Git revision.
"""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command, *, cwd, env, expected=0):
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True)
    print(f"$ {' '.join(map(str, command))}\n{result.stdout}{result.stderr}", end='')
    if result.returncode != expected:
        raise AssertionError(f'expected status {expected}, got {result.returncode}')
    print(f'[status {result.returncode}]')
    return result


def config(manifest, dependency, args=None, *, repository=None, revision=None):
    if repository is not None:
        result = (f'repos:\n- repo: {json.dumps(repository)}\n'
                  f'  rev: {json.dumps(revision)}\n  hooks:\n'
                  '  - id: fast-sqlformat\n')
        if args is not None:
            result += f'    args: {json.dumps(args)}\n'
        return result
    # Consume the working-tree manifest, retaining pre-commit's own YAML parser.
    hook = ''.join('  ' + line for line in manifest.splitlines(keepends=True))
    hook += f'    additional_dependencies: [{json.dumps(dependency)}]\n'
    if args is not None:
        # Replace, rather than duplicate, the manifest's args field.
        assert hook.count('    args: [--in-place, --reindent]\n') == 1
        hook = hook.replace('    args: [--in-place, --reindent]\n',
                            f'    args: {json.dumps(args)}\n')
    return 'repos:\n- repo: local\n  hooks:\n' + hook


def assert_upstream_cli(report, python, cli_path):
    assert report['python'] == str(python)
    calls = {(module, name, Path(path)) for module, name, path in report['calls']}
    assert ('sqlparse.cli', 'main', cli_path) in calls
    assert not any(module == 'fast_sqlparse.cli' and name == 'main'
                   for module, name, _ in calls)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True,
                        help='existing commit with the CLI')
    parser.add_argument('--source', default=ROOT.as_uri(), help='git repository URL')
    parser.add_argument('--repository-hook', action='store_true',
                        help='install the hook manifest from the Git revision')
    options = parser.parse_args()
    dependency = f'git+{options.source}@{options.revision}'
    manifest_path = ROOT / '.pre-commit-hooks.yaml'
    manifest = manifest_path.read_text(encoding='utf-8')

    with tempfile.TemporaryDirectory(prefix='fast-sqlparse-pre-commit-') as temporary:
        root = Path(temporary)
        consumer = root / 'consumer'
        consumer.mkdir()
        env = os.environ.copy()
        env['PRE_COMMIT_HOME'] = str(root / 'cache')
        env.pop('PYTHONPATH', None)
        env.pop('PYTHONHOME', None)
        run(['pre-commit', 'validate-manifest', str(manifest_path)],
            cwd=consumer, env=env)
        run(['git', 'init', '-q'], cwd=consumer, env=env)
        cfg = consumer / '.pre-commit-config.yaml'
        repository = options.source if options.repository_hook else None
        cfg.write_text(config(manifest, dependency, repository=repository,
                              revision=options.revision), encoding='utf-8')
        sql = consumer / 'query.sql'
        text = consumer / 'notes.txt'
        original = 'select a, b from t;\n'
        sql.write_text(original, encoding='utf-8')
        text.write_text(original, encoding='utf-8')
        run(['git', 'add', '.pre-commit-config.yaml', 'query.sql', 'notes.txt'],
            cwd=consumer, env=env)
        run(['pre-commit', 'install', '--install-hooks'], cwd=consumer, env=env)

        probe = root / 'probe'
        probe.mkdir()
        report = root / 'origin.json'
        (probe / 'sitecustomize.py').write_text('''\
import atexit, json, os, sys
if os.path.basename(sys.argv[0]) in ("fast-sqlformat", "sqlformat"):
    calls = []
    def trace(frame, event, arg):
        if event == "call":
            module = frame.f_globals.get("__name__", "")
            if module in ("fast_sqlparse", "sqlparse") or module.startswith(
                    ("fast_sqlparse.", "sqlparse.")):
                calls.append([module, frame.f_code.co_name, frame.f_code.co_filename])
    sys.setprofile(trace)
    def record():
        sys.setprofile(None)
        with open(os.environ["HOOK_ORIGIN_REPORT"], "w", encoding="utf-8") as stream:
            json.dump({"python": sys.executable, "calls": calls}, stream)
    atexit.register(record)
''', encoding='utf-8')
        env['PYTHONPATH'] = str(probe)
        env['HOOK_ORIGIN_REPORT'] = str(report)
        run(['pre-commit', 'run', '--all-files'], cwd=consumer, env=env, expected=1)
        observed = json.loads(report.read_text(encoding='utf-8'))
        calls = {(module, name) for module, name, _ in observed['calls']}
        assert ('fast_sqlparse.cli', 'main') in calls
        assert ('fast_sqlparse', 'format') in calls
        assert not any(module == 'sqlparse' or module.startswith('sqlparse.')
                       for module, _ in calls)
        assert sql.read_text(encoding='utf-8') == 'select a,\n       b\nfrom t;'
        assert text.read_text(encoding='utf-8') == original
        run(['pre-commit', 'run', '--all-files'], cwd=consumer, env=env)
        skipped = run(['pre-commit', 'run', '--files', 'notes.txt'],
                      cwd=consumer, env=env)
        assert 'Skipped' in skipped.stdout
        assert text.read_text(encoding='utf-8') == original

        cfg.write_text(config(manifest, dependency,
                              ['--in-place', '--reindent', '--keywords', 'upper'],
                              repository=repository, revision=options.revision),
                       encoding='utf-8')
        sql.write_text(original, encoding='utf-8')
        run(['pre-commit', 'run', '--all-files'], cwd=consumer, env=env, expected=1)
        assert sql.read_text(encoding='utf-8') == 'SELECT a,\n       b\nFROM t;'
        assert text.read_text(encoding='utf-8') == original
        run(['pre-commit', 'run', '--all-files'], cwd=consumer, env=env)

        # Exercise the installed Git hook itself against staged changes as well.
        sql.write_text(original, encoding='utf-8')
        run(['git', 'add', '.pre-commit-config.yaml', 'query.sql'],
            cwd=consumer, env=env)
        run([str(consumer / '.git/hooks/pre-commit')],
            cwd=consumer, env=env, expected=1)
        assert sql.read_text(encoding='utf-8') == 'SELECT a,\n       b\nFROM t;'
        run(['git', 'add', 'query.sql'], cwd=consumer, env=env)
        run([str(consumer / '.git/hooks/pre-commit')], cwd=consumer, env=env)

        executables = list((root / 'cache').glob('repo*/py_env-*/bin/fast-sqlformat'))
        assert len(executables) == 1, executables
        executable = executables[0]
        python = executable.with_name('python')
        run([str(python), '--version'], cwd=consumer, env=env)
        assert observed['python'] == str(python)
        for module, _, path in observed['calls']:
            if module == 'fast_sqlparse' or module.startswith('fast_sqlparse.'):
                assert Path(path).is_relative_to(executable.parent.parent)
        origin = run([str(python), '-c',
                      'import importlib.metadata, sys, fast_sqlparse, '
                      'fast_sqlparse.cli, sqlparse; '
                      'print(sys.executable); print(fast_sqlparse.__file__); '
                      'print(fast_sqlparse.cli.__file__); print(sqlparse.__file__); '
                      'print(importlib.metadata.distribution("fast-sqlparse")'
                      '.read_text("direct_url.json"))'],
                     cwd=consumer, env=env)
        assert str(executable.parent.parent) in origin.stdout
        if options.repository_hook:
            clone = executable.parent.parent.parent
            actual = run(['git', 'rev-parse', 'HEAD'],
                         cwd=clone, env=env).stdout.strip()
            requested = run(['git', 'rev-parse', f'{options.revision}^{{commit}}'],
                            cwd=clone, env=env).stdout.strip()
            assert actual == requested
        else:
            assert options.revision in origin.stdout
        upstream_cli = Path(origin.stdout.splitlines()[3]).parent / 'cli.py'
        assert upstream_cli.is_relative_to(executable.parent.parent)
        versions = run([str(python), '-c',
                        'from importlib.metadata import version; '
                        'print(version("fast-sqlparse")); print(version("sqlparse"))'],
                       cwd=consumer, env=env).stdout.splitlines()
        assert versions[1] == '0.6.1'
        successor = run([str(executable), '--version'], cwd=consumer, env=env)
        assert successor.stdout == versions[0] + '\n' and successor.stderr == ''

        upstream = executable.with_name('sqlformat')
        report.unlink(missing_ok=True)
        result = run([str(upstream), '--version'], cwd=consumer, env=env)
        assert result.stdout == versions[1] + '\n' and result.stderr == ''
        assert_upstream_cli(json.loads(report.read_text(encoding='utf-8')),
                            python, upstream_cli)

        # A successor executable under the upstream name must fail the origin guard.
        original_upstream = upstream.read_bytes()
        try:
            upstream.write_bytes(executable.read_bytes())
            report.unlink(missing_ok=True)
            run([str(upstream), '--version'], cwd=consumer, env=env)
            wrong = json.loads(report.read_text(encoding='utf-8'))
            try:
                assert_upstream_cli(wrong, python, upstream_cli)
            except AssertionError:
                print('Upstream CLI origin guard rejected the successor '
                      'negative control.\n')
            else:
                raise AssertionError('upstream CLI origin guard accepted successor')
        finally:
            upstream.write_bytes(original_upstream)
        source = (f'{options.source}@{options.revision}' if options.repository_hook
                  else dependency)
        print(f'Hook source: {source}\n'
              f'Installed successor executable: {executable}\n'
              'Hook execution used installed successor CLI and formatter code.\n'
              'Default and custom formatting, idempotence, selection and '
              'coexistence passed.\n')


if __name__ == '__main__':
    main()
