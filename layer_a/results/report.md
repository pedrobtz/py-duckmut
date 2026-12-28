# Stage 0: what the mutants did

Written by `layer_a/report.py`. Counts only: whether a survivor is a real hole is not judged here.

## What was run

DuckDB 2.0.1, one thread, 1 GB and 5 seconds for each query of each test.

- **`tpch`**: the 22 TPC-H queries as DuckDB's `tpch` extension prints them, with one
  test each. The fixtures and expected rows in `layer_a/tpch_tests.py` were written for this
  experiment, and committed before any mutant was run. A test checks the order of the rows if
  its query has an `ORDER BY`.
- **`dbt`**: the 15 models with unit tests, of the public dbt project
  [`Ddscully/dlt-dbt-duckdb-evidence`](https://github.com/Ddscully/dlt-dbt-duckdb-evidence)
  at `fc34d3b` (MIT, see `dbt.LICENSE`), and its 42 unit tests. dbt compiled them once, on
  empty parent tables; the mutants run on the SQL, fixtures and expected rows it wrote.
  `layer_a/dbt_set.py` has the exact versions and steps.
- **`public`**: the 28 views of the public project
  [`pashri/sydney-bus-reliability`](https://github.com/pashri/sydney-bus-reliability) at
  `df45b8a` (MIT, see `public.LICENSE`), and its 50 pytest tests in
  `tests/analysis/test_marts_sql.py` and `test_marts.py`. **It stands in for the maintainer's
  own query set.** The tests run as they are, by pytest, with the mutated view in a copy of
  `marts.sql`. A view is judged by the tests whose queries reach it, directly or through
  other views. `layer_a/public_set.py` has the steps.

### A setting for `public`

The project was written for DuckDB 1.x. With nothing changed, all 50 of its tests fail on
2.0.1, because `ST_Distance_Sphere` stops unless `geometry_always_xy` is set. The harness sets
it to `false` on each connection the tests open, which restores the behaviour before 2.0. With
that, all 50 pass and none is left out. The project's tests and SQL are not edited.

### Agreement with dbt

`python -m layer_a.dbt_set` runs each unit test here and compares the outcome with dbt's.
All 42 pass in both. On a copy with seven models broken by hand, 13 tests fail, 1 ends in an
error and 28 pass, and each of the 42 has the same outcome in both. The edits: a comparison
made strict in `fct_retail_customer_cohorts`, `int_retail_return_matches`,
`dim_date` and `fct_fx_rates_daily` (twice), `count(x)` to `count(*)` in `int_cbam_default_factors`,
a left join to an inner join in `stg_retail_lines`, and a cast that fails in `stg_energy`.

## Read the numbers with this in mind

- Every column of the `tpch` tables is `NOT NULL`, and none of these fixtures or queries tests
  a `NULL` except through the outer join in `q13`.
- All 25 mutants of `tpch` that drop a `GROUP BY` key are invalid, because each key is also
  selected. The 14 of `dbt` are invalid too.
- Whether dropping an `ORDER BY` key is noticed depends on the order in which DuckDB happens
  to return the rows. That order is stable with one thread, not with two, and may change with
  the DuckDB version.
- Only the unit tests of `dbt` are run. Its data tests (`not_null`, `unique` and others) run
  on real data, which is not here, so a mutant that only they would notice survives.
- A `dbt` unit test checks only the columns its author listed, as dbt does.
- `public` declares no column `NOT NULL`, so none is known to be, although some never hold a
  `NULL` in the tests' tables.
- Views of `public` read each other, so a mutant of an early view is judged by up to 37 tests,
  most of them written for a later view. A test that fails with a Python error such as
  `KeyError`, on rows it did not expect, counts as killing.
- The tests of `public` run in the time zone of the machine. Whether a verdict differs in
  another zone was not checked.
- `dbt` and `public` are each one person's project. Neither says much about others.
- "Known `NOT NULL`" in the sample comes from the DDL in `tpch` and from dbt's `not_null`
  tests in `dbt`. The second is a check on real data, not a constraint, and a fixture may
  still leave the column `NULL`. "Computed" means only that the column was not followed further.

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
| dbt | 579 | 21 | 0 | 228 | 0 | 0 | 330 |
| public | 704 | 0 | 12 | 255 | 1 | 0 | 436 |
| tpch | 673 | 25 | 0 | 374 | 0 | 0 | 274 |
| **all** | 1956 | 46 | 12 | 857 | 1 | 0 | 1040 |

## By operator

| family | operator | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| clause | aggregate | 151 | 0 | 0 | 79 | 0 | 0 | 72 |
| clause | distinct_add | 115 | 0 | 0 | 2 | 0 | 0 | 113 |
| clause | distinct_drop | 6 | 0 | 0 | 5 | 0 | 0 | 1 |
| clause | filter_drop | 297 | 1 | 0 | 201 | 0 | 0 | 95 |
| clause | group_drop | 39 | 39 | 0 | 0 | 0 | 0 | 0 |
| clause | join_type | 174 | 0 | 9 | 38 | 0 | 0 | 127 |
| clause | order_drop | 32 | 0 | 0 | 10 | 0 | 0 | 22 |
| clause | set_operation | 12 | 0 | 0 | 11 | 0 | 0 | 1 |
| null | coalesce_drop | 25 | 0 | 0 | 9 | 0 | 0 | 16 |
| null | is_null | 21 | 0 | 0 | 21 | 0 | 0 | 0 |
| null | null_as_value | 233 | 0 | 0 | 0 | 0 | 0 | 233 |
| operator | arithmetic | 71 | 0 | 0 | 56 | 1 | 0 | 14 |
| operator | between | 28 | 0 | 0 | 11 | 0 | 0 | 17 |
| operator | comparison | 658 | 5 | 3 | 333 | 0 | 0 | 317 |
| operator | like | 10 | 0 | 0 | 8 | 0 | 0 | 2 |
| operator | logic | 84 | 1 | 0 | 73 | 0 | 0 | 10 |
| **all** |  | 1956 | 46 | 12 | 857 | 1 | 0 | 1040 |

## `dbt` by operator

| operator | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| aggregate | 50 | 0 | 0 | 19 | 0 | 0 | 31 |
| arithmetic | 41 | 0 | 0 | 31 | 0 | 0 | 10 |
| between | 2 | 0 | 0 | 2 | 0 | 0 | 0 |
| coalesce_drop | 7 | 0 | 0 | 4 | 0 | 0 | 3 |
| comparison | 194 | 5 | 0 | 96 | 0 | 0 | 93 |
| distinct_add | 65 | 0 | 0 | 0 | 0 | 0 | 65 |
| distinct_drop | 2 | 0 | 0 | 1 | 0 | 0 | 1 |
| filter_drop | 50 | 1 | 0 | 26 | 0 | 0 | 23 |
| group_drop | 14 | 14 | 0 | 0 | 0 | 0 | 0 |
| is_null | 15 | 0 | 0 | 15 | 0 | 0 | 0 |
| join_type | 57 | 0 | 0 | 19 | 0 | 0 | 38 |
| logic | 19 | 1 | 0 | 15 | 0 | 0 | 3 |
| null_as_value | 63 | 0 | 0 | 0 | 0 | 0 | 63 |
| **all** | 579 | 21 | 0 | 228 | 0 | 0 | 330 |

## `dbt` by query

| query | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dim_date | 35 | 0 | 0 | 15 | 0 | 0 | 20 |
| dim_retail_customer | 99 | 2 | 0 | 29 | 0 | 0 | 68 |
| fct_cbam_exposure | 53 | 0 | 0 | 21 | 0 | 0 | 32 |
| fct_co2_estimate_versions | 21 | 2 | 0 | 2 | 0 | 0 | 17 |
| fct_country_weather_year | 23 | 2 | 0 | 3 | 0 | 0 | 18 |
| fct_fx_rates_daily | 35 | 0 | 0 | 19 | 0 | 0 | 16 |
| fct_fx_rates_periods | 64 | 4 | 0 | 32 | 0 | 0 | 28 |
| fct_retail_customer_cohorts | 69 | 4 | 0 | 33 | 0 | 0 | 32 |
| fct_retail_returns | 21 | 0 | 0 | 8 | 0 | 0 | 13 |
| int_cbam_default_factors | 26 | 0 | 0 | 17 | 0 | 0 | 9 |
| int_retail_return_matches | 45 | 7 | 0 | 10 | 0 | 0 | 28 |
| stg_co2 | 18 | 0 | 0 | 9 | 0 | 0 | 9 |
| stg_energy | 12 | 0 | 0 | 3 | 0 | 0 | 9 |
| stg_retail_lines | 36 | 0 | 0 | 18 | 0 | 0 | 18 |
| stg_weather_daily | 22 | 0 | 0 | 9 | 0 | 0 | 13 |
| **all** | 579 | 21 | 0 | 228 | 0 | 0 | 330 |

## `public` by operator

| operator | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| aggregate | 66 | 0 | 0 | 29 | 0 | 0 | 37 |
| arithmetic | 13 | 0 | 0 | 8 | 1 | 0 | 4 |
| between | 14 | 0 | 0 | 7 | 0 | 0 | 7 |
| coalesce_drop | 18 | 0 | 0 | 5 | 0 | 0 | 13 |
| comparison | 202 | 0 | 3 | 85 | 0 | 0 | 114 |
| distinct_add | 43 | 0 | 0 | 2 | 0 | 0 | 41 |
| distinct_drop | 4 | 0 | 0 | 4 | 0 | 0 | 0 |
| filter_drop | 113 | 0 | 0 | 61 | 0 | 0 | 52 |
| is_null | 6 | 0 | 0 | 6 | 0 | 0 | 0 |
| join_type | 114 | 0 | 9 | 16 | 0 | 0 | 89 |
| logic | 27 | 0 | 0 | 21 | 0 | 0 | 6 |
| null_as_value | 72 | 0 | 0 | 0 | 0 | 0 | 72 |
| set_operation | 12 | 0 | 0 | 11 | 0 | 0 | 1 |
| **all** | 704 | 0 | 12 | 255 | 1 | 0 | 436 |

## `public` by query

| query | total | invalid | trivially equivalent | killed | killed by error only | timed out | survived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| active_service | 61 | 0 | 0 | 21 | 0 | 0 | 40 |
| calendar_exclusion | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| call_observation | 40 | 0 | 0 | 18 | 1 | 0 | 21 |
| coverage | 22 | 0 | 3 | 7 | 0 | 0 | 12 |
| dim_route | 4 | 0 | 1 | 1 | 0 | 0 | 2 |
| dim_stop | 4 | 0 | 1 | 0 | 0 | 0 | 3 |
| dim_trip | 4 | 0 | 1 | 0 | 0 | 0 | 3 |
| headway | 20 | 0 | 1 | 10 | 0 | 0 | 9 |
| mart_stop_hour | 95 | 0 | 0 | 41 | 0 | 0 | 54 |
| mart_trip | 55 | 0 | 0 | 19 | 0 | 0 | 36 |
| ordinary_route | 7 | 0 | 0 | 4 | 0 | 0 | 3 |
| period | 9 | 0 | 0 | 4 | 0 | 0 | 5 |
| route_clockface | 31 | 0 | 2 | 9 | 0 | 0 | 20 |
| route_context | 116 | 0 | 0 | 22 | 0 | 0 | 94 |
| route_league | 61 | 0 | 1 | 22 | 0 | 0 | 38 |
| scheduled_call | 24 | 0 | 0 | 10 | 0 | 0 | 14 |
| scheduled_trip | 34 | 0 | 1 | 10 | 0 | 0 | 23 |
| school_route | 5 | 0 | 0 | 3 | 0 | 0 | 2 |
| school_trip | 2 | 0 | 0 | 1 | 0 | 0 | 1 |
| service_day | 32 | 0 | 0 | 22 | 0 | 0 | 10 |
| snapshot | 3 | 0 | 0 | 1 | 0 | 0 | 2 |
| stop_catchment | 33 | 0 | 0 | 11 | 0 | 0 | 22 |
| stop_context | 4 | 0 | 0 | 0 | 0 | 0 | 4 |
| stop_frequency | 5 | 0 | 1 | 1 | 0 | 0 | 3 |
| stop_geography | 6 | 0 | 0 | 3 | 0 | 0 | 3 |
| stop_geography_stale | 12 | 0 | 0 | 5 | 0 | 0 | 7 |
| stop_meshblock | 6 | 0 | 0 | 3 | 0 | 0 | 3 |
| term_weekday | 8 | 0 | 0 | 7 | 0 | 0 | 1 |
| **all** | 704 | 0 | 12 | 255 | 1 | 0 | 436 |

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

The `sample-*.md` files hold 50 of the 1040 survivors, drawn with seed 20261230: 16 from `dbt`, 17 from `public`, 17 from `tpch`. It is spread evenly over the sets, and in each over queries and operators, so a share counted in it is not the share among all survivors.
