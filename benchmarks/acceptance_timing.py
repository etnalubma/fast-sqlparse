"""Complete public-call pyperf timings; refuses fallback or partial acceptance."""

from __future__ import annotations

from pathlib import Path

import pyperf
import sqlparse

import fast_sqlparse
from benchmarks.acceptance import (
    aggregate_ratios,
    baseline,
    provenance,
    strict_failures,
)
from benchmarks.corpus import (
    DATA,
    OPTIONS,
    REFERENCE,
    batch_ids,
    digest,
    load_case,
    load_manifest,
)

PROVENANCE_KEYS = (
    "source_revision",
    "native_source_sha256",
    "extension_sha256",
    "extension_build_profile",
    "rustc",
    "sqlparse",
    "platform",
    "python_version",
    "python_implementation",
    "python_executable",
    "cpu_model_name",
    "cpu_count",
    "hostname",
)


def preflight() -> list[str]:
    return strict_failures(baseline(batches_only=True)["batches"])


def timing_report(path: Path, *, reference: str = REFERENCE) -> dict:
    if reference not in ("0.6.0", REFERENCE):
        raise ValueError("unsupported timing reference")
    expected_reference = reference
    suite = pyperf.BenchmarkSuite.load(str(path))
    names = {
        f"{backend}_{case_id}"
        for backend in ("reference", "native")
        for case_id in batch_ids()
    }
    if set(suite.get_benchmark_names()) != names:
        raise ValueError(
            "timing suite must contain exactly 24 measurements for the 12 frozen cases"
        )
    manifest_hash = digest((DATA / "manifest.json").read_bytes())
    ratios = {}
    rows = []
    common_provenance = None
    frozen_cases = {case["id"]: case for case in load_manifest()["cases"]}
    for case_id in batch_ids():
        reference = suite.get_benchmark(f"reference_{case_id}")
        native = suite.get_benchmark(f"native_{case_id}")
        for benchmark in (reference, native):
            # Check every run; common metadata alone can conceal mixed provenance.
            for run in benchmark.get_runs():
                metadata = run.get_metadata()
                if metadata.get("unit", "second") != "second":
                    raise ValueError(
                        "acceptance ratios require timing measurements in seconds"
                    )
                if (
                    metadata.get("acceptance_manifest_sha256") != manifest_hash
                    or metadata.get("validated_native_backend") != "native"
                    or metadata.get("verified_output") != 1
                ):
                    raise ValueError(
                        "missing native/corpus validation metadata: "
                        f"{benchmark.get_name()}"
                    )
                if metadata.get("sqlparse") != expected_reference or any(
                    metadata.get(key) in (None, "", "unknown", "unavailable")
                    for key in PROVENANCE_KEYS
                ):
                    raise ValueError(
                        f"missing/incompatible provenance: {benchmark.get_name()}"
                    )
                current_provenance = {key: metadata[key] for key in PROVENANCE_KEYS}
                # Older historical suites predate these fingerprints. When
                # present, require them to agree across every measured run too.
                for key in ("wrapper_sha256", "timing_harness_sha256"):
                    if key in metadata:
                        current_provenance[key] = metadata[key]
                if common_provenance is None:
                    common_provenance = current_provenance
                elif current_provenance != common_provenance:
                    raise ValueError(
                        f"mixed measurement provenance: {benchmark.get_name()}"
                    )
                case = frozen_cases[case_id]
                if (
                    metadata.get("acceptance_case") != case_id
                    or metadata.get("input_bytes") != case["bytes"]
                    or metadata.get("script_repetitions") != case["repetitions"]
                    or metadata.get("returned_statements")
                    != case["returned_statements"]
                ):
                    raise ValueError(f"workload metadata drift: {benchmark.get_name()}")
        ratio = reference.mean() / native.mean()
        ratios[case_id] = ratio
        rows.append(
            {
                "id": case_id,
                "reference_seconds": reference.mean(),
                "native_seconds": native.mean(),
                "ratio": ratio,
            }
        )
    mean = aggregate_ratios(ratios)
    return {
        "cases": rows,
        "equally_weighted_geometric_mean": mean,
        "at_least_3x": mean >= 3,
        "provenance": common_provenance,
        "note": (
            "Inspect pyperf stats/warnings and provenance before "
            "interpreting measurements."
        ),
    }


def main() -> None:
    runner = pyperf.Runner(program_args=("-m", "benchmarks.acceptance_timing"))
    args = runner.parse_args()
    if args.track_memory or args.tracemalloc:
        runner.argparser.error(
            "acceptance timing requires seconds; measure memory separately"
        )
    # pyperf filters worker environments; preserve declared build provenance.
    args.inherit_environ = list(args.inherit_environ or []) + [
        "FAST_SQLPARSE_BUILD_PROFILE"
    ]
    if not args.worker:
        failures = preflight()
        if failures:
            raise SystemExit(
                "Native acceptance timing blocked:\n" + "\n".join(failures)
            )
    evidence = provenance()
    runner.metadata.update(
        {
            "acceptance_manifest_sha256": evidence["manifest_sha256"],
            "source_revision": evidence["source_revision"],
            "native_source_sha256": evidence["native_source_sha256"],
            "extension_sha256": evidence["extension_sha256"] or "unavailable",
            "extension_build_profile": evidence["extension_build_profile"],
            "rustc": evidence["rustc"],
            "sqlparse": sqlparse.__version__,
            "wrapper_sha256": digest(Path(fast_sqlparse.__file__).read_bytes()),
            "timing_harness_sha256": digest(Path(__file__).read_bytes()),
        }
    )
    for case in load_manifest()["cases"]:
        sql, expected = load_case(case)
        actual, backend = fast_sqlparse._split_with_backend(sql, **OPTIONS)
        if actual != expected or backend != "native":
            raise RuntimeError(
                f"worker native/output verification failed: {case['id']}"
            )
        metadata = {
            "acceptance_case": case["id"],
            "validated_native_backend": backend,
            "verified_output": 1,
            "script_repetitions": case["repetitions"],
            "input_bytes": case["bytes"],
            "returned_statements": case["returned_statements"],
        }
        for label, operation in (
            ("reference", sqlparse.split),
            ("native", fast_sqlparse.split),
        ):
            runner.bench_func(
                f"{label}_{case['id']}", operation, sql, None, False, metadata=metadata
            )


if __name__ == "__main__":
    main()
