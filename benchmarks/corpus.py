"""Frozen M1 workload v1. Changing a template invalidates acceptance comparability."""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import sqlparse

DATA = Path(__file__).with_name("acceptance-data")
REFERENCE = "0.6.1"
FROZEN_REFERENCE = "0.6.0"
UPSTREAM_COMMIT = "2f40da99b50d81135aecf96f6b08fcfa338a96de"
# Independently pin the v1 manifest so changing its metadata/hashes is also drift.
MANIFEST_SHA256 = "5dd825d544407a32d242381162471530cdadc236ee1b378bc997b409bee5534a"
REPETITIONS = (1_000, 10_000)
OPTIONS = {"encoding": None, "strip_semicolon": False}
FAMILIES = {
    "simple": "SELECT {index} AS value, 'text;{index}' AS label FROM table_{index};",
    "join": (
        "SELECT a.id, b.value FROM table_a_{index} a "
        "JOIN table_b_{index} b ON a.id = b.id WHERE a.id > 0;"
    ),
    "subquery": (
        "SELECT id FROM table_{index} WHERE id IN "
        "(SELECT parent_id FROM child_{index} WHERE value > "
        "(SELECT AVG(value) FROM detail_{index}));"
    ),
    "comments": (
        "SELECT {index} /* batch comment; */ AS value, '-- text' AS label; "
        "-- attached;\n"
        "/* next statement; */ SELECT {index} AS next_value;\n"
        "-- between repetitions;\n"
    ),
    "unicode": "SELECT {index} AS café, '値;{index}' AS label FROM table_{index};",
    "procedural": (
        "CREATE PROCEDURE p_{index} AS\n"
        "DECLARE x INT;\n"
        "BEGIN\n"
        "  SET x = {index}; -- initialization;\n"
        "  BEGIN\n"
        "    IF x > 0 THEN\n"
        "      SELECT CASE WHEN x = 1 THEN 'one;value' ELSE 'other;value' END;\n"
        "    ELSE\n"
        "      SELECT 'zero;value';\n"
        "    END IF;\n"
        "    CASE x WHEN 1 THEN SELECT 'one;'; ELSE SELECT 'many;'; END CASE;\n"
        "    FOR item IN items LOOP\n"
        "      SELECT 'loop;value'; /* internal; */\n"
        "    END LOOP;\n"
        "  END;\n"
        "END;\n"
        "SELECT {index} AS after_routine;"
    ),
}


def require_reference() -> None:
    if sqlparse.__version__ != REFERENCE:
        raise RuntimeError(f"requires sqlparse {REFERENCE}, got {sqlparse.__version__}")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def make_batch(family: str, repetitions: int) -> str:
    return "\n".join(
        FAMILIES[family].format(index=index % 17 if family == "simple" else index)
        for index in range(repetitions)
    )


def batch_ids() -> list[str]:
    return [f"{family}_{count}" for family in FAMILIES for count in REPETITIONS]


def freeze(destination: Path = DATA) -> None:
    """Initial freeze only: refuse to replace an existing manifest or outputs."""
    if sqlparse.__version__ != FROZEN_REFERENCE:
        raise RuntimeError(f"v1 freeze requires sqlparse {FROZEN_REFERENCE}")
    if destination.exists():
        raise FileExistsError(f"freeze destination already exists: {destination}")
    destination.mkdir(parents=True)
    manifest = {
        "schema": 1,
        "reference": FROZEN_REFERENCE,
        "upstream_commit": UPSTREAM_COMMIT,
        "options": OPTIONS,
        "generation": {
            "separator": "\n",
            "index": "range(repetitions); simple uses index % 17, all others use index",
            "encoding": "UTF-8, no BOM, no newline translation",
            "templates": FAMILIES,
        },
        "cases": [],
    }
    for family in FAMILIES:
        for count in REPETITIONS:
            case_id = f"{family}_{count}"
            sql = make_batch(family, count)
            outputs = sqlparse.split(sql, **OPTIONS)
            raw = json_bytes(outputs)
            filename = f"{case_id}.json.gz"
            (destination / filename).write_bytes(gzip.compress(raw, mtime=0))
            manifest["cases"].append(
                {
                    "id": case_id,
                    "family": family,
                    "repetitions": count,
                    "bytes": len(sql.encode("utf-8")),
                    "input_sha256": digest(sql.encode("utf-8")),
                    "semicolon_characters": sql.count(";"),
                    "returned_statements": len(outputs),
                    "outputs": filename,
                    "outputs_sha256": digest(raw),
                }
            )
    (destination / "manifest.json").write_bytes(json_bytes(manifest))


def load_manifest(directory: Path = DATA) -> dict:
    raw = (directory / "manifest.json").read_bytes()
    if digest(raw) != MANIFEST_SHA256:
        raise ValueError("frozen manifest drift")
    manifest = json.loads(raw)
    if (
        manifest["schema"] != 1
        or manifest["reference"] != FROZEN_REFERENCE
        or manifest["upstream_commit"] != UPSTREAM_COMMIT
        or manifest["options"] != OPTIONS
        or manifest["generation"]["templates"] != FAMILIES
        or [case["id"] for case in manifest["cases"]] != batch_ids()
    ):
        raise ValueError("frozen corpus definition drift")
    return manifest


def load_case(case: dict, directory: Path = DATA) -> tuple[str, list[str]]:
    sql = make_batch(case["family"], case["repetitions"])
    encoded = sql.encode("utf-8")
    raw = gzip.decompress((directory / case["outputs"]).read_bytes())
    outputs = json.loads(raw)
    if (
        digest(encoded) != case["input_sha256"]
        or len(encoded) != case["bytes"]
        or sql.count(";") != case["semicolon_characters"]
        or digest(raw) != case["outputs_sha256"]
        or len(outputs) != case["returned_statements"]
    ):
        raise ValueError(f"frozen artifact drift: {case['id']}")
    return sql, outputs
