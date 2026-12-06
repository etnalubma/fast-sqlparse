"""Ensure benchmark provenance exceptions do not mask unrelated findings."""

import base64
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

GITLEAKS = shutil.which("gitleaks")
CONFIG = Path(__file__).resolve().parents[1] / ".gitleaks.toml"
DIGESTS = {
    "filters/": "57f03e0a745c4a5233c92c2598cf10675dfa28d0a11ee9d71bb33ff216c1475d",
    "": "83d8b064c2c66e84ae4505077d52d275d0b976fe373e4c493aee3eb6484cb34a",
}


@pytest.mark.skipif(GITLEAKS is None, reason="Gitleaks is not installed")
@pytest.mark.parametrize("report_names,entries", [
    (
        (
            "issue-17-scaling-memory.json", "issue-17-upstream-pathology.json",
            "issue-20/scaling-memory.json", "issue-21/scaling-memory-0.6.1.json",
            "issue-21/upstream-pathology-0.6.1.json", "issue-29/scaling-memory.json",
            "issue-29/upstream-pathology-release.json",
        ),
        {
            f"{prefix}token_sha256": DIGESTS[""]
            for prefix in ("", "native_", "reference_")
        },
    ),
    (
        (
            "issue-52-formatting-linux.json",
            "issue-52-formatting-single-statement-linux.json",
        ),
        {
            "filters/tokens.py":
                "099c03c0ccf339dab4aaf4d120889cef0e7d839e108701603363a9f7ddf666f9",
            "tokens.py": DIGESTS[""],
        },
    ),
])
def test_historical_hash_exceptions_allow_staged_merges(
    tmp_path, report_names, entries,
):
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
    reports = tmp_path / "benchmarks"

    def write_report(name, values):
        path = reports / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(values, indent=2), encoding="utf-8")
        return path

    def scan():
        subprocess.run(["git", "add", "--all"], cwd=tmp_path, check=True)
        result = subprocess.run(
            [
                GITLEAKS, "protect", "--staged", "--config", str(CONFIG),
                "--redact", "--no-banner", "--report-format", "json",
                "--report-path", "-",
            ],
            cwd=tmp_path, capture_output=True, text=True, check=False,
        )
        assert result.returncode in (0, 1), result.stderr
        return json.loads(result.stdout or "[]")

    for name in report_names:
        write_report(name, entries)
    assert scan() == []

    field = next(iter(entries))
    synthetic = hashlib.sha256(
        b"synthetic historical benchmark credential control"
    ).hexdigest()
    bad_value = synthetic if field.endswith(".py") else "g" + synthetic[1:]
    controls = (
        ({field: bad_value}, "generic-api-key"),
        ({"api_key": DIGESTS[""]}, "generic-api-key"),
        ({"aws_access_key_id": "AKIA" + base64.b32encode(
            hashlib.sha256(b"synthetic historical benchmark aws control").digest()
        ).decode()[:16]}, "aws-access-token"),
    )
    for values, rule in controls:
        write_report(report_names[0], values)
        assert any(item["RuleID"] == rule for item in scan())

    write_report(report_names[0], entries)
    for name in (
        "unrelated.json", "issue-20/scaling-memory.json.txt",
        "other/issue-52-formatting-linux.json",
    ):
        report = write_report(name, entries)
        assert any(item["RuleID"] == "generic-api-key" for item in scan())
        report.unlink()


@pytest.mark.skipif(GITLEAKS is None, reason="Gitleaks is not installed")
def test_s8_hash_exception_allows_staged_merges_but_detects_secrets(tmp_path):
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
    reports = tmp_path / "benchmarks"
    reports.mkdir()
    report = reports / "issue-69-s8-formatting-rss-20261109.json"
    known_hashes = {
        "owned": {
            "filters/tokens.py": DIGESTS["filters/"],
            "tokens.py": DIGESTS[""],
        },
        "reference": {
            "filters/tokens.py":
                "099c03c0ccf339dab4aaf4d120889cef0e7d839e108701603363a9f7ddf666f9",
        },
    }

    def scan():
        subprocess.run(["git", "add", "--all"], cwd=tmp_path, check=True)
        result = subprocess.run(
            [
                GITLEAKS, "protect", "--staged", "--config", str(CONFIG),
                "--redact", "--no-banner", "--report-format", "json",
                "--report-path", "-",
            ],
            cwd=tmp_path, capture_output=True, text=True, check=False,
        )
        assert result.returncode in (0, 1), result.stderr
        return json.loads(result.stdout or "[]")

    report.write_text(json.dumps(known_hashes, indent=2), encoding="utf-8")
    assert scan() == []

    synthetic = hashlib.sha256(b"synthetic s8 credential control").hexdigest()
    controls = (
        ({"tokens.py": synthetic}, "generic-api-key"),
        ({"api_key": DIGESTS[""]}, "generic-api-key"),
        ({"aws_access_key_id": "AKIA" + base64.b32encode(
            hashlib.sha256(b"synthetic s8 aws credential control").digest()
        ).decode()[:16]}, "aws-access-token"),
    )
    for entries, rule in controls:
        report.write_text(json.dumps(entries, indent=2), encoding="utf-8")
        assert any(item["RuleID"] == rule for item in scan())

    report.unlink()
    (reports / "unrelated.json").write_text(
        json.dumps(known_hashes, indent=2), encoding="utf-8",
    )
    assert any(item["RuleID"] == "generic-api-key" for item in scan())


@pytest.mark.skipif(GITLEAKS is None, reason="Gitleaks is not installed")
def test_benchmark_source_hash_exceptions_are_narrow(tmp_path):
    reports = tmp_path / "benchmarks"
    reports.mkdir()
    allowed = reports / "issue-77-owned-bridge-20261113.json"

    def scan():
        result = subprocess.run(
            [
                GITLEAKS,
                "dir",
                "--config",
                str(CONFIG),
                "--redact",
                "--no-banner",
                "--report-format",
                "json",
                "--report-path",
                "-",
                ".",
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode in (0, 1), result.stderr
        return json.loads(result.stdout or "[]")

    entries = {
        f"python/fast_sqlparse/{part}tokens.py": digest
        for part, digest in DIGESTS.items()
    }
    report_names = (
        "issue-77-owned-bridge-20261113.json",
        "issue-77-owned-bridge-repeat-20261113.json",
        "issue-77-owned-bridge-rerun-20261114.json",
        "issue-77-owned-profile-20261113.json",
    )
    m3a_report_names = tuple(
        f"m3-a-token-delivery-run{number}-20261117.json"
        for number in range(1, 9)
    )
    allowed_report_names = (*report_names, *m3a_report_names)
    for name in allowed_report_names:
        (reports / name).write_text(json.dumps(entries, indent=2), encoding="utf-8")
    assert scan() == []

    synthetic = hashlib.sha256(b"synthetic issue77 credential control").hexdigest()
    m3a_report = reports / m3a_report_names[0]
    entries["python/fast_sqlparse/tokens.py"] = synthetic
    m3a_report.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    findings = scan()
    assert any(
        item["RuleID"] == "generic-api-key"
        and item["File"] == f"benchmarks/{m3a_report_names[0]}"
        for item in findings
    )

    entries["python/fast_sqlparse/tokens.py"] = synthetic
    allowed.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    findings = scan()
    assert any(item["RuleID"] == "generic-api-key" for item in findings)

    entries["python/fast_sqlparse/tokens.py"] = DIGESTS[""]
    m3a_report.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    entries["aws_access_key_id"] = (
        "AKIA"
        + base64.b32encode(
            hashlib.sha256(b"synthetic aws credential control").digest()
        ).decode()[:16]
    )
    allowed.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    findings = scan()
    assert any(item["RuleID"] == "aws-access-token" for item in findings), [
        item["RuleID"] for item in findings
    ]

    for name in allowed_report_names:
        (reports / name).unlink()
    other = reports / "unrelated.json"
    other.write_text(
        json.dumps({"python/fast_sqlparse/tokens.py": DIGESTS[""]}),
        encoding="utf-8",
    )
    findings = scan()
    assert any(item["RuleID"] == "generic-api-key" for item in findings)


@pytest.mark.skipif(GITLEAKS is None, reason="Gitleaks is not installed")
def test_m3d_source_hash_exception_is_report_and_digest_scoped(tmp_path):
    reports = tmp_path / "benchmarks"
    reports.mkdir()
    report = reports / "m3-d-owned-acceptance-20261117.json"
    entries = {
        f"{part}tokens.py": digest
        for part, digest in {
            "filters/": DIGESTS["filters/"],
            "": DIGESTS[""],
        }.items()
    }
    memory_report = reports / "m3-d-parsing-memory-20261117.json"

    def scan():
        result = subprocess.run(
            [
                GITLEAKS,
                "dir",
                "--config",
                str(CONFIG),
                "--redact",
                "--no-banner",
                "--report-format",
                "json",
                "--report-path",
                "-",
                ".",
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode in (0, 1), result.stderr
        return json.loads(result.stdout or "[]")

    report.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    assert scan() == []
    memory_report.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    assert scan() == []
    memory_report.unlink()

    entries["tokens.py"] = hashlib.sha256(
        b"synthetic credential control"
    ).hexdigest()
    report.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    assert any(item["RuleID"] == "generic-api-key" for item in scan())

    report.unlink()
    unrelated = reports / "unrelated.json"
    unrelated.write_text(json.dumps(entries), encoding="utf-8")
    assert any(item["RuleID"] == "generic-api-key" for item in scan())


@pytest.mark.skipif(GITLEAKS is None, reason="Gitleaks is not installed")
def test_m3_retained_evidence_exceptions_preserve_secret_detection(tmp_path):
    entries = {
        f"{prefix}{part}tokens.py": digest
        for prefix in ("", "python/fast_sqlparse/")
        for part, digest in DIGESTS.items()
    }
    entries.update({
        "benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py":
            "d4a04a3287fd37fb4c4333d6f30a0bd20bc57fc7f2cad966aeea79deb91b0bde",
        "tests/test_m3a_token_delivery.py":
            "6a245570a988204c2696c782990c27e243594370b3fcdf85b3d3b16eb5f23f10",
    })
    for prefix in (
        "source/", "final-source/", "format-v2-run1/source/",
        "format-v2-run2/source/", "kernel-run1/source/", "kernel-run2/source/",
    ):
        entries.update({
            f"{prefix}python/fast_sqlparse/{part}tokens.py.txt": digest
            for part, digest in DIGESTS.items()
        })

    def write_report(name, values):
        path = tmp_path / "benchmarks" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(values, indent=2), encoding="utf-8")
        return f"benchmarks/{name}"

    def scan():
        result = subprocess.run(
            [
                GITLEAKS, "dir", "--config", str(CONFIG), "--redact",
                "--no-banner", "--report-format", "json", "--report-path", "-", ".",
            ],
            cwd=tmp_path, capture_output=True, text=True, check=False,
        )
        assert result.returncode in (0, 1), result.stderr
        return json.loads(result.stdout or "[]")

    for directory in (
        "m3-a-installed-20261117", "m3-a-installed-20261117-final",
        "m3-controlled-20261118", "m3-followthrough-20261117",
    ):
        write_report(f"{directory}/provenance.json", entries)
    write_report("m3-controlled-20261118/reference.json", {
        "filters/tokens.py":
            "099c03c0ccf339dab4aaf4d120889cef0e7d839e108701603363a9f7ddf666f9",
    })
    assert scan() == []

    synthetic = hashlib.sha256(b"synthetic m3 evidence credential control").hexdigest()
    expected = {
        ("generic-api-key", write_report("m3-controlled-20261118/changed.json", {
            "python/fast_sqlparse/tokens.py": synthetic,
        })),
        ("generic-api-key", write_report("m3-controlled-20261118/field.json", {
            "api_key": DIGESTS[""],
        })),
    }
    for path in (
        "unrelated.json", "m3-controlled-20261119/report.json",
        "other/m3-controlled-20261118/report.json",
        "m3-controlled-20261118/report.json.txt",
    ):
        expected.add(("generic-api-key", write_report(path, {
            "python/fast_sqlparse/tokens.py": DIGESTS[""],
        })))
    expected.add(("aws-access-token", write_report("m3-controlled-20261118/aws.json", {
        "tokens.py": DIGESTS[""],
        "aws_access_key_id": "AKIA" + base64.b32encode(
            hashlib.sha256(b"synthetic m3 aws credential control").digest()
        ).decode()[:16],
    })))
    findings = {(item["RuleID"], item["File"]) for item in scan()}
    assert expected <= findings
