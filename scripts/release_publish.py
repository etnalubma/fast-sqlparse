"""Unprivileged release authorization and index verification; never upload."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.release import (  # noqa: E402
    VERSION,
    VERSIONS,
    artifact_inventory,
    digest,
    source_identity,
    verify_inventory,
    write_json,
)

REPOSITORY = "etnalubma/fast-sqlparse"
REPOSITORY_ID = "1486190568"
WORKFLOW = ".github/workflows/release.yml"
INDEXES = {"testpypi": "https://test.pypi.org", "pypi": "https://pypi.org"}
FILE_HOSTS = {"testpypi": "test-files.pythonhosted.org",
              "pypi": "files.pythonhosted.org"}
CONFIRMATION = f"publish fast-sqlparse {VERSION} to PyPI"


def positive(value: str) -> str:
    if not re.fullmatch(r"[1-9][0-9]*", value):
        raise ValueError("run IDs and attempts must be positive decimal integers")
    return value


def dispatch(mode: str, sha: str, tag: str, source_run: str, attempt: str,
             recover: bool, confirmation: str, env: dict) -> None:
    """Reject fork/branch/alternate-workflow and accidental production dispatches."""
    if mode not in ("dry-run", "testpypi", "pypi"):
        raise ValueError("unknown release mode")
    if env.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
        raise ValueError("only an explicit workflow dispatch is allowed")
    if (env.get("GITHUB_REPOSITORY") != REPOSITORY
            or env.get("GITHUB_REPOSITORY_ID") != REPOSITORY_ID):
        raise ValueError("unexpected repository identity")
    if env.get("GITHUB_SHA") != sha or env.get("GITHUB_WORKFLOW_SHA") != sha:
        raise ValueError("workflow and source SHA must match")
    ref = env.get("GITHUB_REF", "")
    if env.get("GITHUB_WORKFLOW_REF") != f"{REPOSITORY}/{WORKFLOW}@{ref}":
        raise ValueError("unexpected publishing workflow binding")
    if mode == "dry-run":
        if source_run or attempt or recover or confirmation:
            raise ValueError("dry-run cannot import artifacts or authorize publication")
        return
    if (tag != f"v{VERSION}" or ref != f"refs/tags/{tag}"
            or env.get("GITHUB_REF_PROTECTED") != "true"):
        raise ValueError("publishing requires the exact protected release tag")
    if (env.get("GITHUB_ACTOR") != "etnalubma"
            or env.get("GITHUB_TRIGGERING_ACTOR") != "etnalubma"):
        raise ValueError("only the maintainer may dispatch publishing")
    if mode == "pypi" and confirmation != CONFIRMATION:
        raise ValueError("production confirmation is required")
    if mode != "pypi" and confirmation:
        raise ValueError("production confirmation is only valid for PyPI")
    if mode == "pypi" or recover:
        positive(source_run)
        positive(attempt)
        if source_run == env.get("GITHUB_RUN_ID"):
            raise ValueError("cannot import artifacts from the current run")
    elif source_run or attempt:
        raise ValueError("TestPyPI imports require explicit partial-upload recovery")


def get_json(url: str, *, headers: dict | None = None, attempts: int = 1) -> dict:
    for number in range(attempts):
        try:
            request = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code != 404 or number == attempts - 1:
                raise
            time.sleep(10)
    raise RuntimeError("unreachable retry state")


def github(path: str) -> dict:
    return get_json(f"https://api.github.com/repos/{REPOSITORY}/{path}", headers={
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })


def imported_artifacts(run: dict, artifacts: list, mode: str, sha: str,
                       tag: str, attempt: str) -> dict:
    if (run.get("repository", {}).get("id") != int(REPOSITORY_ID)
            or run.get("path") != WORKFLOW or run.get("event") != "workflow_dispatch"
            or run.get("head_sha") != sha or run.get("head_branch") != tag
            or run.get("status") != "completed"
            or run.get("run_attempt") != int(attempt)
            or run.get("actor", {}).get("login") != "etnalubma"):
        raise ValueError("imported run identity, source, tag or attempt differs")
    if mode == "pypi" and run.get("conclusion") != "success":
        raise ValueError("production requires a successful TestPyPI rehearsal run")
    run_id = str(run["id"])
    prefix = "publish-input" if mode == "pypi" else "release-dry-run"
    names = {"bundle_id": f"{prefix}-{run_id}-{attempt}"}
    if mode == "pypi":
        names["receipt_id"] = f"testpypi-receipt-{run_id}-{attempt}"
    result = {}
    for key, name in names.items():
        matches = [a for a in artifacts if a["name"] == name and not a["expired"]]
        if len(matches) != 1:
            raise ValueError(f"require exactly one unexpired artifact: {name}")
        result[key] = str(matches[0]["id"])
    return result


def release_gates(sha: str) -> dict:
    """Require fresh successful manual CI (all five versions) and Security."""
    result = {}
    for workflow in ("ci.yml", "security.yml"):
        runs = github(f"actions/workflows/{workflow}/runs?event=workflow_dispatch"
                      f"&head_sha={sha}&status=success&per_page=100")["workflow_runs"]
        accepted = None
        for run in runs:
            if workflow == "ci.yml":
                jobs = github(f"actions/runs/{run['id']}/jobs?per_page=100")["jobs"]
                if not all(any(f"Python {version})" in j["name"]
                               and j["conclusion"] == "success" for j in jobs)
                           for version in VERSIONS):
                    continue
            accepted = run["html_url"]
            break
        if accepted is None:
            raise ValueError(f"require successful manual {workflow} on final source")
        result[workflow] = accepted
    return result


def regular(root: Path, name: str) -> Path:
    path = root / name
    if (Path(name).is_absolute() or ".." in Path(name).parts
            or not path.resolve().is_relative_to(root.resolve())
            or path.is_symlink() or not path.is_file()):
        raise ValueError(f"invalid evidence file: {name}")
    return path


def verified_bundle(bundle: Path, identity: dict) -> dict:
    evidence = bundle / "evidence"
    manifest = regular(evidence, "inventory.json")
    inventory = verify_inventory(bundle / "dist", manifest, VERSION)
    recorded = json.loads(manifest.read_text())
    report = json.loads(regular(evidence, "verification.json").read_text())
    if (recorded.get("source") != identity or report.get("source") != identity
            or report.get("completed") is not True):
        raise ValueError("require completed verification of the exact tagged source")
    match = re.fullmatch(rf"https://github.com/{REPOSITORY}/actions/runs/([1-9][0-9]*)",
                         report.get("run_url", ""))
    if match is None:
        raise ValueError("verification must identify a hosted producer run")
    producer = {"run_id": match[1], "attempt": positive(str(report.get("run_attempt")))}
    if [v["version"] for v in report.get("versions", [])] != list(VERSIONS):
        raise ValueError("verification is missing the five-interpreter matrix")
    for entry in report["versions"]:
        tag = "cp" + entry["version"].replace(".", "")
        name = f"fast_sqlparse-{VERSION}-{tag}-{tag}-manylinux_2_28_x86_64.whl"
        if (entry.get("wheel") != name
                or entry.get("wheel_sha256") != inventory[name]["sha256"]):
            raise ValueError("installed verification used different wheel bytes")
    tooling = {name: digest(ROOT / "scripts" / name)
               for name in ("release.py", "release_manylinux.sh")}
    if report.get("tooling_sha256") != tooling:
        raise ValueError("build verification used different tooling")
    if (not report.get("sdist_rebuild") or not report.get("steps")
            or any(step["exit_code"] != 0 for step in report["steps"])):
        raise ValueError("verification includes missing or failed build/test steps")
    hashes = report.get("evidence_sha256", {})
    if not {"inventory.json", "SHA256SUMS"} <= hashes.keys():
        raise ValueError("verification does not bind the inventory and checksums")
    for name, expected in hashes.items():
        if digest(regular(evidence, name)) != expected:
            raise ValueError(f"evidence hash changed: {name}")
    checksums = "".join(f"{row['sha256']}  {name}\n" for name, row in inventory.items())
    if regular(evidence, "SHA256SUMS").read_text() != checksums:
        raise ValueError("checksums differ from verified inventory")
    return {"source": identity, "producer": producer, "artifacts": inventory,
            "inventory_sha256": digest(manifest)}


def index_files(index: str, *, wait: bool = False) -> list:
    try:
        return get_json(f"{INDEXES[index]}/pypi/fast-sqlparse/{VERSION}/json",
                        attempts=12 if wait else 1)["urls"]
    except urllib.error.HTTPError as error:
        if error.code != 404 or wait:
            raise
        return []


def upload_plan(files: list, inventory: dict, recover: bool) -> list[str]:
    seen = set()
    for item in files:
        name = item["filename"]
        if (name in seen or name not in inventory or item.get("yanked")
                or item["digests"]["sha256"] != inventory[name]["sha256"]
                or item["size"] != inventory[name]["size"]):
            raise ValueError(
                "index contains unexpected, changed, duplicate or yanked files")
        seen.add(name)
    if seen and not recover:
        raise ValueError("version already exists; explicitly reconcile partial uploads")
    return sorted(inventory.keys() - seen)


def check_receipt(receipt: dict, verified: dict, run_id: str, attempt: str) -> None:
    if (receipt.get("completed") is not True or receipt.get("index") != "testpypi"
            or receipt.get("verification_run") != {"run_id": run_id, "attempt": attempt}
            or receipt.get("verified_bundle") != verified
            or receipt.get("versions") != list(VERSIONS)
            or receipt.get("sdist_rebuild") is not True
            or not receipt.get("steps")
            or any(step["exit_code"] != 0 for step in receipt["steps"])
            or sorted(row["filename"] for row in receipt.get("downloads", []))
            != sorted(verified["artifacts"])):
        raise ValueError(
            "require successful TestPyPI installation receipt for these bytes")


def check_provenance(provenance: dict, index: str, name: str, sha: str) -> None:
    """Check index-reported identity/subject; retain signatures, do not verify them."""
    for bundle in provenance.get("attestation_bundles", []):
        publisher = bundle.get("publisher", {})
        if (publisher.get("kind") != "GitHub"
                or publisher.get("repository") != REPOSITORY
                or publisher.get("workflow") != "release.yml"
                or publisher.get("environment") != index):
            continue
        for attestation in bundle.get("attestations", []):
            statement = json.loads(base64.b64decode(
                attestation["envelope"]["statement"], validate=True))
            if (statement.get("predicateType") == "https://docs.pypi.org/attestations/publish/v1"
                    and statement.get("subject") == [{"name": name,
                                                       "digest": {"sha256": sha}}]):
                return
    raise ValueError(f"missing matching index-reported publishing attestation: {name}")


def download_index(index: str, inventory: dict, output: Path) -> list:
    files = index_files(index, wait=True)
    if set(upload_plan(files, inventory, recover=True)) or len(files) != len(inventory):
        raise ValueError("index does not contain the complete six-file inventory")
    receipts = []
    for item in sorted(files, key=lambda row: row["filename"]):
        name = item["filename"]
        url = urllib.parse.urlsplit(item["url"])
        if (url.scheme != "https" or url.hostname != FILE_HOSTS[index]
                or url.username or url.password or url.port not in (None, 443)):
            raise ValueError("unexpected package-index file origin")
        destination = output / "dist" / name
        with urllib.request.urlopen(item["url"], timeout=120) as response:
            final = urllib.parse.urlsplit(response.url)
            if final.scheme != "https" or final.hostname != FILE_HOSTS[index]:
                raise ValueError("unexpected package-index redirect")
            with destination.open("xb") as stream:
                shutil.copyfileobj(response, stream)
        if (digest(destination) != inventory[name]["sha256"]
                or destination.stat().st_size != inventory[name]["size"]):
            raise ValueError(f"downloaded distribution differs: {name}")
        provenance_url = (f"{INDEXES[index]}/integrity/fast-sqlparse/{VERSION}/"
                          f"{name}/provenance")
        provenance = get_json(provenance_url, attempts=12)
        check_provenance(provenance, index, name, inventory[name]["sha256"])
        path = output / "evidence" / f"{name}.provenance.json"
        write_json(path, provenance)
        receipts.append({"filename": name, "url": item["url"],
                         "provenance_url": provenance_url,
                         "provenance_sha256": digest(path)})
    return receipts


def verify_index(args, verified: dict) -> None:
    from benchmarks.m3_installed_acceptance import Capture

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for name in ("dist", "evidence", "work"):
        (output / name).mkdir()
    capture = Capture(output / "evidence", output / "work")
    capture.env.pop("PYTHONPATH", None)
    capture.env["PYTHONNOUSERSITE"] = "1"
    report = {"completed": False, "index": args.mode, "verified_bundle": verified,
              "verification_run": {
                  "run_id": positive(os.environ["GITHUB_RUN_ID"]),
                  "attempt": positive(os.environ["GITHUB_RUN_ATTEMPT"])},
              "versions": [], "sdist_rebuild": False,
              "attestations": "index-reported identity/subject checked; "
                              "signatures retained, not independently "
                              "cryptographically verified"}
    try:
        report["downloads"] = download_index(args.mode, verified["artifacts"], output)
        for version in VERSIONS:
            environment = output / "work" / f"wheel-{version}"
            capture.run("uv", "venv", "--python", version, environment)
            python = environment / "bin/python"
            tag = "cp" + version.replace(".", "")
            wheel = output / "dist" / (
                f"fast_sqlparse-{VERSION}-{tag}-{tag}-manylinux_2_28_x86_64.whl")
            capture.run("uv", "pip", "install", "--python", python,
                        "--no-index", "--no-deps", "--only-binary=:all:", wheel)
            capture.run(python, "-I", "-c", "from importlib.metadata import version; "
                        f"assert version('fast-sqlparse') == {VERSION!r}")
            capture.run(python, ROOT / "scripts/probe_no_upstream.py")
            report["versions"].append(version)
        requirements = output / "evidence" / "locked-dev.txt"
        capture.run("uv", "export", "--locked", "--no-emit-project", "--only-group",
                    "dev", "--format", "requirements-txt", "--output-file",
                    requirements, cwd=ROOT)
        environment = output / "work" / "sdist"
        capture.run("uv", "venv", "--python", "3.14", environment)
        python = environment / "bin/python"
        capture.run("uv", "pip", "install", "--python", python,
                    "--no-deps", "--no-cache", "--build-constraints", requirements,
                    "--config-settings", "build-args=--locked",
                    output / "dist" / f"fast_sqlparse-{VERSION}.tar.gz", timeout=1800)
        capture.run(python, ROOT / "scripts/probe_no_upstream.py")
        capture.run(python, "-I", "-c", "from importlib.metadata import version; "
                    f"assert version('fast-sqlparse') == {VERSION!r}")
        if artifact_inventory(output / "dist", VERSION) != verified["artifacts"]:
            raise ValueError("downloaded artifacts changed during installation checks")
        report["sdist_rebuild"] = True
        report["completed"] = True
    except BaseException as error:
        report["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        report["steps"] = capture.steps
        write_json(output / "evidence" / "receipt.json", report)


def emit(values: dict) -> None:
    print(json.dumps(values, indent=2))
    if os.environ.get("GITHUB_OUTPUT"):
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:
            for name, value in values.items():
                if not re.fullmatch(r"[a-z_]+", name) or "\n" in str(value):
                    raise ValueError("invalid workflow output")
                stream.write(f"{name}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("dispatch", "prepare", "verify-index"))
    parser.add_argument("--mode", choices=("dry-run", "testpypi", "pypi"),
                        required=True)
    parser.add_argument("--version", default=VERSION)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--tag", default="")
    parser.add_argument("--source-run", default="")
    parser.add_argument("--source-attempt", default="")
    parser.add_argument("--recover-partial", action="store_true")
    parser.add_argument("--confirmation", default="")
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        identity = source_identity(ROOT, args.version, args.source_sha, args.tag)
        if args.command == "dispatch":
            dispatch(args.mode, args.source_sha, args.tag, args.source_run,
                     args.source_attempt, args.recover_partial,
                     args.confirmation, os.environ)
            result = {}
            if args.mode != "dry-run":
                gates = release_gates(args.source_sha)
                print(json.dumps({"release_gates": gates}, indent=2))
            if args.source_run:
                run = github(f"actions/runs/{args.source_run}"
                             f"/attempts/{args.source_attempt}")
                artifacts = github(
                    f"actions/runs/{args.source_run}/artifacts?per_page=100")
                if artifacts["total_count"] > 100:
                    raise ValueError(
                        "unexpected artifact count; refuse a partial inventory")
                result = imported_artifacts(run, artifacts["artifacts"], args.mode,
                                            args.source_sha, args.tag,
                                            args.source_attempt)
            emit(result)
            return 0
        if args.mode == "dry-run" or args.bundle is None:
            raise ValueError(
                "publishing preparation requires an index and artifact bundle")
        verified = verified_bundle(args.bundle, identity)
        if args.command == "verify-index":
            if args.output is None:
                raise ValueError("verification requires a fresh output directory")
            verify_index(args, verified)
            return 0
        if args.mode == "pypi":
            if args.receipt is None:
                raise ValueError("production requires a TestPyPI receipt")
            check_receipt(json.loads(args.receipt.read_text()), verified,
                          args.source_run, args.source_attempt)
        else:
            expected = {
                "run_id": args.source_run or os.environ["GITHUB_RUN_ID"],
                "attempt": args.source_attempt or os.environ["GITHUB_RUN_ATTEMPT"]}
            if verified["producer"] != expected:
                raise ValueError("bundle came from a different producer run or attempt")
        plan = {"index": args.mode, "upload": upload_plan(
            index_files(args.mode), verified["artifacts"], args.recover_partial)}
        plan_path = args.bundle / "upload-plan.json"
        # An imported production bundle may contain the prior TestPyPI upload plan.
        if plan_path.exists():
            if plan_path.is_symlink() or not plan_path.is_file():
                raise ValueError("upload plan must be a regular file")
            plan_path.unlink()
        write_json(plan_path, plan)
        emit({"inventory_sha": verified["inventory_sha256"],
              "plan_sha": digest(plan_path),
              "upload_count": len(plan["upload"])})
    except (ValueError, OSError, KeyError, TypeError,
            subprocess.SubprocessError) as error:
        print(f"release publishing: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
