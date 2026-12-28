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
- **`public`**: not in the numbers below. It is to stand in for the maintainer's own query
  set. The project chosen, `pashri/sydney-bus-reliability` at `df45b8a` (MIT), fails all 50
  of its tests on DuckDB 2.0.1 with nothing mutated: its views use `ST_Distance_Sphere`,
  which now stops unless `geometry_always_xy` is set. Its tests and SQL were not edited to
  get past that, so none of its mutants was run.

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
- The `dbt` project is one person's, with unusually careful unit tests. A typical project may
  have more survivors.
- Only the unit tests of `dbt` are run. Its data tests (`not_null`, `unique` and others) run
  on real data, which is not here, so a mutant that only they would notice survives.
- A `dbt` unit test checks only the columns its author listed, as dbt does.
- "Known `NOT NULL`" in the sample comes from the DDL in `tpch` and from dbt's `not_null`
  tests in `dbt`. The second is a check on real data, not a constraint, and a fixture may
  still leave the column `NULL`. "Computed" means only that the column was not followed further.
