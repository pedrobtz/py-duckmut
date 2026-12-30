# Changelog

## Unreleased

## 0.2.0 (2026-12-30)

Five new kinds of change, made because of real mistakes that 0.1.0 missed or imitated only in part.
Four are on by default, so the score of your project can change with this version.

- `group_distinct_drop` drops a `GROUP BY` in a query without aggregates, where it does the same as
  a `DISTINCT`.
- `join_swap` joins two tables by two other columns, such as by the date and not by the id. Only for
  a join with one condition.
- `day_shift` moves the first or last day of a range by one, such as `< '2026-01-03'` to
  `<= '2026-01-02'` for a timestamp. Only for days that are written in the query.
- `or_drop` drops one alternative of an `OR`.
- `count_column` makes `count(*)` count the values of a column. It is off by default, because it
  gave almost only noise: `--duckmut-with count_column` turns it on.

## 0.1.0 (2026-12-29)

The first release.

- `pytest --duckmut` changes the DuckDB queries that your tests run, and the views that they
  read, in one place at a time. It runs the tests again and lists each change that no test noticed,
  with its line and the tests that read it, and gives a score. Your tests and SQL files stay as
  they are.
- A query in a fixture, `setUp` or `setUpClass` is changed too, and judged by all tests that use the
  fixture. Statements that create or load tables stay as they are.
- 22 kinds of change, such as another kind of join, `>` to `>=`, `sum` to `avg`, a dropped
  condition or a window's `PARTITION BY` key, an integer that is one more, another column of the
  same type, another text, and `DESC` for `ASC` in a window. Six more kinds are off, because they
  gave almost only noise: `--duckmut-with NAME` turns one on. See
  [what is changed and what is not](https://pedrobtz.github.io/py-duckmut/user-guide/changes.html).
- Changes that cannot matter are left out if the query, the constraints of its tables or
  DuckDB's query plan proves it, also for queries that read CSV or Parquet files. Where a part
  stands in the text of the query makes no difference to this.
- A `SELECT` in a statement that writes, such as `CREATE TABLE ... AS SELECT`, is not checked. The
  report and the JSON file say so on a line of its own.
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
