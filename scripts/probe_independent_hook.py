"""Install the current hook with a local wheel into a clean consumer repository."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

from probe_native_formatting import CLI_GUARD

ROOT = Path(__file__).resolve().parents[1]


def run(*command, cwd, env, status=0):
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True)
    print(f"$ {' '.join(map(str, command))}\n{result.stdout}{result.stderr}", end="")
    assert result.returncode == status, (result.returncode, status)
    return result


def hook_interpreters(cache):
    # pre-commit includes language_version verbatim in the environment path.
    # An absolute interpreter therefore creates nested directories below py_env-.
    return sorted(path for path in cache.glob("repo*/py_env-*/**/bin/python")
                  if path.is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--python", required=True, help="Python matching the wheel tag")
    args = parser.parse_args()
    wheel = args.wheel.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="s13-hook-") as directory:
        root = Path(directory)
        consumer = root / "consumer"
        consumer.mkdir()
        env = os.environ.copy()
        env["PRE_COMMIT_HOME"] = str(root / "cache")
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONHOME", None)
        run("git", "init", "-q", cwd=consumer, env=env)
        manifest = (ROOT / ".pre-commit-hooks.yaml").read_text()
        hook = "".join("  " + line for line in manifest.splitlines(keepends=True))
        hook += f"    language_version: {json.dumps(args.python)}\n"
        hook += f"    additional_dependencies: [{json.dumps(wheel.as_uri())}]\n"
        config = consumer / ".pre-commit-config.yaml"
        config.write_text("repos:\n- repo: local\n  hooks:\n" + hook)
        query = consumer / "query.sql"
        query.write_text("select a, b from t;\n")
        other = consumer / "notes.txt"
        other.write_text("unchanged\n")
        run("git", "add", ".", cwd=consumer, env=env)
        run("pre-commit", "install", "--install-hooks", cwd=consumer, env=env)
        pythons = hook_interpreters(root / "cache")
        assert len(pythons) == 1, pythons
        run(str(pythons[0]), str(ROOT / "scripts/probe_no_upstream.py"),
            cwd=consumer, env=env)
        run("pre-commit", "run", "--all-files", cwd=consumer, env=env, status=1)
        assert query.read_text() == "select a,\n       b\nfrom t;"
        assert other.read_text() == "unchanged\n"
        run("pre-commit", "run", "--all-files", cwd=consumer, env=env)
        skipped = run("pre-commit", "run", "--files", "notes.txt",
                      cwd=consumer, env=env)
        assert "Skipped" in skipped.stdout
        query.write_text("select a, b from t;\n")
        config.write_text(config.read_text().replace(
            "args: [--in-place, --reindent]",
            "args: [--in-place, --reindent, --keywords, upper]",
        ))
        run("pre-commit", "run", "--all-files", cwd=consumer, env=env, status=1)
        assert query.read_text() == "SELECT a,\n       b\nFROM t;"
        run("pre-commit", "run", "--all-files", cwd=consumer, env=env)
        query.write_text("select a, b from t;\n")
        run("git", "add", ".pre-commit-config.yaml", "query.sql",
            cwd=consumer, env=env)
        git_hook = str(consumer / ".git/hooks/pre-commit")
        run(git_hook, cwd=consumer, env=env, status=1)
        assert query.read_text() == "SELECT a,\n       b\nFROM t;"
        run("git", "add", "query.sql", cwd=consumer, env=env)
        run(git_hook, cwd=consumer, env=env)
        # Exercise the same installed manifest with an actually eligible native
        # statement, rather than counting a correct owned formatting result.
        guard = root / "native-guard"
        guard.mkdir()
        (guard / "sitecustomize.py").write_text(CLI_GUARD)
        receipt_path = root / "native-hook.json"
        env["PYTHONPATH"] = str(guard)
        env["NATIVE_FORMAT_RECEIPT"] = str(receipt_path)
        query.write_text("select id from items where id=1;")
        run("pre-commit", "run", "--all-files", cwd=consumer, env=env, status=1)
        assert query.read_text() == "SELECT id\nFROM items\nWHERE id=1;"
        receipt = json.loads(receipt_path.read_text())
        assert receipt["binding_calls"] == receipt["native_results"] == 1
        assert Path(receipt["package"]).is_relative_to(pythons[0].parent.parent)
        assert Path(receipt["extension"]).is_relative_to(pythons[0].parent.parent)
        print("NATIVE_HOOK_RECEIPT", json.dumps(receipt, sort_keys=True))
        run("pre-commit", "run", "--all-files", cwd=consumer, env=env)
        print(f"installed independent hook passed using {wheel}")


if __name__ == "__main__":
    main()
