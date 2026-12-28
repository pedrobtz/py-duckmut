# CLAUDE.md

<!-- markdownlint-disable-next-line MD013 -->
This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`pytest-duckmut` (import name `pytest_duckmut`) is the pytest driver for
[`duckmut`](https://github.com/pedrobtz/duckmut), a planned DuckDB extension
that mutates queries. This repository also holds Layer A, a Python script
that mutates the parsed query without the extension.

The design for both repositories is in `duckmut`; see
[`.agents/design.md`](.agents/design.md) for the link. It outranks this file.
Don't copy its text here.

## Current state

Scaffolded 2026-12-28. The plugin has no code, and no pytest entry point.
**The work now is Stage 0** of the
[roadmap](https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md).
Its mutator and filters work; the query sets, the run and the verdict are still
to do. It is the Layer A kill
experiment on three query sets. Its exit criterion decides whether the
project continues, so don't build plugin code before it passes. The
maintainer still has to name their query set (§13, question 4).

## Commands

```sh
uv sync                  # install, including the dev group
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
uv build                 # sdist and wheel into dist/
uv run python -m layer_a.mutate q.sql --schema s.sql   # list a query's mutants
```

## Architecture

`layer_a/mutate.py` is Layer A, and is not part of the published package. Each
operator is a function that looks at one node of DuckDB's JSON tree and yields
replacements for it; everything else is shared. It needs DuckDB 2.x, whose
tree has a different layout from 1.x. DuckDB 2.x has no build for Python 3.10,
so on 3.10 those tests are skipped.

- `with_names_kept`: a changed column keeps its original name, or a test that
  looks up `sum(x)` by name would kill `avg(x)` without checking a value.
- `optimised_plan`: runs with statistics propagation off, or the plan, and so
  the equivalence filter, depends on the rows in the tables.

## Invariants that are easy to break

Fixed by the design, before any code:

- The driver reaches the extension only through the contract in §15, and
  stops with both version numbers if it does not support the one it finds.
- Mutation is on for the test body only, never for fixtures (§6).
- The plugin never downloads a binary itself; DuckDB's `INSTALL` does (§15).

## Definition of done

Tests, `ruff check` and `ruff format --check` pass, and a user-visible change
has a line under `## Unreleased` in `CHANGELOG.md`.
