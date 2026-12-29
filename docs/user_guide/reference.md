---
title: Reference
---

`pytest --duckmut` does this:

1. It runs your tests as usual, and notes which queries each test runs and which views they read.
2. It lists the changes that it can make to each query and view.
3. It runs those tests once more with nothing changed. A test that fails now is left
   out, and the report names it.
4. For each change it runs only the tests that read the changed query or view, and stops at the
   first that fails, unless it failed because of an error from DuckDB.

Without `--duckmut` or `--duckmut-record` the plugin does nothing and leaves DuckDB alone.

## Options

| Option | |
| --- | --- |
| `--duckmut` | Run the tests, then change the queries and report what the tests noticed. |
| `--duckmut-record` | Instead of `--duckmut`: run the tests once and only count the changes. With `--duckmut-json`, list them. |
| `--duckmut-only NAME` | Judge only the view of this name, or the one change of this name (the code in brackets). If there is neither, judge the queries that contain this text. It does not take the name of a file. Can be given more than once. |
| `--duckmut-since REF` | Judge only the queries and views that [changed](#only-what-changed) since the last commit that `HEAD` shares with `REF`, such as `origin/main`. |
| `--duckmut-test-queries` | Also judge the queries that are [written only in the tests](#queries-written-in-tests). |
| `--duckmut-accept` | Add the changes that survive to `duckmut-accepted.json`, so that [later runs leave them out](#accepted-changes). |
| `--duckmut-with NAME` | Also make the changes of this kind, which is [off by default](changes.md#off-by-default), such as `ranking`. Can be given more than once. |
| `--duckmut-timeout SECONDS` | Stop DuckDB if a test takes this much longer with a change than without. The default is 10. It cannot stop Python code: if a change makes a loop in your test or program endless, the run hangs. |
| `--duckmut-fail-under PERCENT` | Fail if the score is lower, or if nothing could be judged. It does not fail if there was nothing to judge because of `--duckmut-since` or because all is accepted. It does fail if all queries are left out because they are written in the tests. |
| `--duckmut-json FILE` | Also write the result to a file. |

The other options of pytest work as always. For example, `pytest --duckmut tests/test_orders.py`
uses only the tests of that file, and `-v` prints the SQL of each survivor. If pytest stops
early, as with `-x` after a failure, no change is judged.

The exit status is that of your suite. Only `--duckmut-fail-under` adds a reason to fail.

## The score

The score is the share of judged changes that a test noticed: killed, query error and timeout,
divided by those and the survivors. Invalid, equivalent, accepted and not judged changes do not count.

The score covers only queries that your tests ran, and views that they read. A `SELECT` in a statement
that writes, such as `CREATE TABLE ... AS`, is not in it either. If your tests run any, the report has a
line for them under "Not mutated, by reason".

## Not judged

A change survives only if every test that read the query passed, and duckmut is sure that each of
them read the changed one. If not, the change is "not judged". The most common reasons:

- **It did not run the query again.** The text of the query differs from run to run, or the result
  is kept between tests. This counts for each place: if a fixture runs the query again and the body
  of the test uses a kept result, the test is no proof. Nor is it if one place runs the query less
  often than in your suite, with nothing changed. Such a test can still notice a change.
- **It may also read the view in a way that duckmut cannot change**, such as through a macro,
  in a `PIVOT` without an `IN` list, or in the text given to a relation's `filter()`.
- **It skips or fails as expected because of the change**, with `pytest.skip()`, `pytest.xfail()` or the
  mark `xfail`. It noticed something, but your suite would still pass.
- **It fails when duckmut only writes the same query in another way.** For example, the test checks the text
  of the query.
- **A fixture, setUp or tearDown failed**, and not because of the change as far as duckmut can tell. If
  a fixture or `setUp` fails after the changed query ran in a fixture, the change was noticed. A
  failure after the `yield` of a fixture or in `tearDown` is never used as a result.
- **DuckDB refuses the changed query in each of its tests, at least once.** See below.
- **None of its tests can be used**, because they fail with nothing changed.

DuckDB can refuse a changed query in one test and not in another, for example if only one of them has a
table with the other column. That says nothing about the rows, so the first test does not count for this
change, neither as noticed nor as passed. The other tests decide. If DuckDB refuses the query
wherever it runs, the change is invalid. An error from the rows, such as a cast that fails, does count.

## Queries in fixtures

A `SELECT` that runs in a fixture, `setUp`, `setUpClass` or the like is changed as one in the body of a
test. All tests that use the fixture judge it, also through another fixture, and also if it was set
up for an earlier test.

Statements that create or load tables are left alone. But duckmut cannot know what a fixture does with
the rows of a `SELECT`. If it only prepares data with them, as with `SELECT max(id)` before an
`INSERT` or with `con.sql("SELECT ...").create("orders")`, the `SELECT` is changed all the same, and a
survivor there says little about your tests.

## Queries written in tests

A test often checks a view with a query of its own:

```python
rows = con.execute(f"SELECT total FROM sales WHERE day = '{DAY}'").fetchall()
```

To change this query says little about the SQL of your project. So duckmut leaves it out, and the
report says how many there are. The view `sales` is judged as always.

A query is left out only if its text is in a test file that pytest collected, or in a
`conftest.py`, and in no other `.py` or `.sql` file below pytest's root directory. White space does not matter. If
duckmut is not sure, it judges the query:

- An f-string counts as the text of the test if its fixed parts have at least two words that are not
  SQL, such as a table and a column. What is put in must be a plain value, such as a name or a
  date, or be written in the tests too.
- A text that the test puts together with `+`, `%`, `.format()` or `join()` does not count.
- A text that the test compares with `==` or `in` does not count: it can be what your code should make.
- If an f-string or a template in another file can make the same text, the query is judged.
- A helper module of the tests is another file. So is a test file that is not part of this run.

The same holds for a query in a fixture: one that is written there is left out, and one that the
fixture reads from a `.sql` file or that your code runs is judged.

A view is always judged, also if a test creates it. So is a query that `--duckmut-only`
names or finds by its text. To judge all, use `--duckmut-test-queries`.

## Accepted changes

Some changes survive although your tests are good, and come back in every run. When you have read
one, accept it by its name, the code in brackets:

```sh
pytest --duckmut --duckmut-only b92f7b345427 --duckmut-accept
```

This adds it to `duckmut-accepted.json` in pytest's
[root directory](https://docs.pytest.org/en/stable/reference/customize.html), if it survives in that run. Without
`--duckmut-only` it adds all survivors of the run.

```json
{
  "accepted": [
    {
      "name": "b92f7b345427",
      "operator": "join_type",
      "change": "LEFT JOIN -> INNER JOIN",
      "query": "SELECT c.name, sum(o.amount) AS total FROM customers AS c...",
      "file": "totals.sql",
      "reason": "Each customer has an order: the import refuses others."
    }
  ]
}
```

- Commit the file. Write the `reason` by hand; duckmut keeps it, and any other key that you add.
- Each run with `--duckmut` reads the file. It does not run the changes that are in it, counts them as
  "accepted" and leaves them out of the score.
- To judge a change again, delete its entry.
- If a query changes, its changes get new names and are judged again. The report then lists the
  old entries as out of date, and you can delete them: duckmut never removes one. It can only know
  this if the whole suite runs, so not with a path, `-k`, `--duckmut-only` or
  `--duckmut-since`. An entry of a kind that is off by default is only listed in a run with its
  `--duckmut-with`.

## Only what changed

`--duckmut-since REF` asks git for the files that changed since the last commit that `HEAD` and `REF`
have in common, as a pull request shows them. Changes that are not committed and new files that
git does not ignore count too. A query or view is judged if one of these files changed:

- its `.sql` file, or a file that has its whole text;
- the file of a test that reads it, a `conftest.py` for that test, or a file with one of its fixtures;
- a Python file of the repository whose code ran it or created the view: all that were on the
  call stack at that moment.

duckmut may not know where the text of a query was written, such as when Python code puts it together.
Then it is judged if any file changed, except `.md` and `.rst` files. The report says how many
these are.

All tests that read such a query judge it, also those that did not change. The whole suite still runs
once. A changed table, data file or view does not count as a change of the queries that read it.

Git must know enough of the history. In GitHub Actions, `actions/checkout` gets only the last commit
unless you set `fetch-depth: 0`. If the common commit is missing, the run stops with an error
before the tests.

## Your tests run many times

- Each change gets new fixtures of every scope, also those of a session. A slow session
  fixture is slow once per change.
- duckmut writes nothing to your database. But your tests do what they always do, once per change: a
  test that adds rows to a fixed database file adds them each time. Use pytest's `tmp_path`
  or a database in memory.
- If a test calls `pytest.exit()` because of a change, the whole run ends there. The changes that
  were not tried yet are not judged.
- After the first run, DuckDB gets one thread. Then rows without an `ORDER BY` come in the same
  order each time, and the same suite gets the same result. A test that needs more
  threads is left out.

## Parallel runs

With [pytest-xdist](https://pytest-xdist.readthedocs.io) 3.2 or newer, `pytest --duckmut -n 4` shares
the changes among four workers. The report and the exit status are the same as without workers, if
your suite gives the same results in both. Only the numbers under "Not mutated, by reason" can be
higher. They count how often a statement ran, and each worker imports your test files and sets up
its own fixtures of a session or module.

- A test can run in two workers at the same time, also with `--dist loadgroup` or `loadfile`.
  So it must keep its files in `tmp_path`, and share no server or fixed path. If a test finds
  its DuckDB file open in another worker, that is not used as a result. duckmut cannot see
  other clashes, and may take them for a noticed change.
- If a worker dies, the change that it was trying is not judged, and another worker does the
  rest. If a worker dies during the first run, no change is said to survive, because the tests
  that it had run might have noticed.
- Each worker runs the tests once more with nothing changed, so more workers do not make that
  part shorter.

## The JSON file

`--duckmut-json FILE` writes one object. A later version may add keys. If one is removed or
changes its meaning, the changelog says so.

| Key | |
| --- | --- |
| `recorded` | A list with one entry for each query and view that the tests read. |
| `not_mutated` | A list of statements that were not changed, each with `reason`, `sql` and `count`, which says how often it ran. The `reason` is the text in the report, such as "not a SELECT". |
| `lost` | Tests of a worker that died before it could say what they read. |
| `score` | The score in percent, or `null` if no change was judged. |
| `counts` | The number of changes by verdict. A verdict that did not occur is not there. |
| `left_out` | The tests that were left out, each with the reason. |
| `out_of_date` | The names in `duckmut-accepted.json` that fit no change any more, as far as this run can know. |

An entry of `recorded` has `view` (its name, or `null` for a query), `sql`, `file` (the `.sql` file,
or `null`), `in_tests` (whether it is a query that is
[written only in the tests](#queries-written-in-tests)), `tests`, `mutants` and `not_used` (tests that could not be used for this query, with
the reason). A mutant is one change:

| Key | |
| --- | --- |
| `name` | The code in brackets in the report. It stays the same from run to run, until the query changes. |
| `family`, `operator` | The kind of change, as in [the list](changes.md). |
| `change` | The change in words, such as `LEFT JOIN -> INNER JOIN`. |
| `line` | The line in `file`, or in the query if there is no file; `null` if it is not known. |
| `verdict` | `killed`, `query error`, `timeout`, `survived`, `invalid`, `equivalent`, `accepted` or `not judged`. Not there if the change was left out: by `--duckmut-only` or `--duckmut-since`, or because its query is written in the tests. |
| `reason` | Why it was not judged, or the reason in `duckmut-accepted.json`. |
| `sql` | The changed query, if it survived. |

There are only `recorded`, `not_mutated` and `lost`, and no verdicts, with `--duckmut-record`,
and if pytest stops before all tests have run, as with `-x` after a failure. If you stop the run
later, while changes are judged, all keys are there, and the rest is "not judged".

## The changes of one query

This lists the changes of a file with one `SELECT`, without any test:

```sh
python -m pytest_duckmut.mutate totals.sql --schema tables.sql --sql
```

| Option | |
| --- | --- |
| `--schema FILE` | Run the SQL in this file first, such as `CREATE TABLE`. Then each change also gets `invalid`, `equivalent` or `run`, which means that tests would have to tell. |
| `--sql` | Also print the changed query. |
| `--all` | Add the kinds that are off by default and the changes that duckmut knows to be pointless. |
