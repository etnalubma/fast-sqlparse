"""Build and verify the isolated sqlparse 0.6.1 successor-test adaptation."""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tokenize
from pathlib import Path

from benchmarks.upstream import ACTIVE_PROVENANCE_SHA256

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "benchmarks/research/issue-50/sqlparse-0.6.1-09dbe1ee.tar.gz"
PROVENANCE = ROOT / "benchmarks/reference-0.6.1/upstream/provenance.json"
DESTINATION = ROOT / "benchmarks/successor-reference-0.6.1"
BASELINE_COUNT = 540
# The existing split wrapper predates source adoption and is not an upstream copy.
PRE_ADOPTION_FILES = {"python/fast_sqlparse/__init__.py"}


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _adapt_python(raw: bytes) -> bytes:
    """Rename sqlparse identifiers/module paths without reformatting source."""
    encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
    source = raw.decode(encoding)
    line_offsets = [0]
    for line in source.splitlines(keepends=True):
        line_offsets.append(line_offsets[-1] + len(line))

    replacements = []
    for item in tokenize.tokenize(io.BytesIO(raw).readline):
        if item.type == tokenize.NAME and item.string == "sqlparse":
            replacement = "fast_sqlparse"
        elif item.type == tokenize.STRING:
            try:
                value = ast.literal_eval(item.string)
            except (SyntaxError, ValueError):
                value = None
            if isinstance(value, str) and (
                value == "sqlparse" or value.startswith("sqlparse.")
            ):
                replacement = item.string.replace("sqlparse", "fast_sqlparse", 1)
            else:
                continue
        else:
            continue
        start = line_offsets[item.start[0] - 1] + item.start[1]
        end = line_offsets[item.end[0] - 1] + item.end[1]
        replacements.append((start, end, replacement))

    # Applying spans from right to left preserves every untouched source byte,
    # including whitespace after a renamed token and original line endings.
    for start, end, replacement in reversed(replacements):
        source = source[:start] + replacement + source[end:]
    return source.encode(encoding)


def _node_ids(test_root: Path) -> list[str]:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests"],
        cwd=test_root,
        text=True,
        capture_output=True,
        check=True,
    )
    return sorted(
        line.strip().split("/upstream/", 1)[-1]
        for line in result.stdout.splitlines()
        if "::" in line and not line.lstrip().startswith("<")
    )


def _stages(node_id: str, test_root: Path) -> list[str]:
    test_path, selectors = node_id.split("::", 1)
    selector = selectors.split("[", 1)[0]
    function_name = selector.rsplit("::", 1)[-1]
    file_name = test_path.rsplit("/", 1)[-1]
    if file_name == "test_dos_prevention.py" and function_name.startswith(
        "test_unterminated_quotes_format"
    ):
        return ["S7-S8"]
    file_stage = {
        "test_cli.py": "S11",
        "test_format.py": "S7-S8",
        "test_grouping.py": "S6",
        "test_parse.py": "S5-S6",
        "test_utils.py": "S2",
        "test_keywords.py": "S3",
        "test_dos_prevention.py": "S6",
    }.get(file_name)
    if file_stage:
        return [file_stage]
    source = (test_root / test_path).read_text()
    module = ast.parse(source)
    function = next(
        (
            node
            for node in ast.walk(module)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ),
        None,
    )
    if function is None:
        raise ValueError(f"no test function found for baseline node {node_id}")
    names: set[str] = set()
    attributes: set[str] = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            attributes.add(node.attr)
    if file_name in {"test_split.py", "test_tokenize.py"}:
        if "parse" in attributes or "parsestream" in attributes:
            return ["S5-S6"]
        if "split" in attributes:
            return ["split-preservation"]
        if attributes.intersection({"Token", "TokenList"}):
            return ["S2"]
        if "tokenize" in attributes:
            return ["S3"]
        raise ValueError(f"no stage applicability inferred for {node_id}")
    stages = set()
    if "format" in attributes:
        stages.add("S7-S8")
    if "parse" in attributes or "parsestream" in attributes:
        stages.add("S5-S6")
    if "split" in attributes and "parse" not in attributes:
        stages.add("split-preservation")
    if names.intersection({"Token", "TokenList", "utils"}) or attributes.intersection(
        {"Token", "TokenList", "utils"}
    ):
        stages.add("S2")
    if "lexer" in names or "Lexer" in names or "tokenize" in attributes:
        stages.add("S3")
    if function_name == "test_issue78":
        stages.add("S2")
    if not stages:
        raise ValueError(f"no stage applicability inferred for {node_id}")
    return sorted(stages)


def generate(destination: Path) -> None:
    if destination.exists():
        raise FileExistsError(
            f"refusing to overwrite existing destination: {destination}"
        )
    archive = ARCHIVE.read_bytes()
    provenance_raw = PROVENANCE.read_bytes()
    if sha256(provenance_raw) != ACTIVE_PROVENANCE_SHA256:
        raise ValueError("pinned reference provenance file has changed")
    reference = json.loads(provenance_raw)
    if sha256(archive) != reference["archive_sha256"]:
        raise ValueError("retained archive digest does not match pinned provenance")
    with tempfile.TemporaryDirectory(
        prefix="successor-s1-", dir=destination.parent
    ) as temporary:
        generated = Path(temporary) / "generated"
        generated.mkdir()
        _build_artifacts(generated, archive, reference)
        generated.rename(destination)


def _build_artifacts(
    destination: Path, archive: bytes, reference: dict[str, object]
) -> None:
    upstream_root = destination / "upstream"
    adapted_root = destination / "adapted"
    upstream_root.mkdir()
    adapted_root.mkdir()
    test_hashes = []
    try:
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
            prefix = source.getmembers()[0].name.split("/", 1)[0] + "/"
            for member in source.getmembers():
                relative = member.name.removeprefix(prefix)
                if not member.isfile() or not (
                    relative.startswith("tests/")
                    or relative in {"LICENSE", "AUTHORS"}
                    or relative.startswith("sqlparse/")
                ):
                    continue
                path = Path(relative)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError(f"unsafe archive member: {relative}")
                raw = source.extractfile(member).read()
                target = upstream_root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                if relative.startswith("tests/"):
                    adapted = adapted_root / path
                    adapted.parent.mkdir(parents=True, exist_ok=True)
                    adapted_raw = _adapt_python(raw) if path.suffix == ".py" else raw
                    adapted.write_bytes(adapted_raw)
                    test_hashes.append(
                        {
                            "path": relative,
                            "upstream_sha256": sha256(raw),
                            "adapted_sha256": sha256(adapted_raw),
                            "transform": (
                                "tokenizer-based Python namespace/module-path rewrite"
                                if path.suffix == ".py"
                                else "byte-identical fixture"
                            ),
                        }
                    )

        ids = _node_ids(upstream_root)
        if len(ids) != BASELINE_COUNT or len(set(ids)) != BASELINE_COUNT:
            raise ValueError(
                f"expected {BASELINE_COUNT} unique baseline nodes, got {len(ids)}"
            )
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
            notices = {
                name: sha256(
                    next(
                        source.extractfile(member).read()
                        for member in source.getmembers()
                        if member.name.endswith("/" + name)
                    )
                )
                for name in ("LICENSE", "AUTHORS")
            }
        ledger = {
            "schema": 1,
            "reference_version": reference["version"],
            "reference_commit": reference["commit"],
            "baseline_node_count": BASELINE_COUNT,
            "adaptation": (
                "tokenize.NAME migration plus exact sqlparse module-path string "
                "migration to fast_sqlparse; "
                "fixtures copied byte-for-byte"
            ),
            "sys_modules_alias": False,
            "upstream_notices": notices,
            "stage_note": (
                "S1 provides reconciliation only; future-stage cases are not "
                "claimed as run."
            ),
            "cases": [
                {
                    "baseline_node_id": node_id,
                    "adapted_node_id": node_id,
                    "stages": _stages(node_id, upstream_root),
                    "applicable_at_S1": False,
                    "approved_difference": None,
                    "exclusion_reason": (
                        "S1 is source/test-manifest groundwork and delivers no "
                        "runtime APIs; "
                        "retain for the indicated future stage."
                    ),
                    "upstream_mark_policy": "preserved in the adapted source",
                }
                for node_id in ids
            ],
        }
        (destination / "adaptation-ledger.json").write_text(
            json.dumps(ledger, indent=2, sort_keys=True) + "\n"
        )
        source_map = []
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
            for member in sorted(source.getmembers(), key=lambda item: item.name):
                relative = member.name.removeprefix(prefix)
                if (
                    member.isfile()
                    and relative.startswith("sqlparse/")
                    and relative.endswith(".py")
                ):
                    raw = source.extractfile(member).read()
                    source_map.append(
                        {
                            "reference_path": relative,
                            "owned_path": (
                                "python/fast_sqlparse/"
                                + relative.removeprefix("sqlparse/")
                            ),
                            "reference_sha256": sha256(raw),
                            "local_modifications": (
                                "not adopted yet; hash is immutable upstream source"
                            ),
                            "notice": (
                            "BSD-3-Clause attribution; retain copyright/"
                            "license notice in adopted file"
                            ),
                        }
                    )
        manifest = {
            "schema": 1,
            "reference_version": reference["version"],
            "reference_commit": reference["commit"],
            "archive": "../research/issue-50/sqlparse-0.6.1-09dbe1ee.tar.gz",
            "archive_sha256": reference["archive_sha256"],
            "license": "BSD-3-Clause",
            "attribution": (
                "sqlparse contributors; see the unmodified upstream LICENSE and "
                "AUTHORS "
                "in the archive"
            ),
            "runtime_owned_files": [],
            "source_mapping": source_map,
            "test_files": sorted(test_hashes, key=lambda entry: entry["path"]),
        }
        (destination / "source-adoption.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        )
    except BaseException:
        shutil.rmtree(destination)
        raise


def verify() -> None:
    ledger_path = DESTINATION / "adaptation-ledger.json"
    manifest_path = DESTINATION / "source-adoption.json"
    ledger = json.loads(ledger_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    provenance_raw = PROVENANCE.read_bytes()
    reference = json.loads(provenance_raw)
    archive = ARCHIVE.read_bytes()
    if sha256(provenance_raw) != ACTIVE_PROVENANCE_SHA256:
        raise ValueError("pinned reference provenance file has changed")
    identity = (reference["version"], reference["commit"], reference["archive_sha256"])
    manifest_identity = (
        manifest["reference_version"],
        manifest["reference_commit"],
        manifest["archive_sha256"],
    )
    ledger_identity = (
        ledger["reference_version"],
        ledger["reference_commit"],
        reference["archive_sha256"],
    )
    if identity != manifest_identity or identity != ledger_identity:
        raise ValueError(
            "source manifest or ledger does not match pinned reference identity"
        )
    if manifest["license"] != reference["license"].split(";")[0]:
        raise ValueError("source manifest license does not match pinned provenance")
    if "sqlparse contributors" not in manifest["attribution"]:
        raise ValueError("source manifest attribution is missing")
    if sha256(archive) != reference["archive_sha256"]:
        raise ValueError("retained archive digest mismatch")
    if (
        ledger["baseline_node_count"] != BASELINE_COUNT
        or len(ledger["cases"]) != BASELINE_COUNT
    ):
        raise ValueError("ledger does not reconcile all 540 baseline nodes")
    ids = [item["baseline_node_id"] for item in ledger["cases"]]
    if len(set(ids)) != BASELINE_COUNT or any(
        not item["stages"] for item in ledger["cases"]
    ):
        raise ValueError("duplicate IDs or missing stage assignment")
    if any(
        "S2+" in item["stages"]
        or any(stage.startswith("cross-surface") for stage in item["stages"])
        for item in ledger["cases"]
    ):
        raise ValueError("ledger contains an unresolved broad stage assignment")
    for case in ledger["cases"]:
        node_id = case["baseline_node_id"]
        if (
            case["adapted_node_id"] != node_id
            or case["stages"] != _stages(node_id, DESTINATION / "upstream")
            or case["applicable_at_S1"]
            or case["exclusion_reason"] == ""
        ):
            raise ValueError(
                f"ledger case does not match stage/adaptation rules: {node_id}"
            )
    if ledger["sys_modules_alias"] or any(
        item["approved_difference"] for item in ledger["cases"]
    ):
        raise ValueError("unapproved namespace alias or test difference")
    if set(ledger["upstream_notices"]) != {"LICENSE", "AUTHORS"}:
        raise ValueError("ledger must record both upstream notices")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
        members = source.getmembers()
        for name, expected in ledger["upstream_notices"].items():
            member = next(item for item in members if item.name.endswith("/" + name))
            raw = source.extractfile(member).read()
            copied_notice = (DESTINATION / "upstream" / name).read_bytes()
            if sha256(raw) != expected or copied_notice != raw:
                raise ValueError(f"upstream notice mismatch: {name}")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
        members = source.getmembers()
        expected_source_paths = {
            member.name.split("/", 1)[1]
            for member in members
            if member.isfile()
            and "/sqlparse/" in member.name
            and member.name.endswith(".py")
        }
        mapped_source_paths = {
            entry["reference_path"] for entry in manifest["source_mapping"]
        }
        if mapped_source_paths != expected_source_paths:
            raise ValueError(
                "source manifest does not map every upstream Python file exactly once"
            )
        owned = manifest["runtime_owned_files"]
        if len(owned) != len(set(owned)) or not set(owned).issubset(
            {entry["owned_path"] for entry in manifest["source_mapping"]}
        ):
            raise ValueError("invalid runtime-owned source list")
        for entry in manifest["source_mapping"]:
            expected_owned_path = "python/fast_sqlparse/" + entry[
                "reference_path"
            ].removeprefix("sqlparse/")
            if entry["owned_path"] != expected_owned_path:
                raise ValueError(f"incorrect owned path for {entry['reference_path']}")
            member = next(
                item
                for item in members
                if item.name.endswith("/" + entry["reference_path"])
            )
            raw = source.extractfile(member).read()
            copied = (DESTINATION / "upstream" / entry["reference_path"]).read_bytes()
            if sha256(raw) != entry["reference_sha256"] or copied != raw:
                raise ValueError(f"source hash mismatch: {entry['reference_path']}")
            if entry["owned_path"] in owned:
                owned_path = ROOT / entry["owned_path"]
                if sha256(owned_path.read_bytes()) != entry.get("owned_sha256"):
                    raise ValueError(f"owned source hash mismatch: {owned_path}")
                if "not adopted yet" in entry["local_modifications"]:
                    raise ValueError(
                        f"owned source lacks adoption record: {owned_path}"
                    )
            elif "owned_sha256" in entry or (
                entry["owned_path"] not in PRE_ADOPTION_FILES
                and (ROOT / entry["owned_path"]).is_file()
            ):
                raise ValueError(f"unlisted owned source: {entry['owned_path']}")
        expected_test_paths = {
            member.name.split("/", 1)[1]
            for member in members
            if member.isfile() and "/tests/" in member.name
        }
        mapped_test_paths = {entry["path"] for entry in manifest["test_files"]}
        if mapped_test_paths != expected_test_paths:
            raise ValueError(
                "adaptation manifest does not cover every upstream test/fixture file"
            )
        archive_tests = {
            member.name.split("/", 1)[1]: source.extractfile(member).read()
            for member in members
            if member.isfile() and "/tests/" in member.name
        }
    for entry in manifest["test_files"]:
        original = (DESTINATION / "upstream" / entry["path"]).read_bytes()
        adapted = (DESTINATION / "adapted" / entry["path"]).read_bytes()
        if original != archive_tests[entry["path"]]:
            raise ValueError(f"upstream test differs from archive: {entry['path']}")
        expected = (
            _adapt_python(original) if entry["path"].endswith(".py") else original
        )
        if sha256(original) != entry["upstream_sha256"] or adapted != expected:
            raise ValueError(f"adaptation drift: {entry['path']}")
        if sha256(adapted) != entry["adapted_sha256"]:
            raise ValueError(f"adapted-file hash mismatch: {entry['path']}")
    with tempfile.TemporaryDirectory() as temporary:
        copy = Path(temporary) / "upstream"
        shutil.copytree(DESTINATION / "upstream", copy)
        actual = _node_ids(copy)
    if actual != sorted(ids):
        raise ValueError("baseline node IDs differ from the checked-in ledger")
    print(
        f"verified archive, {len(manifest['source_mapping'])} source mappings, "
        f"{len(ids)} baseline IDs"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "check"))
    parser.add_argument("--destination", type=Path, default=DESTINATION)
    args = parser.parse_args()
    if args.command == "generate":
        generate(args.destination)
    else:
        verify()


if __name__ == "__main__":
    main()
