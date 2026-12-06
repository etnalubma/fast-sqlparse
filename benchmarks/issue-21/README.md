# Issue #21 acceptance evidence

Fresh local acceptance evidence for the final milestone assessment against
sqlparse 0.6.1. See [the assessment](../../docs/milestone-1-assessment.md) for
interpretation, full environment, limitations, all 12 timing ratios and checks.

## Versioned reports

- `acceptance-0.6.1.json`: complete 30-process × 5-value pyperf suite, all 24
  reference/native measurements for the frozen 12-case workload.
- `short-latency-0.6.1.json`: six short-input dispatch profiles.
- `scaling-memory-0.6.1.json` and `upstream-pathology-0.6.1.json`: isolated
  split scaling/RSS and the upstream 5,000-tuple shape.
- `strict-release.json` and `baseline-release.json`: release native acceptance
  and diagnostic baseline reports.
- `tokenizer-0.6.1.json`: fully materialized reference/native token-list checks
  and timings for all six 1,000-repetition families, from five sequential samples.

Every file records source/workload/build identity where applicable. Acceptance
and profiling reports are machine-specific observations, not universal claims.
Verify the retained artifacts from the repository root with
`(cd benchmarks/issue-21 && sha256sum -c SHA256SUMS)`.
Regenerate raw pyperf, scaling and strict reports using the commands in the
assessment. Reproduce tokenizer measurements with:

```bash
uv run --locked --no-sync python -m benchmarks.tokenizer_samples --output benchmarks/issue-21/tokenizer-0.6.1.json
```

The historical 0.6.0 evidence remains under `benchmarks/issue-20/`; do not
overwrite it or relabel it as 0.6.1.
