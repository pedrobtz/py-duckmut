# pytest-duckmut

A pytest plugin for mutation testing of queries that run on DuckDB. It
reruns your tests against queries changed in one place, such as a join type,
a comparison or a `DISTINCT`, and lists the changes that no test noticed.

**Status: not usable yet.** The package is an empty scaffold and is not on
PyPI. The first step is an experiment that decides whether the project goes
ahead. See the
[design](https://github.com/pedrobtz/duckmut/blob/main/.agents/design.md).

The plugin will drive the
[`duckmut`](https://github.com/pedrobtz/duckmut) DuckDB extension, which does
not exist yet either.

## License

MIT
