# pytest-duckmut

Do your tests notice when a DuckDB query is wrong? `pytest-duckmut` changes your
queries in one place at a time, such as `LEFT JOIN` to `INNER JOIN` or `>` to `>=`, and runs
your tests again. If the tests still pass, it lists the change: a mistake like that
could be in your query, and no test would tell you. This is called mutation testing.

It is a [pytest](https://docs.pytest.org) plugin. You do not change your tests or your SQL.

## Install

```sh
pip install pytest-duckmut
```

It needs Python 3.11, DuckDB 2.0.1 and pytest 8.0, or newer versions of them. It is tested on
Linux, macOS and Windows.

## Example

A query, in `totals.sql`:

```sql
SELECT c.name, sum(o.amount) AS total
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
GROUP BY c.name
ORDER BY total DESC
```

A test for it, in `test_totals.py`:

```python
from pathlib import Path

import duckdb


def test_totals():
    con = duckdb.connect()
    con.execute("CREATE TABLE customers (id INTEGER, name VARCHAR)")
    con.execute("CREATE TABLE orders (customer_id INTEGER, amount INTEGER)")
    con.execute("INSERT INTO customers VALUES (1, 'Ana'), (2, 'Ben')")
    con.execute("INSERT INTO orders VALUES (1, 30), (2, 20)")
    rows = con.execute(Path("totals.sql").read_text()).fetchall()
    assert rows == [("Ana", 30), ("Ben", 20)]
```

The test passes. How much does it check? Add `--duckmut` (`-q` only makes the output shorter):

```sh
pytest --duckmut -q
```

```text
.                                                                        [100%]
=================================== duckmut ====================================
Each query and view was changed in one place at a time, and the tests that read it
were run again. A change that survived is one that no test noticed: give a test
rows for which the change matters, or let it check more of the result.

SELECT c.name, sum(o.amount) AS total FROM customers AS c...: 5 survived
  totals.sql:5: drop ORDER BY key 1  [ba74d40a240a]
  totals.sql:1: sum() -> avg()  [8178cd88a2c5]
  totals.sql:3: LEFT JOIN -> INNER JOIN  [b92f7b345427]
  totals.sql:3: LEFT JOIN -> RIGHT JOIN  [16f10a92b614]
  totals.sql:3: LEFT JOIN -> FULL JOIN  [fa6f36cd7c72]
  Tests that read it and passed:
    test_totals.py::test_totals

Score: 44.4%, 4 of 9 changes were noticed
     4  killed       a test failed
     0  query error  a test failed because DuckDB raised an error
     0  timeout      a test ran for too long, or out of memory
     5  survived     every test passed
Dropped before the tests: 0 that DuckDB refuses, 0 that it runs just as it runs the original
Not mutated, by reason:
     4  not a SELECT
1 passed in 0.34s
```

Four changes were noticed and five were not. The test data is the reason: each
customer has exactly one order, each order has a customer, and the rows are already in the
right order. So give the test a customer with two orders, one with none, and an order
without a customer:

```diff
-    con.execute("INSERT INTO customers VALUES (1, 'Ana'), (2, 'Ben')")
-    con.execute("INSERT INTO orders VALUES (1, 30), (2, 20)")
+    con.execute("INSERT INTO customers VALUES (1, 'Ana'), (2, 'Ben'), (3, 'Eva')")
+    con.execute("INSERT INTO orders VALUES (1, 30), (2, 20), (2, 20), (4, 10)")
     rows = con.execute(Path("totals.sql").read_text()).fetchall()
-    assert rows == [("Ana", 30), ("Ben", 20)]
+    assert rows == [("Ben", 40), ("Ana", 30), ("Eva", None)]
```

```sh
pytest --duckmut -q
```

```text
.                                                                        [100%]
=================================== duckmut ====================================
Each query and view was changed in one place at a time, and the tests that read it
were run again. A change that survived is one that no test noticed: give a test
rows for which the change matters, or let it check more of the result.

Score: 100.0%, 9 of 9 changes were noticed
     9  killed       a test failed
     0  query error  a test failed because DuckDB raised an error
     0  timeout      a test ran for too long, or out of memory
     0  survived     every test passed
Dropped before the tests: 0 that DuckDB refuses, 0 that it runs just as it runs the original
Not mutated, by reason:
     4  not a SELECT
1 passed in 0.34s
```

## Read the report

| In the report | Meaning | In the score |
| --- | --- | --- |
| killed | A test failed, so your tests noticed the change. | yes, as noticed |
| query error, timeout | DuckDB raised an error that made a test fail, or a test ran for too long or out of memory. | yes, as noticed |
| survived | Every test that read the query passed. No test noticed. | yes, as not noticed |
| that DuckDB refuses | The changed query is invalid, so it says nothing about your tests. | no |
| that it runs just as it runs the original | The changed query is equivalent: DuckDB has the same plan for both. It was not tried. | no |
| not judged | It could not be tried in a way that says something. The report gives the reason. | no |

The score covers only queries that your tests ran: SQL that no test runs is not in it.

`totals.sql:3` is the file and line. A query that is not in a `.sql` file has only `line 3`,
counted from the start of the query or its `CREATE VIEW`. The code in brackets is the name of the change.

## What to do with a survivor

Look at one change at a time. `-v` also prints the changed SQL:

```sh
pytest --duckmut --duckmut-only b92f7b345427 -v
```

Then ask: for which rows would the two queries give different results?

1. **You find such rows.** Add them to a test, as above.
2. **The test data has them already.** Then the test does not check enough of the result, for
   example only the number of rows. Check more of it.
3. **There are none, or they cannot occur in your data.** No good test can notice this change.
   Run the command again with `--duckmut-accept`. That adds the change to `duckmut-accepted.json`,
   where you can write the reason. Commit the file: later runs leave the change out.

The third kind is noise, and you will see some. We read two samples of survivors:

- 42 from one public project. For 6 there are no such rows, and for 1 they should not occur.
- 58 from two public projects, only of three kinds of change that were added later: another
  column, another text and another order in a window. For 3 there are no such rows, and
  for 5 they should not occur or the difference does not matter.

These are small samples, not a rate to expect. So do not aim for a score of 100%.

A high score does not prove that a query is right, either. We took ten real mistakes that
public projects had fixed in their DuckDB queries. For four, duckmut makes exactly that change.
For two, it makes one that is only partly the same, which a test can notice without seeing the
mistake. Four it missed. For three of these four, and for one of the two, we have since added the
exact change.

## Check a pull request

`--duckmut-since REF` judges only the queries and views that changed since a commit, in their
`.sql` file, in the tests that read them or in the code that runs them. In GitHub Actions:

```yaml
on: pull_request
jobs:
  duckmut:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0  # duckmut needs the history
      - run: pip install pytest-duckmut -r requirements.txt
      - run: pytest --duckmut --duckmut-since "origin/$GITHUB_BASE_REF" --duckmut-fail-under 80
```

A query that your code puts together from pieces may have its text in no file. If duckmut cannot tell
where the pieces come from, it judges the query when any file that the tests use changed, or a file with
settings or requirements.

## Good to know

- Your tests run many times, so a slow suite takes long. Start with one test file, or with one view
  (`--duckmut-only my_view`). With `pytest-xdist`, `pytest --duckmut -n 4` shares the work among four
  processes.
- Survivors do not fail the run, unless you ask for it with `--duckmut-fail-under`.
- A query that runs in a fixture or in `setUp` is changed too, and judged by the tests that use the
  fixture. A view that a test reads is changed wherever it was created.
- A query that is written only in your tests, such as one that checks a view, is left out: the
  score is about the SQL of your project. The report counts them, and `--duckmut-test-queries`
  judges them too.
- Only a `SELECT` is changed, not what creates or loads tables, and not everything in it. For example,
  no table is replaced by another.

More:

- [Reference](https://pedrobtz.github.io/py-duckmut/user-guide/reference.html): all options,
  parallel runs, the JSON file.
- [What is changed and what is not](https://pedrobtz.github.io/py-duckmut/user-guide/changes.html):
  every kind of change, those that are off by default, and the limits.
- [Changelog](https://github.com/pedrobtz/py-duckmut/blob/main/CHANGELOG.md)

## License

MIT
