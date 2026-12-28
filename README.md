# pytest-duckmut

A pytest plugin for mutation testing of queries that run on DuckDB. It
reruns your tests against queries changed in one place, such as a join type,
a comparison or a window's `PARTITION BY`, and lists the changes that no test noticed.

**Status: early.** The package is not on PyPI. It needs DuckDB 2.x, and does not
work with `pytest-xdist` yet. See the
[design](https://github.com/pedrobtz/duckmut/blob/main/.agents/design.md) and
[roadmap](https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md).

## Use

```sh
pytest --duckmut
```

This runs your suite once and notes which queries each test runs and which views
they read. Then it changes each query and view in one place at a time, reruns only
the tests that read it, and reports what they noticed:

```text
view main.totals: 4 survived
  sql/orders.sql:9: sum() -> avg()  [632e40555a5d]
  sql/orders.sql:11: LEFT JOIN -> INNER JOIN  [7833aacd56fb]
  sql/orders.sql:11: LEFT JOIN -> RIGHT JOIN  [a51d00522adb]
  sql/orders.sql:11: LEFT JOIN -> FULL JOIN  [860629876a98]
  Tests that read it and passed:
    test_orders.py::test_totals

Score: 33.3%, 2 of 6 changes were noticed
     2  killed       a test failed
     0  query error  a test failed because DuckDB raised an error
     0  timeout      a test ran for too long, or out of memory
     4  survived     every test passed
```

A change that survived is one that no test noticed. Here, every customer in the test
data has exactly one order that counts, and every order has a customer, so neither the
kind of join nor `sum` matters. With a customer who has no order, one who has two, and
an order without a customer, all four would be noticed.

The report also names the changes that could not be judged and the tests that had to
be left out, with the reason. Your database and your tests' own results stay as they
are.

After your suite's own run, DuckDB gets one thread, so that rows without an `ORDER BY`
come in the same order each time and the same suite gets the same verdicts. A test that
needs more threads is left out.

| Option | |
| --- | --- |
| `--duckmut-only NAME` | Judge only this view or this one change (the name in brackets), or else the queries that contain this text. Can be given more than once. |
| `--duckmut-fail-under PERCENT` | Fail if the score is lower, or if nothing could be judged. Without it, survivors do not fail the run. |
| `--duckmut-timeout SECONDS` | Stop a test that takes this much longer with a change than without. The default is 10. |
| `--duckmut-json FILE` | Also write everything to a file. |
| `--duckmut-record` | Instead of `--duckmut`: only list the changes. |

Each change gets new fixtures of every scope, so a slow session fixture is slow once
per change. Only the queries that run in a test's body are changed, not those of its
fixtures; a view that the body reads is, wherever it was created.

### Limits

- Some changes can never matter, and DuckDB's query plans show many of them, also for
  queries and views that read CSV or Parquet files. They show less for a query that
  reads another kind of file or a Python variable, or whose connection has temporary
  tables, macros or variables of its own. There, changes that no test can notice are
  listed as survivors, and lower the score.
- Constants change only if they are integers, not decimals, dates or text.
- A test that relies on the order of rows without an `ORDER BY` can fail because a change
  gives another order. That counts as noticed, the same way in each run.
- One thread often gives rows in the order in which they were stored. So a dropped
  `ORDER BY` can survive although a test compares the order.
- The order can still differ between runs if the database's settings are locked or
  `external_threads` is above 1, so that the number of threads cannot be set, or if one
  string sets `threads` and then runs a query.

## License

MIT
