# SIN-Code-IBD-Tool — Agent-Engineering Hints

## What it does (1 sentence)
Intent-Based Diffing — semantic code diff that parses Python source into ASTs, walks them recursively, and reports structural changes ("function added", "parameter removed", "class renamed", "import changed") instead of raw line deltas.

## Stack
- Language: Python
- Version: 0.1.0
- Test count: 5 tests
- CLI: `ibd` with 1 subcommand (`diff`)

## When to use
- Code review / changelog generation where line-level `git diff` is too noisy.
- Refactoring verification — confirm that a rename/extract did not also change behavior.
- Pre-commit hook to flag accidental API breakage (function deletion, parameter removal, return-type change).

## Boundaries
- Do NOT add language support beyond Python without a new test fixture per language — `differ.py` is single-language by design.
- Do NOT bypass the `Differ` API — `cli.py` is a thin wrapper; logic belongs in `differ.py`.
- Always keep change-type strings stable ("function_added", "parameter_removed", …) — downstream consumers grep for them.
- Always preserve `.doc.md` companions next to each `.py` (CoDocs convention).

## Key files
- `src/ibd/differ.py` — core AST-walk diff engine (the heart of the tool).
- `src/ibd/cli.py` — Typer CLI (single `diff` command, JSON / text output).
- `tests/test_differ.py` — 5 behavioral tests covering parameter, class-rename, import, and nested-function changes.
- `tests/fixtures/` — before/after Python file pairs used by the tests.

## Verification
- `pytest tests/ -v` — all 5 tests pass.
- `ibd --help` — prints help with the `diff` subcommand.
- `ibd diff tests/fixtures/<before>.py tests/fixtures/<after>.py` — smoke test against a fixture pair.
