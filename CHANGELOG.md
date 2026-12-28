# Changelog

## Unreleased

- The mutator is part of the package. It leaves out mutants that the query and
  its tables' declared constraints show to be equivalent, and no longer adds a
  `DISTINCT` or drops a `GROUP BY` key unless asked to.
