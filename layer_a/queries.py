"""What a query set gives the run: queries, their tests, and a way to judge a mutant."""

from __future__ import annotations

import threading
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from typing import Any

import duckdb

TIME_LIMIT = 5.0  # seconds, for one query of one test
# One thread, or rows without an ORDER BY come in a different order on each run.
CONFIG = {"threads": 1, "memory_limit": "1GB", "max_temp_directory_size": "0GB"}


@dataclass(frozen=True)
class Test:
    """One test, as text for whoever reads a survivor."""

    name: str
    fixtures: str
    expected: str


@dataclass(frozen=True)
class Query:
    set: str
    name: str
    sql: str
    schema: str  # the tables it reads, with what is known about their columns
    tests: list[Test]
    con: duckdb.DuckDBPyConnection  # has those tables, so that a mutant can be bound
    judge: Callable[[str], dict[str, str]]  # each test's outcome with this SQL instead


# --- one test's outcome: passed, killed, error or timeout -------------------------------


@contextmanager
def time_limit(con: duckdb.DuckDBPyConnection, seconds: float) -> Iterator[None]:
    timer = threading.Timer(seconds, con.interrupt)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()


def outcome(check: Callable[[], bool]) -> str:
    """Run a check that says whether the rows are right."""
    try:
        return "passed" if check() else "killed"
    except (duckdb.InterruptException, duckdb.OutOfMemoryException):
        return "timeout"  # it hit a limit; memory runs out where time would have
    except duckdb.Error:
        return "error"


def verdict(outcomes: dict[str, str]) -> str:
    """One failed test kills. An error counts only if no test failed (design §6)."""
    for worst in ("killed", "error", "timeout"):
        if worst in outcomes.values():
            return worst
    return "survived"


# --- tests that compare rows ------------------------------------------------------------


def plain(value: Any) -> Any:
    """The value without its numeric type or the last digits of a float."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int | float | Decimal):
        return float(f"{value:.10g}") + 0.0  # -0.0 is 0.0
    if isinstance(value, list | tuple):
        return tuple(plain(v) for v in value)
    return value


def same_rows(got: list[tuple], expected: list[tuple], ordered: bool) -> bool:
    got, expected = [plain(r) for r in got], [plain(r) for r in expected]
    if ordered:
        return got == expected
    return Counter(map(repr, got)) == Counter(map(repr, expected))


def literal(value: Any) -> str:
    """A value as someone would write it in a list of expected rows."""
    if isinstance(value, bool) or value is None:
        return {True: "true", False: "false", None: "NULL"}[value]
    if isinstance(value, int | float | Decimal):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


@dataclass(frozen=True)
class RowTest:
    """Load the fixtures, run the query, compare the rows."""

    name: str
    fixtures: str  # SQL that fills the tables
    expected: list[tuple]
    ordered: bool = False  # whether the test checks the order

    def as_text(self) -> Test:
        rows = [f"({', '.join(map(literal, row))})" for row in self.expected] or ["(no rows)"]
        note = "-- compared in this order" if self.ordered else "-- compared in any order"
        return Test(self.name, self.fixtures, "\n".join([*rows, note]))


def row_query(
    set_: str, name: str, sql: str, schema: str, tests: list[RowTest], limit: float = TIME_LIMIT
) -> Query:
    """A query whose tests are all RowTests, each with a database of its own."""
    cons = [duckdb.connect(config=CONFIG) for _ in tests]
    for con, test in zip(cons, tests, strict=True):
        con.execute(schema + test.fixtures)

    def check(con: duckdb.DuckDBPyConnection, test: RowTest, mutant: str) -> bool:
        return same_rows(con.execute(mutant).fetchall(), test.expected, test.ordered)

    def judge(mutant: str) -> dict[str, str]:
        outcomes = {}
        for con, test in zip(cons, tests, strict=True):
            with time_limit(con, limit):
                outcomes[test.name] = outcome(partial(check, con, test, mutant))
        return outcomes

    return Query(set_, name, sql, schema, [t.as_text() for t in tests], cons[0], judge)
