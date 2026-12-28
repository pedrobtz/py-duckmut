# Changelog

## Unreleased

- `--duckmut` scores a suite: it changes each query and view that the tests read in one
  place at a time, reruns the tests that read it, and lists the changes that no test
  noticed. `--duckmut-only` limits the run, `--duckmut-timeout` stops a test that takes
  too long, and `--duckmut-fail-under` sets the exit status from the score. Tests are
  judged on one DuckDB thread, so that the same suite gets the same verdicts.
- `--duckmut-record` gives a view's changes the lines of its `CREATE VIEW` statement, and
  names the `.sql` file that has it. A query on a file in pytest's temporary folder keeps
  its mutants' names between runs, and a view that each test makes over a file of its own
  counts as one view.
- `--duckmut-record` lists the mutants of the queries that each test runs and of
  the views they read, and counts what cannot be mutated, by reason. It mutates
  nothing. `--duckmut-json FILE` also writes the list to a file.
- The mutator is part of the package. It leaves out mutants that the query and
  its tables' declared constraints show to be equivalent, and no longer adds a
  `DISTINCT` or drops a `GROUP BY` key unless asked to. An argument such as
  `header = true` in `read_csv()` is no longer taken for a comparison.
