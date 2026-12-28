"""The `public` query set: a public project's views, with its own pytest tests.

https://github.com/pashri/sydney-bus-reliability (MIT), at commit
df45b8a995e9d06345910d6d48aee90aa39d1775. It stands in for the maintainer's own
query set. Its tests check rows in Python, so pytest has to run them, and this is a
pytest plugin. With the project's `analysis` and `tests` copied to W, and PARTS an
empty directory, run this from here, in as many processes at once as there are cores
to spare. Each takes the next view that no other has:

    uv run --with pytz python -m pytest -q -p layer_a.public_set --judge PARTS
        --rootdir W --confcutdir W/tests/analysis -p no:cacheprovider -c /dev/null
        W/tests/analysis/test_marts_sql.py W/tests/analysis/test_marts.py

    uv run python -m layer_a.public_set PARTS [--check]   # then join what they wrote

Without `--judge`, that runs the tests once with nothing mutated.

The project was written for DuckDB 1.x. DuckDB 2.0 refuses its distances until it is
told the order of coordinates, so every connection is told to do as before 2.0.
"""

from __future__ import annotations

import argparse
import inspect
import json
import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import duckdb
import pytest
from _pytest.runner import runtestprotocol

from layer_a.queries import CONFIG, TIME_LIMIT, Query, Test, declared, literal, outcome, time_limit
from layer_a.run import RESULTS, finish, run_query, shared
from pytest_duckmut.tree import parse, walk

AS_BEFORE_2 = "LOAD spatial; SET geometry_always_xy = false"
ALSO_LOADED = "LOAD icu"  # by the project, on the connections that have its views
SEED = "calendar_exclusion_seed"
VIEW = re.compile(r"^create or replace view (\w+) as\n(.*?);$", re.S | re.M)
MACRO = re.compile(r"^create or replace macro (\w+)\(.*?;$", re.S | re.M)

connect = duckdb.connect
said: list[str] = []  # each statement that a test has executed


class Connection:
    """A connection with the harness's limits, which notes what it is asked."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.con = connect(*args, config=CONFIG, **kwargs)
        self.con.execute(AS_BEFORE_2)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.con, name)

    def execute(self, sql: str, *args: Any) -> duckdb.DuckDBPyConnection:
        said.append(sql)
        with time_limit(self.con, TIME_LIMIT):
            return self.con.execute(sql, *args)


class Suite:
    """The project's tests, run in this process against one version of its views."""

    def __init__(self, session: pytest.Session) -> None:
        self.session = session
        self.raised: list[BaseException] = []
        session.config.pluginmanager.register(self)
        self.modules = [m for m in sys.modules.values() if isinstance(getattr(m, "MARTS", 0), Path)]
        self.marts = self.modules[0].MARTS.read_text("utf-8")
        self.views = dict(VIEW.findall(self.marts))
        self.con = self.database(sys.modules["tests.analysis.world"])
        self.known = declared(self.con)
        self.asked: dict[str, list[str]] = {}
        outcomes = self.run(session.items)
        if set(outcomes.values()) != {"passed"}:
            raise ValueError(f"fails unmutated: {outcomes}")

    def database(self, world: ModuleType) -> duckdb.DuckDBPyConnection:
        """The tests' tables and the views, to bind mutants in and to describe."""
        con = Connection().con
        con.execute(ALSO_LOADED)
        con.execute("SET TimeZone = 'UTC'")  # to print times alike on every machine
        world.build_inputs(con=con)
        # DuckDB cannot write out a plan that reads a CSV file, as this view does.
        con.execute(f"CREATE TABLE kept AS FROM {SEED}; DROP VIEW {SEED}")
        con.execute(f"ALTER TABLE kept RENAME TO {SEED}")
        con.execute(self.marts)
        return con

    def pytest_runtest_makereport(self, call: pytest.CallInfo) -> None:
        if call.excinfo:
            self.raised.append(call.excinfo.value)

    def pytest_runtest_call(self) -> None:
        said.clear()

    def result(self) -> bool:
        """For outcome(): whether the last test passed, or what DuckDB raised."""
        for error in self.raised:
            if isinstance(error, duckdb.Error):
                raise error
            # The last three are the test's own code, given rows it did not expect.
            if not isinstance(error, AssertionError | KeyError | IndexError | TypeError):
                raise RuntimeError("not a verdict") from error
        return not self.raised

    def run(self, items: list[pytest.Item]) -> dict[str, str]:
        """Each test's outcome, up to the first that fails: one is enough to kill."""
        outcomes = {}
        for item, following in zip(items, [*items[1:], None], strict=True):
            self.raised.clear()
            runtestprotocol(item, nextitem=following, log=False)
            outcomes[item.name] = outcome(self.result)
            self.asked.setdefault(item.name, [s for s in said if s.startswith("select")])
            if outcomes[item.name] == "killed":
                break
        self.session._setupstate.teardown_exact(None)
        return outcomes

    def reads(self, sql: str) -> set[str]:
        """The tables and views that a query reads, and those that they read."""
        found, left = set(), [sql]
        while left:
            for _, node in walk(parse(self.con, left.pop())):
                name = (
                    node["qualified_name"]["path"][-1] if node.get("type") == "BASE_TABLE" else ""
                )
                if name in self.known and name not in found:  # or it is a CTE
                    found.add(name)
                    left += [self.views[name]] if name in self.views else []
        return found

    def judge(self, view: str, items: list[pytest.Item]) -> Callable[[str], dict[str, str]]:
        def judge(sql: str) -> dict[str, str]:
            before = f"create or replace view {view} as\n"
            text = self.marts.replace(f"{before}{self.views[view]};", f"{before}{sql};")
            with tempfile.TemporaryDirectory() as directory:
                marts = Path(directory) / "marts.sql"
                marts.write_text(text, "utf-8")
                originals = [m.MARTS for m in self.modules]
                for module in self.modules:
                    module.MARTS = marts
                try:
                    return self.run(items)
                finally:
                    for module, original in zip(self.modules, originals, strict=True):
                        module.MARTS = original

        return judge

    def tables(self, view: str) -> str:
        """What the view reads: the tests' tables with their rows, macros, and views."""
        names, text = self.reads(self.views[view]), ""
        for name in sorted(names - set(self.views)):
            columns = self.con.execute(f"DESCRIBE {name}").fetchall()
            text += f"CREATE TABLE {name} ({', '.join(f'{c[0]} {c[1]}' for c in columns)});\n"
            for row in self.con.execute(f"FROM {name}").fetchall():
                text += f"-- {', '.join(map(literal, row))}\n"
        above = [
            f"create or replace view {v} as\n{self.views[v]};\n" for v in self.views if v in names
        ]
        used = "".join([self.views[view], *above])
        macros = [m[0] + "\n" for m in MACRO.finditer(self.marts)]
        text += "-- no column is declared NOT NULL\n"
        return text + "\n" + "\n".join([*(macros if "_instant(" in used else []), *above])

    def queries(self) -> list[Query]:
        found = []
        for view, sql in self.views.items():
            items = [
                item
                for item in self.session.items
                if any(view in self.reads(asked) for asked in self.asked[item.name])
            ]
            if not items:
                raise ValueError(f"no test reads {view}")
            tests = [Test(item.name, "", self.as_text(item)) for item in items]
            judge = self.judge(view, items)
            found.append(
                Query("public", view, sql, self.tables(view), tests, self.known, self.con, judge)
            )
        return found

    def as_text(self, item: pytest.Item) -> str:
        """The test's code, and what it asks if a helper function writes the SQL."""
        code = inspect.getsource(item.function).rstrip()
        asked = "" if "select " in code else "\n\n# It asks:"
        return code + "".join([asked, *(f"\n# {sql}" for sql in self.asked[item.name] if asked)])


def judge_all(suite: Suite, parts: Path) -> None:
    """Judge each view's mutants, except those of a view that has a file in `parts`."""
    queries = suite.queries()
    for number, query in enumerate(queries):
        try:
            file = (parts / f"{number:02}.json").open("x", encoding="utf-8")
        except FileExistsError:
            continue  # another process has it
        with file:
            part = {"of": len(queries), "name": query.name, "rows": run_query(query)}
            json.dump(part | {"shared": shared(query)}, file)


# --- what pytest calls ------------------------------------------------------------------


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--judge", type=Path, metavar="PARTS")


def pytest_configure() -> None:
    duckdb.connect = Connection


def pytest_unconfigure() -> None:
    duckdb.connect = connect


def pytest_runtestloop(session: pytest.Session) -> bool | None:
    parts = session.config.getoption("--judge")
    if parts is None:
        return None  # pytest runs the tests as it always does
    judge_all(Suite(session), parts)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="layer_a.public_set", description="Join the parts.")
    parser.add_argument("parts", type=Path)
    parser.add_argument("--out", type=Path, default=RESULTS)
    parser.add_argument("--check", action="store_true", help="compare with --out, write nothing")
    args = parser.parse_args(argv)
    parts = [json.loads(p.read_text("utf-8")) for p in sorted(args.parts.glob("*.json"))]
    if len(parts) != parts[0]["of"]:
        raise ValueError(f"{len(parts)} of {parts[0]['of']} views")
    rows = [row for part in parts for row in part["rows"]]
    queries = {part["name"]: part["shared"] for part in parts}
    return int(not finish("public", rows, queries, args.out, args.check))


if __name__ == "__main__":
    sys.exit(main())
