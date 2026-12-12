# Contributing

Thanks for helping improve fast-sqlparse. Before starting a substantial change,
open or comment on a GitHub issue to discuss its scope. For behavior changes,
include the relevant compatibility contract and evidence. Do not put secrets,
private customer data, or vulnerability details in an issue or pull request; use
the private route in [SECURITY.md](SECURITY.md).

## Development setup

The project uses Python, Rust, Maturin and `uv`. The full check also requires
`cargo-nextest`, which you can install with `cargo install cargo-nextest --locked`.
From a checkout with the pinned Rust toolchain and `cargo-nextest` installed:

```bash
uv sync --locked --no-install-project
.venv/bin/python scripts/dev.py native-test tests/test_split.py -q
.venv/bin/python scripts/dev.py check
```

The native test helper rebuilds the extension before running focused tests. The
full check runs formatting/lint checks, Rust and Python tests, generated keyword
verification, and strict frozen native acceptance. See
[Development](README.md#development) and the task-oriented
[documentation index](docs/README.md) for prerequisites and task-specific
verification. Do not use `uv run` to resynchronize dependencies for each check;
prepare the environment once with the locked command above.

## Orca worktree lifecycle

[`orca.yaml`](orca.yaml) runs `scripts/worktree_lifecycle.py setup` when Orca
prepares a worktree. This creates that checkout's locked `.venv` with
`uv sync --locked --no-install-project`; it does not build the native extension
or install global Rust helper tools. The native extension is built by
`scripts/dev.py native-test` or `scripts/dev.py check` when required.

Before removing a worktree, stop its agents and terminals through Orca, then run
the archive hook:

```bash
orca worktree rm --worktree <selector> --run-hooks
```

The archive script refuses to proceed if Git reports tracked or untracked
changes. For a clean worktree it removes only its `.venv/` and `target/`
directories; shared Cargo caches and source files are retained. A failed hook
blocks removal. Do not add `--force` or `--allow-failed-archive-hook` to the normal
removal flow.

## Pull requests

- Keep changes focused and explain user-visible behavior, compatibility impact,
  and any documentation updates.
- Add or update regression coverage for supported behavior changes. Preserve
  reference-version boundaries and distinguish native execution from fallback.
- Run the checks appropriate to the change and include exact commands/results in
  the pull request. Documentation-only changes should verify links, commands,
  claims and whitespace.
- Never include unsanitized SQL, credentials, personal information or private
  evidence archives.

Maintenance is best effort; there are no guaranteed review or response deadlines.
