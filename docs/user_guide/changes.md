---
title: What is changed and what is not
---

duckmut changes one place of a query at a time. The names in the first column are in
the [JSON file](reference.md#the-json-file), as `operator`.

## What is changed

| Name | Change |
| --- | --- |
| `join_type` | `INNER`, `LEFT`, `RIGHT` or `FULL JOIN` to each of the others; `SEMI` to `ANTI JOIN` and back |
| `distinct_drop` | drop a `DISTINCT` or `DISTINCT ON` |
| `group_distinct_drop` | drop a `GROUP BY` in a query without aggregates, where it does the same as a `DISTINCT` |
| `aggregate` | `sum` to `avg` and `min` to `max`, and back; `count(x)` to `count(*)`; drop the `DISTINCT` in `count`, `sum` or `avg` |
| `set_operation` | `UNION`, `UNION ALL`, `INTERSECT` or `EXCEPT` to each of the others |
| `order_drop` | drop one key of an `ORDER BY`, where the order can be seen in the result |
| `filter_drop` | drop a `WHERE`, `HAVING` or `FILTER`, or one of its conditions joined with `AND`; also one of several in the `ON` of a join |
| `comparison` | `>` to `>=` and `=`, `<` to `<=` and `=`, `>=` to `>` and `=`, `<=` to `<` and `=`, `=` to `>=` and `<=`; `<>` to `=` outside of filters |
| `logic` | `AND` to `OR`, and back |
| `or_drop` | drop one alternative of an `OR`: `a OR b` to `b`, and to `a` |
| `arithmetic` | `+` to `-`, and back |
| `between` | leave out the value of the lower or the upper bound: `x BETWEEN 1 AND 2` to `x > 1 AND x <= 2`, and to `x >= 1 AND x < 2` |
| `like` | drop the `%` at the start or the end of a `LIKE` or `ILIKE` pattern |
| `is_null` | `IS NULL` to `IS NOT NULL`, and back, outside of filters |
| `coalesce_drop` | `coalesce(x, ...)` to `x` |
| `frame_bound` | a number in a window's frame, one more and one less |
| `partition_drop` | drop one key of a window's `PARTITION BY` |
| `lag_lead` | `lag` to `lead`, and back |
| `qualify_drop` | drop a `QUALIFY`, or one of its conditions joined with `AND` |
| `asof_reverse` | the direction of an `ASOF JOIN`, such as `>=` to `<=` |
| `constant` | an integer, one more or one less |
| `column_swap` | a column to [another](#another-column) of the same type in the same table |
| `join_swap` | both columns of a join that has one condition: `ON r.sleep_id = s.id` to `ON r.date = s.night_date`, [two others](#another-column) of one type and with like names |
| `day_shift` | the first or last day of a range, [one day more or less](#another-day) |
| `text` | a text to the [same text](#another-text) with `_duckmut` at its end |
| `order_reverse` | `ASC` to `DESC`, and back, for one key of the `ORDER BY` [in a window or an aggregate](#the-other-direction) |

"Outside of filters": in a filter that change would turn the condition around. Tests that
notice a dropped condition notice that too, so only the drop is tried.

## Off by default

A test run makes these only if you ask for them, each by its name:

```sh
pytest --duckmut --duckmut-with ranking --duckmut-with query_order_reverse
```

They gave almost only noise in the projects on which duckmut was tried.

| Name | Change | Why it is off |
| --- | --- | --- |
| `distinct_add` | add a `DISTINCT` | It rarely changes the result. 113 of 115 survived, and of five that were read, one showed a gap in the tests. |
| `group_drop` | drop a key of a `GROUP BY` | The key is usually also selected, and then DuckDB refuses the query. All 39 were invalid. |
| `null_as_value` | `=` to `IS NOT DISTINCT FROM`, `<>` to `IS DISTINCT FROM` | No test noticed one, and none of the 11 that were read showed a gap. |
| `ranking` | `rank`, `dense_rank` or `row_number` to each of the others | It matters only where rows tie. |
| `frame_mode` | `ROWS` to `RANGE` in a window's frame, and back | It matters only where rows tie. No test noticed any of the 11 of `ranking` and `frame_mode`. |
| `query_order_reverse` | `ASC` to `DESC`, and back, for one key of the `ORDER BY` of a query, a subquery, a CTE or a view | Of 17 that survived and were read, one showed a gap in the tests. For the other 16, the program that reads the rows does not depend on that order. All 17 are from one project. |
| `count_column` | `count(*)` to `count(x)`, for a column that may be `NULL` | That column is almost never `NULL` in practice. 38 of 39 survived. |

If your program or your users depend on the order of the rows, turn on `query_order_reverse`.
`order_drop`, which drops a key, is always on.

## More about some of the changes

### Another column

`o.customer_id` becomes the other column of `o` that is easiest to mistake for it: of those with the
same type, the one that shares the most words with its name, and then the one that is spelled most like it. So
there is one change for each place that names a column. Only for `=` between two tables in the `ON`
of a join are there two, because a join on the wrong column is a common mistake.

- The type must be known: from the table or view, or from a CTE or subquery where the query makes it
  plain, such as `count(*)`, a cast or a column passed on. Otherwise there is no change.
- The column of the result keeps its name, so a test has to look at the values.
- It is not a column that the same comparison or function has already. Nobody writes `x = x`.
- A key of a `GROUP BY` that is also selected becomes only another key, or DuckDB would refuse the query.
- `join_swap` changes both sides of a join. The two new columns have the same type, and the same name or
  names that share a word other than one such as `id`, `name` or `type`. It does so only if the
  `=` is all that the `ON` has: beside another condition, `filter_drop` shows the same gap in the tests.
- Columns in an `ORDER BY` at the end of a query are left alone, and so are columns that `USING` joins.
- It adds many changes, and so more time: about a third more in one project and two thirds more in another.

### Another day

For a date, `d < '2026-01-03'` becomes `d < '2026-01-02'`. For a `TIMESTAMP` it becomes
`ts <= '2026-01-02'`: a common mistake, because that is only the first moment of the last day.

- Only for a day that is written in the query and compared with `<`, `<=`, `>`, `>=` or `BETWEEN`. If your
  program passes the day as a parameter, it is not changed.
- Not for a time of the day, or a text with a time zone such as `+10`.
- Not for a day that stands for "always" or "never": 1970-01-01, and any before 1901 or after 2098.

### Another text

`status = 'paid'` becomes `status = 'paid_duckmut'`, and a label `'late'` becomes `'late_duckmut'`: a text that
your data does not have, and that you recognise in the message of a failed test. The empty string would
say less, because data often has it.

- Only where a text is a value: compared, in an `IN`, a result of `CASE` or `coalesce`, selected, or
  in a function such as `||`, `concat`, `replace` or `starts_with`.
- Not a format, a part of a date, a regular expression, a pattern of `LIKE`, a JSON path, a file name,
  or a text that is cast or compared to another type. There it would only be an error.
- Not in `x <> 'a'` or `x NOT IN ('a')` as a filter. That would keep every row, as `filter_drop` does.

### The other direction

Each key of an `ORDER BY` is turned around in a window and in an aggregate such as
`string_agg(x, ',' ORDER BY y)`. `query_order_reverse` does the same for the `ORDER BY` of a query, where
the order can be seen in the result. A key without a direction becomes `DESC`, or `ASC` if
the setting `default_order` is `DESC`. `NULL`s stay where they were, so only the direction
changes. (If you set `default_null_order` to a value that depends on the direction, they move with a key
that does not say `NULLS FIRST` or `NULLS LAST`.) It is not tried where the order surely does not matter, such
as for `count(*)` over a whole partition.

## What is left out as pointless

Some changes cannot matter, whatever the data. duckmut leaves out those that it can prove:

- By the query and the constraints that your tables declare, such as a primary key, `NOT NULL` or a
  foreign key. For example, `LEFT JOIN` to `INNER JOIN` is not tried if a foreign key gives each
  row a match. These are not in the report.
- By DuckDB's query plan: if it is the same for both queries, the change is counted as
  one that DuckDB "runs just as it runs the original". The plan also says where in the text of the
  query each part stands. duckmut ignores that, because it has no effect on the result.
  The plan has the values of variables, settings and the clock in it, so duckmut does not do this
  for a query that uses
  `getvariable()`, `current_setting()`, `current_date`, `now()` or the like, also through a view or macro.

It never looks at the rows in your tables for this, because then weak test data would hide a change.
What it cannot prove stays in the list of survivors, so some of those are equivalent too.

## What is not changed in a SELECT

- Tables: none is replaced by another.
- Constants that are not integers or text: decimals and dates.
- `*` and `/`, `CASE` branches, `NOT`, casts, and functions that are not in the table above.
- `CROSS JOIN` and tables with a comma between them, `UNION BY NAME`, and `ASOF JOIN ... USING`.
- Nothing is added, such as a condition that is missing.

## What is not seen, or not changed

The report counts most of these under "Not mutated, by reason":

- A `SELECT` in a statement that writes, such as `CREATE TABLE ... AS SELECT`, `INSERT ... SELECT`,
  `COPY (SELECT ...) TO` or an `UPDATE` with a subquery. The report counts these on a line of their
  own, because that SQL was not checked and is not in the score. To check it, put the
  `SELECT` in a view that a test reads, or let a test run it alone.
- Other statements that are not a `SELECT`, such as `CREATE TABLE` or `INSERT ... VALUES`. If a
  statement of this kind or the one above reads a view, the view is changed. It is not
  where DuckDB cannot write that part as JSON, such as in `MERGE`, `INSERT ... RETURNING` or
  a subquery in the `SET` of an `UPDATE ... FROM`. Then a change of
  the view does not count as survived.
- A `SELECT` that DuckDB cannot write as JSON, such as a `PIVOT` without an `IN` list. With one, it is changed.
- Queries built with the methods of a relation, such as `con.table("t").filter("x > 2")`. If the
  text given to such a method reads a view, a change of the view does not count as survived.
- Queries that run outside the tests and their fixtures: on import, in a hook of pytest, in `tearDown`
  or after the `yield` of a fixture. A view is changed
  wherever it was created. The queries of an `async` test method of `unittest` count as outside, too.
- A `SELECT` that is not the last in a string with several statements, because nobody gets its rows.

These are not seen at all, so the report does not mention them:

- Queries in another process, such as a script that a test starts, or the `duckdb` command.
- The query inside a macro. The query that calls it is changed as usual.
- A view that a fixture reads only to load data, as in `CREATE TABLE ... AS`, `INSERT` or `COPY`. There
  the view is not changed, so a change of it can count as survived although a test of that data would
  notice it. In the body of a test it is changed.
- What `EXECUTE` runs, if a fixture prepared the statement. If it reads a view, that is not
  changed, and a change of the view can count as survived although this test would notice it.

## Limits

- DuckDB does not give the plan of a query that reads a file. For CSV and Parquet files,
  duckmut compares the plans with empty tables in place of the files. This does not work if the
  connection also has temporary tables, macros or variables of its own. It does not work for other
  kinds of files or for Python variables, such as a data frame, either. For those queries, more
  of the survivors are equivalent.
- If a test relies on the order of rows without an `ORDER BY`, it can fail because a change gives
  another order. That counts as noticed.
- DuckDB often gives rows in the order in which they were stored. So a dropped `ORDER BY` can survive
  although the test checks the order. Store the rows in another order.
- A test can put a result in memory, such as with `functools.cache` or on an object of a wider fixture,
  and a later test can only read it from there. duckmut does not know that the later test depends on the
  query. So a change can be reported as survived although the later test would notice it.
- The order of rows can differ between runs if duckmut cannot set the number of threads: if the
  settings of the database are locked, if `external_threads` is above 1, or if one string sets `threads`
  and then runs a query.

## How much noise to expect

We do not know in general. This is what was measured, on small samples:

- **Survivors that no test can notice, of the first 19 kinds.** 44 survivors from the public project
  [wowperf](https://github.com/Dudesons/wowperf) were read. 35 showed a gap in the tests, 8 were
  equivalent and 1 was neither: it differs only for rows that should not occur. A rule for joins
  that was added afterwards removes 2 of the 8, which leaves 6 of 42, counted on the same sample.
- **The same for three later kinds.** 58 survivors from wowperf and
  [sydney-bus-reliability](https://github.com/pashri/sydney-bus-reliability) were read:

  | Name | Read | A gap in the tests | Neither | Equivalent |
  | --- | --- | --- | --- | --- |
  | `column_swap` | 25 | 22 | 2 | 1 |
  | `text` | 25 | 23 | 0 | 2 |
  | `order_reverse` | 8 | 5 | 3 | 0 |

  `order_reverse` was first one kind with `query_order_reverse`. It was split after these labels
  were known, and its 8 are all from sydney-bus-reliability. So its numbers are the weakest.
- **Who read them.** An AI model proposed all these labels, twice for each survivor, and the maintainer
  accepted them. The two readings agreed, but the same model can make the same mistake twice.
- **Real mistakes.** Ten faults that public projects had fixed in their queries were compared with
  the changes that duckmut makes to the fixed query. Four are made exactly. For two there is a weak
  match, which a test can notice without seeing the fault. Four are missed: a join on
  another column, a join that repeats rows, a range that ends too early on its last day,
  and a condition too many. For the first three of these,
  `join_swap`, `group_distinct_drop` and `day_shift` were added, and now make those mistakes. For the two weak matches, `or_drop` and `count_column` were added, and
  make those exactly, but `count_column` is off by default. The
  project with the range passes its days as parameters, though, and there `day_shift` does nothing.
- **`or_drop`.** It made 36 changes in wowperf and sydney-bus-reliability. The tests noticed 31. An AI
  model read the other 5, and each showed a gap in the tests.
- **Not measured: `group_distinct_drop`, `join_swap` and `day_shift`.** The projects above have no such `GROUP BY`.
  It is on because it is the same change as `distinct_drop`. They have only one join that
  `join_swap` changes, and one day that `day_shift` changes.
  The tests noticed both, so there was no survivor to read.
