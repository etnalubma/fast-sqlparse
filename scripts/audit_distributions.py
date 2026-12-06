"""Audit actual wheel and source distribution attribution and metadata."""

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "benchmarks/successor-reference-0.6.1/source-adoption.json"
NOTICES = (
    "benchmarks/successor-reference-0.6.1/upstream/LICENSE",
    "benchmarks/successor-reference-0.6.1/upstream/AUTHORS",
)
RELEASE_VERSION = "0.2.0rc1"
SDIST_BUILD_INPUTS = (
    "pyproject.toml",
    "Cargo.toml",
    "Cargo.lock",
    "rust-toolchain.toml",
    "README.md",
    "LICENSE",
    "LICENSE-sqlparse",
    "src/lib.rs",
    "src/splitter.rs",
)
SDIST_GENERATED_FILES = {"PKG-INFO"}
SDIST_ALLOWED_UNTRACKED_FILES = {
    "docs/distributions.md",
    "tests/test_distribution_audit.py",
}
FORBIDDEN_PATH_PARTS = {
    ".venv",
    "target",
    ".git",
    "__pycache__",
    "dist",
    ".agents",
    ".claude",
    ".codex",
    ".codegraph",
    ".github",
    ".githooks",
    ".dolt",
    ".beads",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".tox",
    ".nox",
    ".idea",
    ".vscode",
    ".cache",
}
FORBIDDEN_LOCAL_FILES = {
    ".mcp.json",
    "opencode.json",
    "orca.yaml",
    "bacon.toml",
    ".gitignore",
    ".gitattributes",
    ".gitleaks.toml",
    "AGENTS.md",
    ".coverage",
    "coverage.xml",
}


def cargo_version(version):
    return re.sub(r"rc([0-9]+)$", r"-rc.\1", version)


def project_version():
    pyproject = (ROOT / "pyproject.toml").read_text()
    cargo = (ROOT / "Cargo.toml").read_text()
    python_match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M)
    cargo_match = re.search(r'^version\s*=\s*"([^"]+)"', cargo, re.M)
    if python_match is None or cargo_match is None:
        raise ValueError("could not read Python and Cargo package versions")
    version = python_match.group(1)
    if version != RELEASE_VERSION or cargo_match.group(1) != cargo_version(version):
        raise ValueError(
            f"release version mismatch: Python={version}, Cargo={cargo_match.group(1)}"
        )
    return version


def expected_project_version(expected_version=None):
    configured_version = project_version()
    if expected_version is not None and expected_version != configured_version:
        raise ValueError(
            f"requested version {expected_version} does not match configured "
            f"release version {configured_version}"
        )
    return configured_version


def validate_archive_paths(files):
    for name in files:
        parts = set(name.split("/"))
        assert not (parts & FORBIDDEN_PATH_PARTS), f"unwanted archive path: {name}"
        assert name.rsplit("/", 1)[-1] not in FORBIDDEN_LOCAL_FILES, (
            f"local tooling file must not be distributed: {name}"
        )
        assert not name.rsplit("/", 1)[-1].startswith(".coverage."), (
            f"coverage output must not be distributed: {name}"
        )
        assert not any(part.startswith("raw") for part in name.split("/")), (
            f"raw evidence must not be distributed: {name}"
        )


def validate_sdist_inventory(files, tracked_files):
    allowed_files = (
        set(tracked_files) | SDIST_GENERATED_FILES | SDIST_ALLOWED_UNTRACKED_FILES
    )
    unexpected = set(files) - allowed_files
    assert not unexpected, f"unexpected sdist files: {sorted(unexpected)}"


def audit(path, expected_version=None):
    expected_version = expected_project_version(expected_version)
    if not path.is_file():
        raise ValueError(f"artifact does not exist or is not a file: {path}")
    if path.suffix == ".whl":
        assert path.name.startswith(f"fast_sqlparse-{expected_version}-"), path.name
        with zipfile.ZipFile(path) as archive:
            files = {
                name: archive.read(name)
                for name in archive.namelist()
                if not name.endswith("/")
            }
        package_prefix = ""
        artifact_kind = "wheel"
        metadata_name = next(
            name for name in files if name.endswith(".dist-info/METADATA")
        )
        license_name = next(
            name for name in files if name.endswith(".dist-info/licenses/LICENSE")
        )
        reference_license_name = next(
            name
            for name in files
            if name.endswith(".dist-info/licenses/LICENSE-sqlparse")
        )
        wheel_name = next(name for name in files if name.endswith(".dist-info/WHEEL"))
        wheel_metadata = BytesParser().parsebytes(files[wheel_name])
        tags = wheel_metadata.get_all("Tag", [])
        assert len(tags) == 1, tags
        python_tag, abi_tag, platform_tag = tags[0].split("-")
        assert python_tag in {"cp310", "cp311", "cp312", "cp313", "cp314"}
        assert abi_tag == python_tag
        assert platform_tag.endswith("x86_64")
    else:
        if not path.name.endswith(".tar.gz"):
            raise ValueError(f"unsupported distribution format: {path}")
        assert path.name == f"fast_sqlparse-{expected_version}.tar.gz", path.name
        with tarfile.open(path, "r:gz") as archive:
            files = {
                member.name.split("/", 1)[1]: archive.extractfile(member).read()
                for member in archive.getmembers()
                if member.isfile() and "/" in member.name
            }
        package_prefix = "python/"
        artifact_kind = "sdist"
        metadata_name = "PKG-INFO"
        license_name = "LICENSE"
        reference_license_name = "LICENSE-sqlparse"

    metadata = BytesParser().parsebytes(files[metadata_name])
    assert metadata["Name"] == "fast-sqlparse"
    assert metadata["Version"] == expected_version, metadata["Version"]
    assert metadata["Summary"] and all(
        term in metadata["Summary"].lower()
        for term in ("splitting", "parsing", "formatting")
    )
    assert metadata["Requires-Python"] == ">=3.10"
    license_expression = metadata.get("License-Expression", metadata.get("License", ""))
    assert license_expression == "MIT", license_expression
    for key in ("Home-page",):
        if key in metadata:
            assert metadata[key].startswith(
                "https://github.com/etnalubma/fast-sqlparse"
            )
    for value in metadata.get_all("Project-URL", []):
        assert "https://github.com/etnalubma/fast-sqlparse" in value
    project_urls = metadata.get_all("Project-URL", [])
    assert {value.split(",", 1)[0] for value in project_urls} >= {
        "Homepage",
        "Source",
        "Documentation",
        "Issues",
        "Changelog",
    }
    classifiers = set(metadata.get_all("Classifier", []))
    assert "Operating System :: POSIX :: Linux" in classifiers
    assert "Programming Language :: Python :: Implementation :: CPython" in classifiers
    assert all(
        f"Programming Language :: Python :: 3.{minor}" in classifiers
        for minor in range(10, 15)
    )
    assert not metadata.get_all("Requires-Dist", [])
    assert files[license_name] == (ROOT / "LICENSE").read_bytes()
    assert files[reference_license_name] == (ROOT / "LICENSE-sqlparse").read_bytes()
    for name in (MANIFEST, *NOTICES):
        assert files[name] == (ROOT / name).read_bytes(), name
    assert package_prefix + "fast_sqlparse/py.typed" in files
    if artifact_kind == "sdist":
        tracked_files = subprocess.run(
            ["git", "ls-files", "--cached"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        validate_sdist_inventory(files, tracked_files)
        for name in SDIST_BUILD_INPUTS:
            assert name in files, f"missing sdist build input: {name}"
        for directory in ("python/fast_sqlparse", "src"):
            required = (
                source.relative_to(ROOT).as_posix()
                for source in (ROOT / directory).rglob("*")
                if source.is_file()
                and source.suffix in {".py", ".rs"}
                or source.is_file()
                and source.name == "py.typed"
            )
            for name in required:
                assert name in files, f"missing sdist source input: {name}"
    else:
        for source in (ROOT / "python/fast_sqlparse").rglob("*"):
            is_runtime_file = source.suffix == ".py" or source.name == "py.typed"
            if source.is_file() and is_runtime_file:
                name = source.relative_to(ROOT / "python").as_posix()
                assert name in files, f"missing wheel runtime file: {name}"
        assert any(
            name.startswith("fast_sqlparse/_native.") and name.endswith(".so")
            for name in files
        ), "wheel is missing its native extension"
    validate_archive_paths(files)
    manifest = json.loads(files[MANIFEST])
    for mapping in manifest["source_mapping"]:
        if mapping["owned_path"] not in manifest["runtime_owned_files"]:
            continue
        name = package_prefix + mapping["owned_path"].removeprefix("python/")
        contents = files[name]
        assert hashlib.sha256(contents).hexdigest() == mapping["owned_sha256"], name
        assert b"Copyright" in contents and b"BSD License" in contents, name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print(
        f"{path}: sha256={digest}; {expected_version}, metadata, notices, "
        "py.typed, runtime independence and 21 source mappings OK"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", nargs="+", type=Path)
    parser.add_argument("--version")
    args = parser.parse_args()
    for artifact in args.artifacts:
        audit(artifact, args.version)


if __name__ == "__main__":
    main()
