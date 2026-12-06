# Sanitized evidence-capture test fixture

`acceptance-timings-sanitized.json` is a separately named derivative of a
historical reduced-sampling timing report. Private absolute workstation and
temporary locations are replaced with logical `/path/to/` aliases. Numerical
samples, workload definitions and protocol metadata are preserved. This fixture
tests capture/aggregation plumbing; it is not byte-identical original evidence,
a rerun, or a new performance acceptance result.

Authorized maintainers retain original bytes, the original SHA-256, the derivative
SHA-256 and the exact transformation in the private publication manifest. Public
readers cannot independently retrieve the original report from this repository.
