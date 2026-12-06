# Working in fast-sqlparse

## Task process

1. Work on the assigned task. Find issues with
   `gh issue list --repo etnalubma/fast-sqlparse`; read the assigned issue,
   comments, linked specs and blocking dependencies. `ready-for-agent` means
   accepted scope, not completed dependencies.
2. State scope and verification; clarify unresolved requirements before coding.
3. Update documentation for changed behavior, decisions or demonstrated coverage.
4. Finish with changes, exact checks/outcomes and remaining gaps. Task selection,
   issue/status changes, commits, pushes and PR publication require an explicit
   request.

## Task context

- Use [the documentation index](docs/README.md) to select task-specific sections;
  follow the assigned milestone's contract and plan. Historical evidence records
  its original source/version, not current behavior or authorization.
- For tokenization, splitting, Unicode, delimiters, native routing or acceptance,
  read [the compatibility skill](.agents/skills/sqlparse-compatibility-evidence/SKILL.md).
- For CI, security tools, hooks or merge policy, read
  [repository safeguards](docs/repository-safeguards.md) against current scripts.
- Put terminology in `GLOSSARY.md`, trade-offs in `docs/adr/`, deliverables in
  specs, steps in plans, observed coverage in `COMPATIBILITY.md` and measured
  performance in `BENCHMARKS.md`.

## Verification

- Prepare once: `uv sync --locked --no-install-project`. Invoke tools directly
  from `.venv`; helpers never synchronize dependencies. See
  [development](README.md#development) for tool installation and helper behavior.
- Native changes: rebuild and run focused tests with
  `.venv/bin/python scripts/dev.py native-test tests/test_tokenizer.py -q`
  (substitute relevant pytest paths, node IDs and flags).
- Code changes: focused checks, then `.venv/bin/python scripts/dev.py check`,
  including strict frozen native acceptance.
- Documentation-only: verify paths, commands and claims; check whitespace.
  `.venv/bin/python scripts/dev.py snapshot` inspects Git state and whitespace;
  the full code gate is unnecessary.
- Keywords: edit `scripts/generate_keyword_tables.py`, run with `.venv/bin/python`,
  then repeat with `--check`.
- Platform and performance acceptance need separate evidence beyond local checks.

## Compatibility boundaries

- `pyproject.toml` pins the behavioral reference. Preserve its quirks and errors;
  migration plans alone do not change the pin.
- Ordinary UTF-8 strings under the default lexer must split natively regardless
  of SQL content. Verify with `_split_with_backend()`; deprecated
  `_debug_backend()` always returns `None`. Correct fallback is not native
  equivalence.
- Preserve frozen corpora, historical evidence and upstream provenance/licenses.
  Write fresh reports to new paths; artifact changes require explicit task scope.

<!-- CODEGRAPH_START -->
## CodeGraph

When `.codegraph/` exists, explore code first with `codegraph_explore` or
`codegraph explore "<file/symbol/question>"`. Name production paths to distinguish
upstream copies; returned source is already read. See
[lookup scopes](docs/README.md#code-lookup) for paths and missing/stale-index handling.
<!-- CODEGRAPH_END -->
