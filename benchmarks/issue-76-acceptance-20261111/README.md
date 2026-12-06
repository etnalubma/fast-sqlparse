# Milestone 2 accepted split timing evidence

`acceptance-timings-reduced.json` is the unmodified pyperf file from the
2026-11-11 full 12-batch public-call timing run. Its SHA-256 is
`dab0df50764c2f315a6a7d45021111b3fee18d664cbf764cd90ae3ee41e55b2f`.
The maintainer accepted this reduced-sampling run as satisfying the numeric
performance criterion, with pyperf's instability warnings preserved. The two
incomplete higher-sampling attempts are not included in this file.

From the repository root, with the locked development environment prepared:

```bash
.venv/bin/python -m benchmarks.acceptance aggregate benchmarks/issue-76-acceptance-20261111/acceptance-timings-reduced.json
.venv/bin/python -m pyperf stats benchmarks/issue-76-acceptance-20261111/acceptance-timings-reduced.json
```

See [BENCHMARKS.md](../../BENCHMARKS.md#milestone-2-final-release-split-measurement--2026-11-11)
for the original command, environment, all 12 ratios, warnings and limitations.
