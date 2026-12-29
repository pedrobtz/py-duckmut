# Changelog

## 0.1.0 (unreleased)

The first release.

- `pytest --duckmut` changes the DuckDB queries that your tests run, and the views that they
  read, in one place at a time. It runs the tests again and lists each change that no test noticed,
  with its line and the tests that read it, and gives a score. Your tests and SQL files stay as
  they are.
- A query in a fixture, `setUp` or `setUpClass` is changed too, and judged by all tests that use the
  fixture. Statements that create or load tables stay as they are.
- 19 kinds of change, such as another kind of join, `>` to `>=`, `sum` to `avg`, a dropped
  condition or a window's `PARTITION BY` key, and an integer that is one more. Eight more kinds are
  off, because they gave almost only noise or are not measured yet: `--duckmut-with NAME` turns one
  on. Three are new: another column, another text, and `DESC` for `ASC`. See
  [what is changed and what is not](https://github.com/pedrobtz/py-duckmut/blob/main/docs/changes.md).
- Changes that cannot matter are left out if the query, the constraints of its tables or
  DuckDB's query plan proves it, also for queries that read CSV or Parquet files.
- `--duckmut-only` judges one view, query or change. `--duckmut-timeout` limits a query that a
  change makes slow. `--duckmut-fail-under` fails the run if the score is too low.
- Queries that are written only in the tests, such as one that checks a view, are left out and
  counted, so that the score is about the SQL of your project. `--duckmut-test-queries` judges
  them too.
- `--duckmut-accept` adds survivors that no test can notice to `duckmut-accepted.json`. Later runs
  leave them out, and say which entries are out of date. An entry is for one view, also if another
  has the same text.
- `--duckmut-since origin/main` judges only the queries and views that a pull request changed,
  and those that may have, such as all of them if a test file was deleted. A changed file that
  the tests did not use puts no query in doubt.
- A view that is made with `"CREATE VIEW v AS " + Path("v.sql").read_text()` has the file and line of
  `v.sql` in the report.
- `--duckmut-json` writes the result to a file. `--duckmut-record` only counts the changes.
- `pytest --duckmut -n 4` shares the work among processes, with pytest-xdist 3.2 or newer.
- Needs DuckDB 2.0.1, Python 3.11 and pytest 8.0, or newer. Tested on Linux, macOS and
  Windows, with Python 3.11 to 3.15.
