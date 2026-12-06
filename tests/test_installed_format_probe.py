"""Negative controls for installed formatter artifact/origin receipts."""

import importlib.util
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'format_probe', ROOT / 'scripts/probe_native_formatting.py'
)
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


@pytest.fixture
def installed(tmp_path, monkeypatch):
    prefix = tmp_path / 'environment'
    package_path = prefix / 'lib/fast_sqlparse'
    package_path.mkdir(parents=True)
    files = {'__init__.py': b'installed = True\n', 'py.typed': b'',
             '_native.fake.so': b'native artifact bytes'}
    wheel = tmp_path / 'artifact.whl'
    with zipfile.ZipFile(wheel, 'w') as archive:
        for name, content in files.items():
            (package_path / name).write_bytes(content)
            archive.writestr(f'fast_sqlparse/{name}', content)
    package = SimpleNamespace(
        __file__=str(package_path / '__init__.py'),
        _native=SimpleNamespace(__file__=str(package_path / '_native.fake.so')),
    )
    monkeypatch.setattr(sys, 'prefix', str(prefix))
    return package, wheel, package_path


def test_installed_bytes_match_the_audited_wheel(installed):
    package, wheel, _ = installed
    files = PROBE.verify_wheel(package, wheel)
    assert set(files) == {'fast_sqlparse/__init__.py', 'fast_sqlparse/py.typed',
                          'fast_sqlparse/_native.fake.so'}


@pytest.mark.parametrize('name', ['__init__.py', '_native.fake.so'])
def test_modified_installed_bytes_are_rejected(installed, name):
    package, wheel, package_path = installed
    (package_path / name).write_bytes(b'changed installed content')
    with pytest.raises(AssertionError, match=name):
        PROBE.verify_wheel(package, wheel)


def test_extension_from_another_package_directory_is_rejected(installed, tmp_path):
    package, wheel, _ = installed
    package._native.__file__ = str(tmp_path / 'environment/other/_native.fake.so')
    with pytest.raises(AssertionError):
        PROBE.verify_wheel(package, wheel)


def test_editable_checkout_cannot_count_as_installed(installed, monkeypatch, tmp_path):
    package, wheel, _ = installed
    monkeypatch.setattr(sys, 'prefix', str(tmp_path / 'another-environment'))
    with pytest.raises(AssertionError):
        PROBE.verify_wheel(package, wheel)


def test_cli_receipt_guard_is_valid_python():
    compile(PROBE.CLI_GUARD, 'native-format-sitecustomize.py', 'exec')


def test_public_probe_rejects_disabled_native_formatter():
    package = SimpleNamespace(
        _NATIVE_FORMAT_ENABLED=False,
        _native=SimpleNamespace(format_simple_select=lambda text: (None, None)),
    )
    with pytest.raises(AssertionError):
        PROBE.check_public(package)


def test_public_probe_rejects_missing_native_binding_activation():
    native = SimpleNamespace(format_simple_select=lambda text: (None, None))
    package = SimpleNamespace(
        _NATIVE_FORMAT_ENABLED=True,
        _native=native,
        format=lambda text, **options: PROBE.EXPECTED,
        _format_route=lambda text, **options: {'backend': 'native'},
    )
    with pytest.raises(AssertionError, match='Public formatting must activate'):
        PROBE.check_public(package)
