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
