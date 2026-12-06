# Milestone 2 S12: SQL pre-commit integration

## Repository-hook verification

The normal repository-hook installation was verified in a fresh consumer Git
repository and pre-commit cache on Linux x86-64/CPython 3.13.15, using pre-commit
4.7.0, pre-commit-uv 4.4.2 and uv 0.13.7. From the project checkout, run:

```bash
.venv/bin/python scripts/verify_pre_commit.py --repository-hook --source https://github.com/etnalubma/fast-sqlparse.git --revision e1e86d51067ffb99ac240bfcb276edeade7f9908
```

Pre-commit cloned the GitHub repository at the requested commit, read its hook
manifest and built and installed the package into its own Python environment.
The installed distribution's `direct_url.json` identified the cached local clone;
`git rev-parse HEAD` in that clone identified the exact GitHub commit above.
An execution probe traced the hook to the installed successor CLI and formatter.
Default and uppercase-custom SQL formatting changed the file and returned status
1, then passed unchanged with status 0. A non-SQL file was skipped and unchanged.
The installed Git hook showed the same modified-then-staged behavior. The
upstream and successor executables returned versions 0.6.1 and 0.2.0; the upstream
origin guard rejected a substituted successor executable. The temporary consumer
and environment were removed after the run. The GitHub repository is private,
and this commit is on a remote branch rather than a published release.
The checkout's `.venv/bin/python scripts/dev.py check` passed 842 Python tests,
17 Rust tests, and all 12 strict native frozen batches after this change.

## Migration example

In the **consumer** repository, create `.pre-commit-config.yaml`:

```yaml
repos:
- repo: https://github.com/etnalubma/fast-sqlparse.git
  rev: e1e86d51067ffb99ac240bfcb276edeade7f9908
  hooks:
  - id: fast-sqlformat
```

Install pre-commit, Git, Python 3.10+, and a Rust toolchain; authenticate Git for
the private repository. From the consumer repository, run `pre-commit install
--install-hooks` and `pre-commit run --all-files`. To customize arguments, add
`args: [--in-place, --reindent, --keywords, upper]` under the hook ID. An args
override replaces the defaults, so include both default flags when wanted.
Pre-commit reports failure when it changes files, so review and stage them before
retrying. To migrate from upstream's `sqlformat` hook, replace its entry or scope
the hooks to different files. Both executables can coexist; this stage still
installs `sqlparse==0.6.1` as a runtime dependency.

The fast-sqlparse source checkout has its own security hook configured via
`core.hooksPath`; use a separate consumer repository for the example rather than
unsetting that configuration in the source checkout.

## Coexistence review follow-up

The verification script now checks each executable's version output against its
installed distribution metadata and traces `sqlformat` to the installed upstream
`sqlparse.cli.main`. As a negative control, it temporarily substitutes the
successor executable under the upstream name in the disposable environment: the
origin guard rejects it, and the script restores the original executable.

The clean consumer command below was rerun on Linux/CPython 3.13.15 at commit
`467a6f9` plus the review changes, using pre-commit 4.7.0 with pre-commit-uv
4.4.2 and uv 0.13.7. The installed successor and upstream commands returned
`0.2.0` and `0.6.1`, respectively, and the negative control was rejected.
The full `.venv/bin/python scripts/dev.py check` also passed 842 Python tests,
17 Rust tests, and 12/12 strict native frozen batches.

The `.pre-commit-hooks.yaml` defines `fast-sqlformat`, a Python
hook selecting `sql` files. It runs the successor executable with default args
`--in-place --reindent`.

## Earlier local-hook example

The earlier check used the following configuration: it installs the successor CLI
from the S11 merge commit and spells out the hook definition as a local hook
because that commit does not contain the new manifest:

```yaml
repos:
- repo: local
  hooks:
  - id: fast-sqlformat
    name: fast-sqlformat
    entry: fast-sqlformat
    language: python
    types: [sql]
    args: [--in-place, --reindent]
    additional_dependencies:
    - git+https://github.com/etnalubma/fast-sqlparse.git@fd316ee03785fea6839f3bc5190d7d375a668b53
```

## Earlier local-hook evidence

On Linux x86-64 (glibc 2.43), with Git 2.53.0, pre-commit 4.5.1, Rust 1.99.1,
and a CPython 3.14.4 pre-commit environment, the following ran from the checkout
at `fd316ee03785fea6839f3bc5190d7d375a668b53` plus the S12 working-tree files:

```bash
uv sync --locked --no-install-project
.venv/bin/python scripts/verify_pre_commit.py --source https://github.com/etnalubma/fast-sqlparse.git --revision fd316ee03785fea6839f3bc5190d7d375a668b53
.venv/bin/python scripts/dev.py check
```

The first Python command uses a fresh temporary consumer Git repository and
`PRE_COMMIT_HOME`, validates the manifest, copies its definition into a local
hook and installs it with the specified Git dependency. Installation built the
package from the Git source in the pre-commit environment; the project pins Rust
1.99.1 and sqlparse 0.6.1. Build dependencies and the pre-commit environment are
not governed by the checkout's `uv.lock`; the global package download cache was
not cleared. The temporary repository and environment were deleted after the run.

The installed distribution's `direct_url.json` recorded the GitHub URL and the
full requested and installed commit ID. The executable and imported successor
CLI and formatter resolved in the pre-commit environment's `py_env-python3.14`
directory. A `sitecustomize` execution probe, enabled for hook runs, observed
the installed `fast_sqlparse.cli.main` and `fast_sqlparse.format` code paths and
no upstream sqlparse function calls. The installed `fast-sqlformat --version`
returned `0.2.0`, and the co-installed `sqlformat --version` returned `0.6.1`.

For the input `select a, b from t;` followed by a newline:

| Check | Outcome |
| --- | --- |
| Default `pre-commit run --all-files` | Exit 1, SQL file changed to `select a,\n       b\nfrom t;` without a trailing newline; next run exit 0 |
| Non-SQL `notes.txt` | Unchanged; `pre-commit run --files notes.txt` exited 0 and reported skipped |
| Custom uppercase args | Exit 1, SQL file changed to `SELECT a,\n       b\nFROM t;`; next run exit 0 |
| Installed `.git/hooks/pre-commit` with staged input and custom args | Exit 1 after formatting; after staging the result, exit 0 |

The full code gate passed Ruff, rustfmt, Clippy, 17 Rust tests, the keyword-table
check, native rebuild and route smoke, 842 Python tests on CPython 3.13.15, and
12/12 strict native frozen batches. These are bounded local results, not the
broader platform matrix.
