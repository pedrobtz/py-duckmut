# Changelog

## Unreleased

- `--duckmut-record` lists the mutants of the queries that each test runs and of
  the views they read, and counts what cannot be mutated, by reason. It mutates
  nothing yet. `--duckmut-json FILE` also writes the list to a file.
- The mutator is part of the package. It leaves out mutants that the query and
  its tables' declared constraints show to be equivalent, and no longer adds a
  `DISTINCT` or drops a `GROUP BY` key unless asked to.
