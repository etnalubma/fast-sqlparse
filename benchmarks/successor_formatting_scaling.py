"""Paired formatting timing and per-exec Linux peak-RSS diagnostics."""

import argparse
import hashlib
import importlib
import json
import platform
import statistics
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

CASES = [('wide', 80), ('wide', 250), ('deep', 12), ('deep', 40), ('multi', 20)]


def workload(name, size):
    if name == 'wide':
        columns = ', '.join(f'c{i}+{i} AS v{i}' for i in range(size))
        return 'SELECT ' + columns + ' FROM t'
    if name == 'deep':
        return 'SELECT ' + '(' * size + '1' + ')' * size + ' FROM t'
    return ' '.join(f'SELECT a, b FROM t WHERE id={i};' for i in range(size))


def memory_status():
    """Read Linux's per-address-space peak and current RSS in KiB.

    Unlike getrusage's ru_maxrss, VmHWM resets on exec rather than retaining
    the launcher's high-water mark. Both figures include interpreter/imports.
    """
    fields = {}
    for line in Path('/proc/self/status').read_text(encoding='ascii').splitlines():
        key, _, value = line.partition(':')
        if key in ('VmHWM', 'VmRSS'):
            number, unit = value.split()
            if unit != 'kB':
                raise ValueError(f'unexpected /proc/self/status unit: {line}')
            fields[key] = int(number)
    if set(fields) != {'VmHWM', 'VmRSS'}:
        raise RuntimeError('Linux /proc/self/status lacks VmHWM or VmRSS')
    return fields


def source_hashes(module):
    root = Path(module.__file__).resolve().parent
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob('*.py'))}


def child(route, name, size):
    module_name = 'fast_sqlparse' if route == 'owned' else 'sqlparse'
    module = importlib.import_module(module_name)
    text = workload(name, size)
    options = {'reindent': True, 'keyword_case': 'upper'}
    module.format('select 1', **options)
    baseline = memory_status()
    start = time.perf_counter()
    output = module.format(text, **options)
    elapsed = time.perf_counter() - start
    peak = memory_status()
    return {
        'seconds': elapsed,
        'baseline_rss_kib': baseline['VmRSS'],
        'baseline_peak_rss_kib': baseline['VmHWM'],
        'peak_rss_kib': peak['VmHWM'],
        'output_sha256': hashlib.sha256(output.encode()).hexdigest(),
        'module_origin': module.__file__,
        'distribution_version': version('fast-sqlparse' if route == 'owned'
                                        else 'sqlparse'),
        'source_sha256': source_hashes(module),
    }


def collect():
    results = []
    for name, size in CASES:
        samples = {'owned': [], 'reference': []}
        for _ in range(3):
            for route in samples:
                cmd = [sys.executable, '-m', 'benchmarks.successor_formatting_scaling',
                       '--worker', route, name, str(size)]
                output = subprocess.check_output(cmd, text=True, timeout=120)
                samples[route].append(json.loads(output))
        hashes = {sample['output_sha256'] for runs in samples.values()
                  for sample in runs}
        if len(hashes) != 1:
            raise RuntimeError(f'output mismatch: {name} {size}')
        results.append({
            'case': name, 'size': size,
            'input_bytes': len(workload(name, size).encode()),
            'input_sha256': hashlib.sha256(workload(name, size).encode()).hexdigest(),
            'median_seconds': {route: statistics.median(s['seconds'] for s in runs)
                               for route, runs in samples.items()},
            'median_peak_rss_kib': {
                route: statistics.median(s['peak_rss_kib'] for s in runs)
                for route, runs in samples.items()
            },
            'samples': samples,
        })
    return {
        'schema': 2,
        'python': sys.version,
        'platform': platform.platform(),
        'interpreter': sys.executable,
        'harness_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'note': ('Three fresh execs per route; Linux VmHWM includes interpreter, '
                 'imports and warmup; it is not incremental allocation.'),
        'cases': results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', nargs=3, metavar=('ROUTE', 'CASE', 'SIZE'))
    parser.add_argument('--output', type=Path, help='write report to a new path')
    args = parser.parse_args()
    if args.worker:
        route, name, size = args.worker
        if route not in ('owned', 'reference') or name not in ('wide', 'deep', 'multi'):
            parser.error('invalid worker route or case')
        print(json.dumps(child(route, name, int(size))))
        return
    if args.output and args.output.exists():
        parser.error(f'output already exists: {args.output}')
    report = json.dumps(collect(), indent=2) + '\n'
    if args.output:
        with args.output.open('x', encoding='utf-8') as stream:
            stream.write(report)
    else:
        print(report, end='')


if __name__ == '__main__':
    main()
