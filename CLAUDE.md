# CLAUDE.md

<!-- markdownlint-disable-next-line MD013 -->
This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`pytest-duckmut` (import name `pytest_duckmut`) is a pytest plugin that
reruns tests against queries changed in one place, and lists the changes no
test noticed. It mutates the parsed query in Python and needs no DuckDB
extension. `layer_a/` holds the experiment that came first.

The design for both repositories is in `duckmut`; see
[`.agents/design.md`](.agents/design.md) for the link. It outranks this file.
Don't copy its text here.

## Current state

Scaffolded 2026-12-28. The plugin can list a suite's mutants (Stages 1 and 2),
and does not run them yet.
Stage 0, the Layer A kill experiment on three query sets, **passed on
2026-12-28**; the verdict is in design §11 and the evidence in
`layer_a/results/`. The plugin is now built in Stages 1 to 8 of the
[roadmap](https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md),
one pull request each.

## Commands

```sh
uv sync                  # install, including the dev group
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
uv build                 # sdist and wheel into dist/
uv run pytest --duckmut-record --duckmut-json out.json   # what a suite's tests read
uv run python -m pytest_duckmut.mutate q.sql --schema s.sql   # list a query's mutants
uv run python -m layer_a.run dbt tpch        # judge them; --check compares instead
uv run python -m layer_a.report --seed 20261230   # report.md, and new sample-*.md
uv run python -m layer_a.dbt_set             # compare the dbt harness with dbt
```

## Architecture

`src/pytest_duckmut/mutate.py` lists a query's mutants. Each operator is a
function that looks at one node of DuckDB's JSON tree (`tree.py`) and yields
replacements for it; everything else is shared. It needs DuckDB 2.x, whose
tree has a different layout from 1.x. DuckDB 2.x has no build for Python 3.10,
so on 3.10 those tests are skipped.

- `rules.py`: refuses a mutant that no data can tell from the original. It must
  be certain; in doubt the mutant is kept.
- `columns.py`: finds the table a column comes from and its declared constraints,
  for the rules. What it does not understand may be `NULL`.
- `OFF_BY_DEFAULT`: operators that are sound but mostly noise.
- `mutants(..., off=(), rules=False)`: everything, as Stage 0 had it. `layer_a/`
  calls it as `queries.every_mutant`, and `tests/test_evidence.py` checks the
  rules against Stage 0's results.

- `with_names_kept`: a changed column keeps its original name, or a test that
  looks up `sum(x)` by name would kill `avg(x)` without checking a value.
- `optimised_plan`: runs with statistics propagation off, or the plan, and so
  the equivalence filter, depends on the rows in the tables.

`plugin.py` has the options and hooks. It imports DuckDB and `record.py` only when
asked to record.

- `record.py`: during a test it only notes each query's text and the catalog as
  that connection sees it. Views are resolved and mutants listed after the last test.
- `calls.py`: the wrapper around each of DuckDB's functions. It calls the original
  from a line that has the caller's variables, for `SELECT * FROM df`. Every name in
  it is odd on purpose, since DuckDB can take a Python variable for a table.
- Never call `get_table_names()` or `execute()` on a test's connection while
  recording: the first can abort its transaction, the second drops the result being
  read. `Recorder.catalog` says when reading the catalog there is safe.

`layer_a/` is the experiment, and is not part of the published package. Its
committed results are evidence: never edit or regenerate them.

A query set is a module whose `load()` returns `queries.Query` objects, listed in
`run.SETS`. `Query.judge` runs its tests against one mutant. Results are in
`layer_a/results/`; `report.py` uses every set it finds there.

- `queries.CONFIG`: one DuckDB thread. With two, rows without an `ORDER BY`
  change order between runs, and so do verdicts.
- `dbt_set.py`: reads a dbt target directory, named by `DUCKMUT_DBT_TARGET`. Its
  docstring has the pinned project and the steps that make the directory.
- `public_set.py`: a pytest plugin, because that project's tests check rows in
  Python. It is not in `run.SETS`; its docstring has the commands. A full run
  takes four processes about a quarter of an hour.
- `nullness.py`: tells the reader of a survivor which columns are `NOT NULL`. It
  must never decide a verdict or remove a mutant; that is `rules.py`.
- `tpch_tests.py`: written before any mutant was run. Don't tune it afterwards.

## Invariants that are easy to break

Fixed by the design:

- Off means off: without its option, the plugin leaves DuckDB's methods
  untouched.
- Mutation is on for the test body only, never for fixtures. A view that a
  body reads is mutated wherever it was created (§6).
- Mutant names are the same in every process and run (§6).
- The rules that skip a mutant read declared constraints, never the rows in a
  table: weak test data must not hide a mutant (§7).

## Definition of done

Tests, `ruff check` and `ruff format --check` pass, and a user-visible change
has a line under `## Unreleased` in `CHANGELOG.md`.
