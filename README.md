# pytest-duckmut

A pytest plugin for mutation testing of queries that run on DuckDB. It
reruns your tests against queries changed in one place, such as a join type,
a comparison or a `DISTINCT`, and lists the changes that no test noticed.

**Status: not usable yet.** The package is an empty scaffold and is not on
PyPI. An experiment on three sets of queries found real holes in their tests,
so the plugin is being built; see the
[design](https://github.com/pedrobtz/duckmut/blob/main/.agents/design.md) and
[roadmap](https://github.com/pedrobtz/duckmut/blob/main/.agents/roadmap.md).

## License

MIT
