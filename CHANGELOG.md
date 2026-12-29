# Changelog

## Unreleased

- Needs DuckDB 2.0.1 or newer and Python 3.11 or newer. Tested on Linux, macOS and Windows,
  with Python 3.11 to 3.15, pytest 8.0 to 9.2 and pytest-xdist 3.2 to 3.9.
- On Windows: a temporary folder in a query is recognised when it is written with two
  backslashes, as `repr()` writes a path, so its mutants keep their names between runs; a
  database that another process has open is recognised in any language of the system; and
  the files of a rerun are removed also if a test still had them open when it ended.
- A `.sql` file is found for a statement that has the line ends of Windows.
- `python -m pytest_duckmut.mutate` prints a query with any characters to a file or pipe.
- With `pytest-xdist`, `-x` no longer loses what the tests read if a worker needs a moment to
  send it.
- A changed join is left out if a later `INNER JOIN` condition or the `WHERE` always drops the
  rows that it adds or loses, because it compares one of their missing columns, which are
  `NULL`. It is kept if the query could fail with the other join, or if that is not certain.
- `--duckmut` and `--duckmut-record` work with `pytest-xdist`. The changes are shared among
  the workers, with the same verdicts as without them. A worker that dies leaves the change
  that it was trying as not judged.
- A test that fails because another process has its DuckDB file open no longer counts as
  having noticed a change.
- A view over a file in pytest's temporary folder has its lines, also when several tests
  create it.
- The JSON has a new key, `lost`: the tests of a worker that died before it could say what
  they read. It is empty without `pytest-xdist`.
- `=` to `IS NOT DISTINCT FROM`, and `<>` to `IS DISTINCT FROM`, are no longer made unless
  asked for with `python -m pytest_duckmut.mutate --all`. No test of any project tried
  so far noticed one, and none of the 11 that were read pointed at a gap in the tests.
- `--duckmut` removes the files that a rerun leaves in pytest's temporary folder. A suite
  whose tests each make a database file could fill the disk.
- New changes: the bounds of a window's frame, a dropped `PARTITION BY` key, `lag` or
  `lead`, a dropped `QUALIFY` condition, the direction of an `ASOF` join, and an integer
  constant that becomes one more or one less. The names of the other changes stay the
  same. `ROWS` or `RANGE`, and `rank`, `dense_rank` or `row_number`, are listed only by
  `python -m pytest_duckmut.mutate --all`, since they matter only where rows tie.
- A changed join is left out if a declared foreign key shows that every row has its match,
  now for each pair of join types and not only for `LEFT JOIN` to `INNER JOIN`.
- Changes that can never matter are also found in queries and views that read CSV or
  Parquet files.
- `--duckmut` scores a suite: it changes each query and view that the tests read in one
  place at a time, reruns the tests that read it, and lists the changes that no test
  noticed. `--duckmut-only` limits the run, `--duckmut-timeout` stops a test that takes
  too long, and `--duckmut-fail-under` sets the exit status from the score. Tests are
  judged on one DuckDB thread, so that the same suite gets the same verdicts.
- `--duckmut-record` gives a view's changes the lines of its `CREATE VIEW` statement, and
  names the `.sql` file that has it. A query on a file in pytest's temporary folder keeps
  its mutants' names between runs, and a view that each test makes over a file of its own
  counts as one view.
- `--duckmut-record` lists the mutants of the queries that each test runs and of
  the views they read, and counts what cannot be mutated, by reason. It mutates
  nothing. `--duckmut-json FILE` also writes the list to a file.
- The mutator is part of the package. It leaves out mutants that the query and
  its tables' declared constraints show to be equivalent, and no longer adds a
  `DISTINCT` or drops a `GROUP BY` key unless asked to. An argument such as
  `header = true` in `read_csv()` is no longer taken for a comparison.
