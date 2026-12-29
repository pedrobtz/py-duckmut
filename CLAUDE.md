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

Scaffolded 2026-12-28. The plugin lists a suite's mutants, runs them and reports
the survivors, in one process or with `pytest-xdist`. Stages 1 to 6 are done; Stage 7 makes
it ready to release as 0.1.0, which the maintainer starts. Stage 9, queries in fixtures, is done too. Stage 4's sample
of a new public project is in `layer_a/wowperf/`; it is evidence too, so don't edit it.
Stage 0, the Layer A kill experiment on three query sets, **passed on
2026-12-28**; the verdict is in design §11 and the evidence in
`layer_a/results/`. The plugin is now built in Stages 1 to 8 of the
[roadmap](https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md),
one pull request each. Stages 11, columns and text, and 12, queries written in tests, are done
too. Stage 11's sample is in `layer_a/stage11/`; it is evidence, so don't edit it.

## Commands

```sh
uv sync                  # install, including the dev group
uv run pytest            # tests; -n 4 is faster
uv build --clear && uv run --no-project tests/check_dist.py   # the packages and the README
uv run ruff check .      # lint
uv run ruff format .     # format
uv build                 # sdist and wheel into dist/
uv run pytest --duckmut-record --duckmut-json out.json   # what a suite's tests read
uv run pytest --duckmut --duckmut-only main.v   # judge a suite, or one view of it
uv run python -m pytest_duckmut.mutate q.sql --schema s.sql   # list a query's mutants
uv run python -m layer_a.run dbt tpch        # judge them; --check compares instead
uv run python -m layer_a.report --seed 20261230   # report.md, and new sample-*.md
uv run python -m layer_a.dbt_set             # compare the dbt harness with dbt
```

## Releasing

A merge to `main` publishes nothing. `release.yml` has two ways to start:

- **TestPyPI:** `gh workflow run release.yml --ref main`. It uploads, installs from TestPyPI and
  uses the package. TestPyPI takes each version once; for another try, use a version such as
  `0.1.0rc1`.
- **PyPI:** a pushed tag `v*`. The `pypi` job waits for the maintainer's approval.

Start neither until the maintainer says so. When they say "let's release", with or without a
version, that approves merging the release pull request and pushing the tag, nothing more:

1. **Check.** `main` is clean and up to date, and the latest `Full` run on it is green. If not,
   stop and report.
2. **Release pull request** `Release X.Y.Z`, from the branch `release-X.Y.Z`: set `version` in
   `pyproject.toml`, and the top heading of `CHANGELOG.md` to `## X.Y.Z (YYYY-MM-DD)`. Label it
   `full-ci`, wait for green, merge with a merge commit.
3. **Tag** that merge commit: `git tag -a vX.Y.Z -m "pytest-duckmut X.Y.Z"`, then
   `git push origin vX.Y.Z`.
4. **Approval.** Give the maintainer the URL of the run. Never approve it for them.
5. **Verify.** Install `pytest-duckmut==X.Y.Z` from PyPI in a clean environment and run
   `tests/check_wheel.py`, copied out of the repository. Look at the GitHub release, which the
   workflow made.
6. **Next version.** A pull request sets `X.Y.(Z+1).dev0` and adds `## Unreleased` at the top of
   `CHANGELOG.md`. Close the version's issue.

Never move or delete a tag, and never upload a version again. If a run fails before PyPI has the
files, stop and ask. After that, fix it with the next version.

## Architecture

`src/pytest_duckmut/mutate.py` lists a query's mutants. Each operator is a
function that looks at one node of DuckDB's JSON tree (`tree.py`) and yields
replacements for it; everything else is shared. It needs DuckDB 2.x, whose
tree has a different layout from 1.x. The lower bound is 2.0.1 because 2.0.0 gives no plan
for some queries with a join, which weakens the equivalence filter, and cuts comments off
the statements of a script, which loses a view's file.

CI: `ci.yml` is quick and runs on each pull request. `full.yml` has every system, Python and
the lowest and newest dependencies; it runs on `main`, weekly, by dispatch and on a pull
request with the label `full-ci`. `release.yml` publishes, see [Releasing](#releasing). macOS and Windows get one job each, for all Pythons.

- `rules.py`: refuses a mutant that no data can tell from the original. It must
  be certain; in doubt the mutant is kept.
- `joins.py`: the rule for joins whose added rows the same `SELECT` drops. That a condition
  is never true for `NULL` is not enough: a cast that fails on an added row makes only the
  mutant raise, so the types must be known too.
- `columns.py`: finds the table a column comes from and its declared constraints,
  for the rules. What it does not understand may be `NULL`.
- `swaps.py`: another column and another text. They need types (`Kinds`), so they get more than the
  tree; `NEED_KINDS` names them. A new function whose text argument is a value goes in its lists.
- `OFF_BY_DEFAULT`: operators that are sound but mostly noise. `order_reverse` is on and
  `query_order_reverse` is off: they are one change in two places, split because of Stage 11's labels.
- The suites in `tests/` have columns of different types, so that `column_swap` adds nothing to
  what they count.
- `mutants(..., off=(), rules=False)`: everything, as Stage 0 had it. `layer_a/`
  calls it as `queries.every_mutant`, and `tests/test_evidence.py` checks the
  rules against Stage 0's results. `queries.LATER` keeps out the operators that
  came after Stage 0; a new operator belongs there too.
- Don't add a mutant that an old operator makes in another form: `constant` gives one
  neighbour of a bound because `comparison` gives the other. If two make the same SQL,
  the first names it, so new operators go last in `OPERATORS`.
- `tests/faults/` has ten faults that real projects fixed, and `tests/test_faults.py` which
  mutant brings each back. A miss stays a miss until an operator catches it: don't exchange
  a fault, or fit an operator to one.

- `with_names_kept`: a changed column keeps its original name, or a test that
  looks up `sum(x)` by name would kill `avg(x)` without checking a value.
- `optimised_plan`: runs with statistics propagation off, or the plan, and so
  the equivalence filter, depends on the rows in the tables.
  It takes out only the positions in the text. Aliases and table indexes stay: of the 3,400
  changes of Stage 0's queries, none differs only in those.

`plugin.py` has the options and hooks. It imports DuckDB and the modules below only
with `--duckmut` or `--duckmut-record`.

- `record.py`: during a test it only notes each query's text and the catalog as
  that connection sees it. Views are resolved and mutants listed after the last test.
- `fixtures.py`: a query in a fixture belongs to a `Setup`, one time that the fixture ran.
  `Recorder.settle` gives it to each test that used that one. pytest does not say so for a kept fixture
  that asked for another by name, nor for a test that asks through the `request` that a fixture has
  kept, so `Fixtures.follow` listens for as long as that `request` lives. A failing setup is a kill only if a
  fixture that the test used until then ran the change; a failing teardown never is, because
  one of a wide scope fails in whichever test comes last.
- `Recorded.tests` also counts how often each place (a test's body, a fixture) ran the query in
  the suite's own run, and `Change.ran_again` compares: the original must run as often in each place, and a
  change at least once. If not, the test can still kill, but nothing survives by it.
- `Recorder.reads` finds the `SELECT` in a statement that writes, and says with `known` whether
  that is all it reads. If not, or for text given to a relation's method, no change of a view
  that the text names may survive.
- `names.py`: which views and macros a text names, and `uses_session`: DuckDB puts the values of
  variables, settings and the clock in a plan, so then no mutant is equivalent by plan.
- `calls.py`: the wrapper around each of DuckDB's functions. It calls the original
  from a line that has the caller's variables, for `SELECT * FROM df`. Every name in
  it is odd on purpose, since DuckDB can take a Python variable for a table.
- Never call `get_table_names()` or `execute()` on a test's connection while
  recording: the first can abort its transaction, the second drops the result being
  read. `Recorder.catalog` says when reading the catalog there is safe.

- `sources.py`: the lines and `.sql` file of a query or view. It leaves out what is
  not certain.
- `change.py`: puts one changed query or view in the text of each call. A view is
  written out in the statements that read it, never replaced in the catalog.
  `Change.missed` says that a test may have read the original.
- `files.py`: DuckDB cannot write out the plan of a query on a file. Here each file is an
  empty table, on a cursor of the test's connection. If something could mean something
  else there, it is an error, and no mutant is dropped.
- `judge.py`: reruns the tests. Before and after a query's mutants, its tests run with
  the original put in place of itself, so that a verdict is about the change and not
  about how it was made. Every fixture is torn down after each mutant.
- A mutant that DuckDB refuses is invalid only where the original did bind: a test may first meet
  a missing table. A test that skips or xfails with a change is no proof either way.
- `threads.py`: one DuckDB thread while tests are judged, also when they run with nothing
  changed. The suite's own run and `--duckmut-record` keep the suite's setting.
- `workers.py`: the same with `pytest-xdist`. Workers send what they recorded, the
  controller joins it, lists the mutants and deals them out in pieces. Each piece runs the
  original before and after its mutants, and `Judge.join` gives the verdicts, also without
  workers. It uses a channel of its own and one private name of xdist, `_active_nodes`.
- `choice.py`: which changes a run judges, after `--duckmut-only`, `--duckmut-since` and the accepted
  ones. With pytest-xdist only the controller chooses, and sends the choice to the workers.
- `writers.py`: at each call it follows the query back, in the running code, to where a test wrote it.
  That a test has the same text is no proof, since it can be what the project should make. Nor is the
  call stack: a test can run what the project built. What it does not understand is judged.
- `texts.py`: which files have a text, for `--duckmut-since` too, and whether one that a test wrote is
  also in the project. An f-string fits by
  its parts, one after the other: no regular expression with a `.*` for each gap, which can take for ever.
- The suites in `tests/` write their queries in the test file, so they run with `JUDGE` from
  `tests/test_mutate.py`, which has `--duckmut-test-queries`.
- `accepted.py`: `duckmut-accepted.json`. People write in it, so what is there stays, and a new file takes
  its place only when it is complete. A name is not enough for a match: two views can have one text.
- `since.py`: what git says changed, and the files that a query belongs to. `Origins` notes the call
  stack of each query, only with `--duckmut-since`. If it is not known where a text comes
  from, the query is judged if a changed file can have had a part in it.
- `opened.py`: which files Python opened during the tests, to know that. In doubt it says so.
- `report.py`: the text and the JSON.
- A mutant survives only if each test that read it passed, and is known to have read
  the change. In any doubt it is "not judged", with the reason.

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
- Mutation is on for the body of a test and for the setup of its fixtures, never for a teardown
  or on import. In a fixture only a `SELECT` is touched: what creates or loads tables stays, also
  when it reads a view (§6). A view that is read is mutated wherever it was created.
- Mutant names are the same in every process and run (§6).
- The rules that skip a mutant read declared constraints, never the rows in a
  table: weak test data must not hide a mutant (§7).

## Definition of done

Tests, `ruff check` and `ruff format --check` pass, and a user-visible change
has a line in `CHANGELOG.md` under the version to come: what a user gets, not how it was made.

`README.md` is short and for users; `docs/user_guide/reference.md` and `docs/user_guide/changes.md`
have the rest. The three are the website, <https://pedrobtz.github.io/py-duckmut/>, that
`.github/workflows/docs.yml` builds with great-docs and Quarto, and publishes from `main`. To see it:
`uv run --group docs great-docs build`, then open `docs/_site/index.html`. A new page also goes into
`docs/great-docs.yml` and into the workflow's list of pages.
`tests/check_dist.py` runs each command in the README and compares the output that it shows, so
change that by hand from its message. `tests/test_docs.py` compares the names of options and
operators with the code. Links in the README are whole URLs, because PyPI shows it too.
