# Stage 0: what the mutants did

Written by `layer_a/report.py`. Counts only: whether a survivor is a real hole is not judged here.

## What was run

DuckDB 2.0.1, one thread, 1 GB and 5 seconds for each query of each test.

- **`tpch`**: the 22 TPC-H queries as DuckDB's `tpch` extension prints them, with one
  test each. The fixtures and expected rows in `layer_a/tpch_tests.py` were written for this
  experiment, and committed before any mutant was run. A test checks the order of the rows if
  its query has an `ORDER BY`.
- **`dbt`** and **`public`**: pending, and not in the numbers below. The projects are chosen
  (`Ddscully/dlt-dbt-duckdb-evidence` at `fc34d3b` and `pashri/sydney-bus-reliability` at
  `df45b8a`, both MIT), but there is no adapter and no mutant of theirs has been run. `public`
  is to stand in for the maintainer's own query set.

The gate needs a result with TPC-H left out, so **these numbers cannot decide it**.

## Read the numbers with this in mind

- Every column of the TPC-H tables is `NOT NULL`, and none of these fixtures or queries tests
  a `NULL` except through the outer join in `q13`.
- All 25 mutants that drop a `GROUP BY` key are invalid, because each key is also selected.
- Whether dropping an `ORDER BY` key is noticed depends on the order in which DuckDB happens
  to return the rows. That order is stable with one thread, not with two, and may change with
  the DuckDB version.

## Verdicts

- **invalid**: the mutant does not bind, so no test ran.
- **trivially equivalent**: its optimised plan is the original's, so no test ran.
- **killed**: at least one test failed on the rows it got.
- **killed by error only**: no test failed on rows, but the query raised an error.
- **timed out**: neither of these, but the query hit the time or memory limit.
- **survived**: every test passed.

## By set

| set | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| tpch | 673 | 25 | 0 | 374 | 0 | 0 | 274 |

## By operator

| family | operator | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| clause | aggregate | 35 | 0 | 0 | 31 | 0 | 0 | 4 |
| clause | distinct_add | 7 | 0 | 0 | 0 | 0 | 0 | 7 |
| clause | filter_drop | 134 | 0 | 0 | 114 | 0 | 0 | 20 |
| clause | group_drop | 25 | 25 | 0 | 0 | 0 | 0 | 0 |
| clause | join_type | 3 | 0 | 0 | 3 | 0 | 0 | 0 |
| clause | order_drop | 32 | 0 | 0 | 10 | 0 | 0 | 22 |
| null | null_as_value | 98 | 0 | 0 | 0 | 0 | 0 | 98 |
| operator | arithmetic | 17 | 0 | 0 | 17 | 0 | 0 | 0 |
| operator | between | 12 | 0 | 0 | 2 | 0 | 0 | 10 |
| operator | comparison | 262 | 0 | 0 | 152 | 0 | 0 | 110 |
| operator | like | 10 | 0 | 0 | 8 | 0 | 0 | 2 |
| operator | logic | 38 | 0 | 0 | 37 | 0 | 0 | 1 |
| **all** |  | 673 | 25 | 0 | 374 | 0 | 0 | 274 |

## `tpch` by operator

| operator | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| aggregate | 35 | 0 | 0 | 31 | 0 | 0 | 4 |
| arithmetic | 17 | 0 | 0 | 17 | 0 | 0 | 0 |
| between | 12 | 0 | 0 | 2 | 0 | 0 | 10 |
| comparison | 262 | 0 | 0 | 152 | 0 | 0 | 110 |
| distinct_add | 7 | 0 | 0 | 0 | 0 | 0 | 7 |
| filter_drop | 134 | 0 | 0 | 114 | 0 | 0 | 20 |
| group_drop | 25 | 25 | 0 | 0 | 0 | 0 | 0 |
| join_type | 3 | 0 | 0 | 3 | 0 | 0 | 0 |
| like | 10 | 0 | 0 | 8 | 0 | 0 | 2 |
| logic | 38 | 0 | 0 | 37 | 0 | 0 | 1 |
| null_as_value | 98 | 0 | 0 | 0 | 0 | 0 | 98 |
| order_drop | 32 | 0 | 0 | 10 | 0 | 0 | 22 |
| **all** | 673 | 25 | 0 | 374 | 0 | 0 | 274 |

## `tpch` by query

| query | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| q01 | 17 | 2 | 0 | 13 | 0 | 0 | 2 |
| q02 | 58 | 0 | 0 | 26 | 0 | 0 | 32 |
| q03 | 26 | 3 | 0 | 15 | 0 | 0 | 8 |
| q04 | 17 | 0 | 0 | 12 | 0 | 0 | 5 |
| q05 | 38 | 0 | 0 | 23 | 0 | 0 | 15 |
| q06 | 14 | 0 | 0 | 14 | 0 | 0 | 0 |
| q07 | 49 | 3 | 0 | 22 | 0 | 0 | 24 |
| q08 | 48 | 0 | 0 | 27 | 0 | 0 | 21 |
| q09 | 36 | 2 | 0 | 24 | 0 | 0 | 10 |
| q10 | 33 | 7 | 0 | 19 | 0 | 0 | 7 |
| q11 | 33 | 0 | 0 | 12 | 0 | 0 | 21 |
| q12 | 33 | 0 | 0 | 20 | 0 | 0 | 13 |
| q13 | 14 | 0 | 0 | 11 | 0 | 0 | 3 |
| q14 | 16 | 0 | 0 | 14 | 0 | 0 | 2 |
| q15 | 21 | 0 | 0 | 15 | 0 | 0 | 6 |
| q16 | 22 | 3 | 0 | 11 | 0 | 0 | 8 |
| q17 | 22 | 0 | 0 | 8 | 0 | 0 | 14 |
| q18 | 22 | 5 | 0 | 13 | 0 | 0 | 4 |
| q19 | 55 | 0 | 0 | 19 | 0 | 0 | 36 |
| q20 | 35 | 0 | 0 | 19 | 0 | 0 | 16 |
| q21 | 45 | 0 | 0 | 25 | 0 | 0 | 20 |
| q22 | 19 | 0 | 0 | 12 | 0 | 0 | 7 |
| **all** | 673 | 25 | 0 | 374 | 0 | 0 | 274 |

## The sample

`sample.md` holds 50 of the 274 survivors, drawn with seed 20261228: 50 from `tpch`. It is spread evenly over the sets, and in each over queries and operators, so a share counted in it is not the share among all survivors.
