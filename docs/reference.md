# Reference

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
| `--duckmut-timeout SECONDS` | Stop DuckDB if a test takes this much longer with a change than without. The default is 10. It cannot stop Python code: if a change makes a loop in your test or program endless, the run hangs. |
| `--duckmut-fail-under PERCENT` | Fail if the score is lower, or if nothing could be judged. |
| `--duckmut-json FILE` | Also write the result to a file. |

The other options of pytest work as always. For example, `pytest --duckmut tests/test_orders.py`
uses only the tests of that file, and `-v` prints the SQL of each survivor. If pytest stops
early, as with `-x` after a failure, no change is judged.

The exit status is that of your suite. Only `--duckmut-fail-under` adds a reason to fail.

## The score

The score is the share of judged changes that a test noticed: killed, query error and timeout,
divided by those and the survivors. Invalid, equivalent and not judged changes do not count.

## Not judged

A change survives only if every test that read the query passed, and duckmut is sure that each of
them read the changed one. If not, the change is "not judged". The most common reasons:

- **It did not run the query again.** The text of the query differs from run to run, or the result
  is kept between tests.
- **It may also read the view in a way that duckmut cannot change**, such as through a macro,
  in a `PIVOT` without an `IN` list, or in the text given to a relation's `filter()`.
- **It skips or fails as expected because of the change**, with `pytest.skip()`, `pytest.xfail()` or the
  mark `xfail`. It noticed something, but your suite would still pass.
- **It fails when duckmut only writes the same query in another way.** For example, the test checks the text
  of the query.
- **A fixture, setUp or tearDown failed**, and not because of the change as far as duckmut can tell. If
  a fixture or `setUp` fails after the changed query ran in a fixture, the change was noticed. A
  failure after the `yield` of a fixture or in `tearDown` is never used as a result.
- **None of its tests can be used**, because they fail with nothing changed.

## Queries in fixtures

A `SELECT` that runs in a fixture, `setUp`, `setUpClass` or the like is changed as one in the body of a
test. All tests that use the fixture judge it, also through another fixture, and also if it was set
up for an earlier test.

Statements that create or load tables are left alone. But duckmut cannot know what a fixture does with
the rows of a `SELECT`. If it only prepares data with them, as with `SELECT max(id)` before an
`INSERT` or with `con.sql("SELECT ...").create("orders")`, the `SELECT` is changed all the same, and a
survivor there says little about your tests.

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
your suite gives the same results in both.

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
| `not_mutated` | A list of statements that were not changed, each with `reason`, `sql` and `count`. |
| `lost` | Tests of a worker that died before it could say what they read. |
| `score` | The score in percent, or `null` if no change was judged. |
| `counts` | The number of changes by verdict. A verdict that did not occur is not there. |
| `left_out` | The tests that were left out, each with the reason. |

An entry of `recorded` has `view` (its name, or `null` for a query), `sql`, `file` (the `.sql` file,
or `null`), `tests`, `mutants` and `not_used` (tests that could not be used for this query, with
the reason). A mutant is one change:

| Key | |
| --- | --- |
| `name` | The code in brackets in the report. It stays the same from run to run, until the query changes. |
| `family`, `operator` | The kind of change, as in [the list](changes.md). |
| `change` | The change in words, such as `LEFT JOIN -> INNER JOIN`. |
| `line` | The line in `file`, or in the query if there is no file; `null` if it is not known. |
| `verdict` | `killed`, `query error`, `timeout`, `survived`, `invalid`, `equivalent` or `not judged`. Not there if `--duckmut-only` left the change out. |
| `reason` | Why it was not judged. |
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
