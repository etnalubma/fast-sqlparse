"""Verify that the formatting diagnostic measures the exec'd worker's RSS."""

import json
import subprocess
import sys

import pytest

from benchmarks import successor_formatting_scaling as scaling

pytestmark = pytest.mark.skipif(sys.platform != 'linux', reason='Linux /proc RSS')


def test_worker_reports_peak_and_compatible_output():
    owned = scaling.child('owned', 'wide', 8)
    reference = scaling.child('reference', 'wide', 8)
    assert owned['output_sha256'] == reference['output_sha256']
    for sample in (owned, reference):
        assert sample['peak_rss_kib'] >= sample['baseline_rss_kib'] > 0
        assert sample['peak_rss_kib'] >= sample['baseline_peak_rss_kib'] > 0
        assert sample['source_sha256']['formatter.py']


def test_exec_worker_peak_does_not_inherit_large_launcher_high_water():
    parent_code = '''\
import json, resource, subprocess, sys
data = bytearray(160 * 1024 * 1024)
worker = """\
import json, resource
from benchmarks.successor_formatting_scaling import child
result = child('owned', 'wide', 8)
result['ru_maxrss'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps(result))
"""
print(subprocess.check_output([sys.executable, '-c', worker], text=True), end='')
'''
    sample = json.loads(subprocess.check_output(
        [sys.executable, '-c', parent_code], text=True, timeout=60,
    ))
    # The inherited ru_maxrss includes the 160 MiB launcher allocation. VmHWM
    # records the exec'd interpreter's actual address-space high-water instead.
    assert sample['ru_maxrss'] >= 160 * 1024
    assert sample['peak_rss_kib'] < sample['ru_maxrss'] - 80 * 1024


def test_report_refuses_to_overwrite_existing_evidence(tmp_path):
    report = tmp_path / 'existing.json'
    report.write_text('keep this', encoding='utf-8')
    result = subprocess.run(
        [sys.executable, '-m', 'benchmarks.successor_formatting_scaling',
         '--output', str(report)], capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert report.read_text(encoding='utf-8') == 'keep this'
