# pytest-duckmut

A pytest plugin for mutation testing of queries that run on DuckDB. It
reruns your tests against queries changed in one place, such as a join type,
a comparison or a `DISTINCT`, and lists the changes that no test noticed.

**Status: not usable yet.** The package is not on PyPI. So far
`pytest --duckmut-record` lists the changes it could make and the tests that
would have to notice them; it makes none. It needs DuckDB 2.x. See the
[design](https://github.com/pedrobtz/duckmut/blob/main/.agents/design.md) and
[roadmap](https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md).

## License

MIT
