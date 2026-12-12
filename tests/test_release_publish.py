"""Publishing rejection controls with synthetic artifacts and index responses."""

import base64
import copy
import io
import json
import os
import re
import subprocess
import sys
import textwrap
import zipfile

import pytest

from scripts import release as build, release_publish as publish


@pytest.fixture
def context():
    sha = "a" * 40
    return {"GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REPOSITORY": publish.REPOSITORY,
            "GITHUB_REPOSITORY_ID": publish.REPOSITORY_ID,
            "GITHUB_SHA": sha, "GITHUB_WORKFLOW_SHA": sha,
            "GITHUB_REF": "refs/tags/v0.2.0", "GITHUB_REF_PROTECTED": "true",
            "GITHUB_WORKFLOW_REF": (f"{publish.REPOSITORY}/{publish.WORKFLOW}"
                                    "@refs/tags/v0.2.0"),
            "GITHUB_ACTOR": "etnalubma", "GITHUB_RUN_ID": "100",
            "GITHUB_TRIGGERING_ACTOR": "etnalubma",
            "GITHUB_RUN_ATTEMPT": "1"}


def dispatch(context, mode="testpypi", **overrides):
    arguments = {"mode": mode, "sha": "a" * 40, "tag": "v0.2.0", "source_run": "",
                 "attempt": "", "recover": False, "confirmation": "", "env": context}
    arguments.update(overrides)
    return publish.dispatch(**arguments)


def test_dispatch_requires_deliberate_production_and_original_run(context):
    dispatch(context)
    with pytest.raises(ValueError, match="confirmation"):
        dispatch(context, mode="pypi", source_run="99", attempt="1")
    with pytest.raises(ValueError, match="confirmation"):
        dispatch(context, mode="pypi", source_run="99", attempt="1",
                 confirmation="publish fast-sqlparse 0.2.0rc1 to PyPI")
    dispatch(context, mode="pypi", source_run="99", attempt="1",
             confirmation=publish.CONFIRMATION)
    with pytest.raises(ValueError, match="positive"):
        dispatch(context, mode="pypi", confirmation=publish.CONFIRMATION)
    with pytest.raises(ValueError, match="current run"):
        dispatch(context, recover=True, source_run="100", attempt="1")
    with pytest.raises(ValueError, match="recovery"):
        dispatch(context, source_run="99", attempt="1")
    with pytest.raises(ValueError, match="dry-run"):
        dispatch(context, mode="dry-run", recover=True)


@pytest.mark.parametrize(("field", "value"), [
    ("GITHUB_REPOSITORY", "someone/fork"), ("GITHUB_REPOSITORY_ID", "42"),
    ("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_SHA", "b" * 40),
    ("GITHUB_WORKFLOW_SHA", "b" * 40), ("GITHUB_REF", "refs/heads/v0.2.0"),
    ("GITHUB_REF_PROTECTED", "false"), ("GITHUB_ACTOR", "other-maintainer"),
    ("GITHUB_TRIGGERING_ACTOR", "other-maintainer"),
    ("GITHUB_WORKFLOW_REF", "etnalubma/fast-sqlparse/.github/workflows/other.yml"
                            "@refs/tags/v0.2.0"),
])
def test_dispatch_rejects_wrong_execution_identity(context, field, value):
    context[field] = value
    with pytest.raises(ValueError):
        dispatch(context)


@pytest.fixture
def bundle(tmp_path):
    root = tmp_path / "bundle"
    dist, evidence = root / "dist", root / "evidence"
    dist.mkdir(parents=True)
    evidence.mkdir()
    for version in build.VERSIONS:
        tag = "cp" + version.replace(".", "")
        name = f"fast_sqlparse-{build.VERSION}-{tag}-{tag}-manylinux_2_28_x86_64.whl"
        with zipfile.ZipFile(dist / name, "w") as archive:
            archive.writestr(f"fast_sqlparse-{build.VERSION}.dist-info/WHEEL",
                             f"Tag: {tag}-{tag}-manylinux_2_28_x86_64\n")
    (dist / f"fast_sqlparse-{build.VERSION}.tar.gz").write_bytes(b"synthetic sdist")
    identity = {"commit": "a" * 40, "version": build.VERSION, "tag": "v0.2.0"}
    inventory = build.artifact_inventory(dist, build.VERSION)
    build.write_json(evidence / "inventory.json", {
        "version": build.VERSION, "source": identity, "artifacts": inventory})
    (evidence / "SHA256SUMS").write_text("".join(
        f"{row['sha256']}  {name}\n" for name, row in inventory.items()))
    report = {"completed": True, "source": identity,
              "run_url": f"https://github.com/{publish.REPOSITORY}/actions/runs/99",
              "run_attempt": "1", "versions": [], "sdist_rebuild": "passed",
              "steps": [{"exit_code": 0}],
              "tooling_sha256": {name: build.digest(build.ROOT / "scripts" / name)
                                 for name in ("release.py", "release_manylinux.sh")},
              "evidence_sha256": {p.name: build.digest(p) for p in evidence.iterdir()}}
    for version in build.VERSIONS:
        tag = "cp" + version.replace(".", "")
        name = next(name for name in inventory if f"-{tag}-{tag}-" in name)
        report["versions"].append({"version": version, "wheel": name,
                                   "wheel_sha256": inventory[name]["sha256"]})
    build.write_json(evidence / "verification.json", report)
    return root, identity


def test_verified_bundle_binds_installed_bytes_and_all_evidence(bundle):
    root, identity = bundle
    verified = publish.verified_bundle(root, identity)
    assert len(verified["artifacts"]) == 6
    assert verified["producer"] == {"run_id": "99", "attempt": "1"}
    (root / "evidence/SHA256SUMS").write_text("changed")
    with pytest.raises(ValueError, match="evidence hash changed"):
        publish.verified_bundle(root, identity)


@pytest.mark.parametrize("change", ["incomplete", "matrix", "failed", "source", "wheel",
                                   "local", "tooling", "path", "hashes"])
def test_verified_bundle_rejects_incomplete_or_rebound_acceptance(bundle, change):
    root, identity = bundle
    path = root / "evidence/verification.json"
    report = json.loads(path.read_text())
    if change == "incomplete":
        report["completed"] = False
    elif change == "matrix":
        report["versions"].pop()
    elif change == "failed":
        report["steps"][0]["exit_code"] = 1
    elif change == "source":
        report["source"]["commit"] = "b" * 40
    elif change == "wheel":
        report["versions"][0]["wheel_sha256"] = "b" * 64
    elif change == "local":
        report["run_url"] = "https://github.com/local/actions/runs/local"
    elif change == "tooling":
        report["tooling_sha256"]["release.py"] = "b" * 64
    elif change == "path":
        report["evidence_sha256"]["../outside"] = "b" * 64
    else:
        report["evidence_sha256"] = {}
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError):
        publish.verified_bundle(root, identity)


def remote_files(inventory):
    return [{"filename": name, "digests": {"sha256": row["sha256"]},
             "size": row["size"], "yanked": False,
             "url": f"https://test-files.pythonhosted.org/{name}"}
            for name, row in inventory.items()]


def test_partial_recovery_is_explicit_and_never_overwrites_divergent_files(bundle):
    root, identity = bundle
    inventory = publish.verified_bundle(root, identity)["artifacts"]
    files = remote_files(inventory)
    with pytest.raises(ValueError, match="already exists"):
        publish.upload_plan(files[:2], inventory, recover=False)
    assert (publish.upload_plan(files[:2], inventory, recover=True)
            == sorted(inventory)[2:])
    assert publish.upload_plan(files, inventory, recover=True) == []
    for mutation in ("digest", "yanked", "extra", "duplicate"):
        changed = copy.deepcopy(files)
        if mutation == "digest":
            changed[0]["digests"]["sha256"] = "b" * 64
        elif mutation == "yanked":
            changed[0]["yanked"] = True
        elif mutation == "extra":
            changed[0]["filename"] = "../unexpected"
        else:
            changed.append(changed[0])
        with pytest.raises(ValueError, match="index contains"):
            publish.upload_plan(changed, inventory, recover=True)


@pytest.fixture
def imported_run():
    return {"id": 99, "repository": {"id": int(publish.REPOSITORY_ID)},
            "path": publish.WORKFLOW, "event": "workflow_dispatch",
            "head_sha": "a" * 40,
            "head_branch": "v0.2.0", "status": "completed", "run_attempt": 1,
            "actor": {"login": "etnalubma"}, "conclusion": "success"}


def test_promotion_pins_run_attempt_and_artifact_ids(imported_run):
    artifacts = [{"id": 40, "name": "publish-input-99-1", "expired": False},
                 {"id": 41, "name": "testpypi-receipt-99-1", "expired": False}]
    args = (artifacts, "pypi", "a" * 40, "v0.2.0", "1")
    assert publish.imported_artifacts(imported_run, *args) == {
        "bundle_id": "40", "receipt_id": "41"}
    for field, value in (("head_sha", "b" * 40), ("run_attempt", 2),
                         ("conclusion", "failure"), ("path", "other.yml"),
                         ("repository", {"id": 42}), ("head_branch", "master"),
                         ("head_branch", "v0.2.0rc1")):
        with pytest.raises(ValueError):
            publish.imported_artifacts({**imported_run, field: value}, *args)
    artifacts[0]["expired"] = True
    with pytest.raises(ValueError, match="unexpired"):
        publish.imported_artifacts(imported_run, *args)


def test_dispatch_cli_resolves_requested_attempt_not_latest(
    context, imported_run, monkeypatch, capsys,
):
    for name, value in context.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    monkeypatch.setattr(publish, "source_identity", lambda *args: {})
    monkeypatch.setattr(publish, "release_gates", lambda sha: {})
    artifacts = [{"id": 40, "name": "publish-input-99-1", "expired": False},
                 {"id": 41, "name": "testpypi-receipt-99-1", "expired": False}]

    def github(path):
        if path == "actions/runs/99/attempts/1":
            return imported_run
        assert path == "actions/runs/99/artifacts?per_page=100"
        return {"total_count": 2, "artifacts": artifacts}

    monkeypatch.setattr(publish, "github", github)
    monkeypatch.setattr(sys, "argv", ["release_publish.py", "dispatch", "--mode",
                        "pypi", "--source-sha", "a" * 40, "--tag", "v0.2.0",
                        "--source-run", "99", "--source-attempt", "1",
                        "--confirmation", publish.CONFIRMATION])
    assert publish.main() == 0
    assert '"bundle_id": "40"' in capsys.readouterr().out


def test_production_requires_receipt_for_exact_bundle_and_complete_installs(bundle):
    root, identity = bundle
    verified = publish.verified_bundle(root, identity)
    receipt = {"completed": True, "index": "testpypi", "verified_bundle": verified,
               "verification_run": {"run_id": "101", "attempt": "1"},
               "versions": list(build.VERSIONS), "sdist_rebuild": True,
               "steps": [{"exit_code": 0}],
               "downloads": remote_files(verified["artifacts"])}
    publish.check_receipt(receipt, verified, "101", "1")
    for field, value in (("completed", False), ("versions", ["3.14"]),
                         ("downloads", []), ("sdist_rebuild", False),
                         ("verification_run", {"run_id": "102", "attempt": "1"})):
        with pytest.raises(ValueError, match="receipt"):
            publish.check_receipt({**receipt, field: value}, verified, "101", "1")


def provenance(name, sha):
    statement = {"predicateType": "https://docs.pypi.org/attestations/publish/v1",
                 "subject": [{"name": name, "digest": {"sha256": sha}}]}
    return {"attestation_bundles": [{
        "publisher": {"kind": "GitHub", "repository": publish.REPOSITORY,
                      "workflow": "release.yml", "environment": "testpypi"},
        "attestations": [{"envelope": {"statement": base64.b64encode(
            json.dumps(statement).encode()).decode()}}]}]}


def test_index_attestation_must_match_identity_environment_and_subject():
    evidence = provenance("file.whl", "a" * 64)
    publish.check_provenance(evidence, "testpypi", "file.whl", "a" * 64)
    with pytest.raises(ValueError, match="attestation"):
        publish.check_provenance(evidence, "testpypi", "file.whl", "b" * 64)
    with pytest.raises(ValueError, match="attestation"):
        publish.check_provenance(evidence, "pypi", "file.whl", "a" * 64)


def test_index_download_rechecks_actual_bytes_not_just_index_hashes(
    bundle, tmp_path, monkeypatch,
):
    root, identity = bundle
    inventory = publish.verified_bundle(root, identity)["artifacts"]
    monkeypatch.setattr(publish, "index_files",
                        lambda *a, **kw: remote_files(inventory))
    output = tmp_path / "download"
    (output / "dist").mkdir(parents=True)
    (output / "evidence").mkdir()
    monkeypatch.setattr(publish, "get_json", lambda url, **kw: provenance(
        url.split("/")[-2], inventory[url.split("/")[-2]]["sha256"]))

    def urlopen(url, **kw):
        response = io.BytesIO((root / "dist" / url.split("/")[-1]).read_bytes())
        response.url = url
        return response

    monkeypatch.setattr(publish.urllib.request, "urlopen", urlopen)
    assert len(publish.download_index("testpypi", inventory, output)) == 6
    target = next((output / "dist").iterdir())
    assert build.digest(target) == inventory[target.name]["sha256"]
    bad_output = tmp_path / "bad-download"
    (bad_output / "dist").mkdir(parents=True)
    (bad_output / "evidence").mkdir()
    first = sorted(inventory)[0]
    (root / "dist" / first).write_bytes(b"download corruption")
    with pytest.raises(ValueError, match="downloaded distribution differs"):
        publish.download_index("testpypi", inventory, bad_output)


@pytest.mark.parametrize("publisher", [0, 1])
def test_actual_privileged_staging_rejects_tampering_and_copies_only_authorized_subset(
    bundle, tmp_path, publisher,
):
    root, identity = bundle
    verified = publish.verified_bundle(root, identity)
    workflow = (build.ROOT / ".github/workflows/release.yml").read_text()
    scripts = re.findall(r"          python3 - <<'PY'\n(.*?)          PY\n",
                         workflow, re.S)
    assert len(scripts) == 2
    index = "testpypi" if publisher == 0 else "pypi"
    selected = sorted(verified["artifacts"])[:2]
    plan = root / "upload-plan.json"
    build.write_json(plan, {"index": index, "upload": selected})
    root.rename(tmp_path / "publish-bundle")
    root = tmp_path / "publish-bundle"
    env = {**os.environ, "RUNNER_TEMP": str(tmp_path), "INDEX": index,
           "INVENTORY_SHA": verified["inventory_sha256"],
           "PLAN_SHA": build.digest(root / "upload-plan.json")}
    script = textwrap.dedent(scripts[publisher])
    result = subprocess.run([sys.executable, "-c", script], env=env,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert sorted(p.name for p in (tmp_path / "upload").iterdir()) == selected
    # A transport-level artifact digest warning must not permit changed distributions.
    (root / "dist" / selected[0]).write_bytes(b"tampered")
    result = subprocess.run([sys.executable, "-c", script], env=env,
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "distribution changed" in result.stderr


def test_release_gates_reject_representative_ci_as_full_matrix(monkeypatch):
    def github(path):
        if "/runs?" in path:
            return {"workflow_runs": [{"id": 1, "html_url": "https://github.com/run/1"}]}
        return {"jobs": [{"name": f"Test (, Python {version})", "conclusion": "success"}
                         for version in ("3.10", "3.14")]}
    monkeypatch.setattr(publish, "github", github)
    with pytest.raises(ValueError, match="manual ci.yml"):
        publish.release_gates("a" * 40)
