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

from layer_a.nullness import Known
from pytest_duckmut.mutate import OPERATORS, mutants
from pytest_duckmut.tree import parse, unparse

TIME_LIMIT = 5.0  # seconds, for one query of one test
# One thread, or rows without an ORDER BY come in a different order on each run.
CONFIG = {"threads": 1, "memory_limit": "1GB", "max_temp_directory_size": "0GB"}
# Stage 0 judged the operators of its time, before there were rules.
LATER = tuple(o.__name__ for family in ("duckdb", "identifier") for o in OPERATORS[family])
LATER += ("order_reverse", "query_order_reverse", "group_distinct_drop", "or_drop")
every_mutant = partial(mutants, off=LATER, rules=False)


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
    known: Known  # each table's columns, and why each is NOT NULL, if it is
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
    columns: tuple[str, ...] = ()  # compare only these; none means all, by position
    own_sql: str = ""  # the query as this test has it, if not as the others do
    shown: str = ""  # the fixtures as their author wrote them, if not as SQL

    def as_text(self) -> Test:
        rows = [f"({', '.join(map(literal, row))})" for row in self.expected] or ["(no rows)"]
        head = [f"({', '.join(self.columns)})"] if self.columns else []
        note = "-- compared in this order" if self.ordered else "-- compared in any order"
        return Test(self.name, self.shown or self.fixtures, "\n".join([*head, *rows, note]))

    def check(self, con: duckdb.DuckDBPyConnection, sql: str) -> bool:
        if self.columns:
            names = ", ".join(f'"{c}"' for c in self.columns)
            sql = f"SELECT {names} FROM ({sql}\n)"
        return same_rows(con.execute(sql).fetchall(), self.expected, self.ordered)


def twins(con: duckdb.DuckDBPyConnection, sql: str, own_sql: str) -> dict[str, str]:
    """`sql`, and each of its mutants, with the same change made to `own_sql`."""
    same = {(m.path, m.operator, m.change): m.sql for m in every_mutant(con, own_sql)}
    found = {m.sql: same[m.path, m.operator, m.change] for m in every_mutant(con, sql)}
    return {sql: own_sql, unparse(con, parse(con, sql)): own_sql, **found}


def declared(con: duckdb.DuckDBPyConnection) -> Known:
    """What the DDL says of each table's columns."""
    known: Known = {}
    for table, column, nullable in con.execute(
        "SELECT table_name, column_name, is_nullable FROM duckdb_columns() WHERE NOT internal"
    ).fetchall():
        known.setdefault(table.lower(), {})[column.lower()] = "" if nullable else "DDL"
    return known


def row_query(
    set_: str,
    name: str,
    sql: str,
    schema: str,
    tests: list[RowTest],
    limit: float = TIME_LIMIT,
    known: Known | None = None,
) -> Query:
    """A query whose tests are all RowTests, each with a database of its own."""
    cons = [duckdb.connect(config=CONFIG) for _ in tests]
    versions = []
    for con, test in zip(cons, tests, strict=True):
        # Text to read takes the place of DDL if the fixtures create the tables.
        con.execute(test.fixtures if known is not None else schema + test.fixtures)
        versions.append(twins(con, sql, test.own_sql) if test.own_sql else {})

    def judge(mutant: str) -> dict[str, str]:
        outcomes = {}
        for con, test, version in zip(cons, tests, versions, strict=True):
            own = version[mutant] if version else mutant
            with time_limit(con, limit):
                outcomes[test.name] = outcome(partial(test.check, con, own))
        return outcomes

    known = declared(cons[0]) if known is None else known
    return Query(set_, name, sql, schema, [t.as_text() for t in tests], known, cons[0], judge)
