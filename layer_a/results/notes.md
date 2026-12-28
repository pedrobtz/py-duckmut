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
