"""Hook environment discovery supports named and absolute Python selectors."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
try:
    SPEC = importlib.util.spec_from_file_location(
        'independent_hook_probe', ROOT / 'scripts/probe_independent_hook.py'
    )
    PROBE = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(PROBE)
finally:
    sys.path.pop(0)


def test_named_python_environment(tmp_path):
    python = tmp_path / 'repo-test/py_env-python3.10/bin/python'
    python.parent.mkdir(parents=True)
    python.touch()
    assert PROBE.hook_interpreters(tmp_path) == [python]


def test_absolute_python_environment(tmp_path):
    python = tmp_path / ('repo-test/py_env-/opt/python/cpython-3.10/'
                         'bin/python/bin/python')
    python.parent.mkdir(parents=True)
    python.touch()
    assert PROBE.hook_interpreters(tmp_path) == [python]


def test_other_cache_executables_do_not_count(tmp_path):
    python = tmp_path / 'repo-test/other-environment/bin/python'
    python.parent.mkdir(parents=True)
    python.touch()
    assert PROBE.hook_interpreters(tmp_path) == []
