"""What a query set gives the run: queries, their tests, and a way to judge a mutant."""

from __future__ import annotations

import datetime
import threading
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import duckdb

TIME_LIMIT = 5.0  # seconds, for one query of one test
CONFIG = {"threads": 2, "memory_limit": "1GB", "max_temp_directory_size": "0GB"}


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
    if isinstance(value, dict):
        return tuple((k, plain(v)) for k, v in value.items())
    return value


def same_rows(got: list[tuple], expected: list[tuple], ordered: bool) -> bool:
    got, expected = [plain(r) for r in got], [plain(r) for r in expected]
    if ordered:
        return got == expected
    return Counter(map(repr, got)) == Counter(map(repr, expected))


def literal(value: Any) -> str:
    """A value as someone would write it in a list of expected rows."""
    if isinstance(value, datetime.date):
        return f"'{value}'"
    return "NULL" if value is None else repr(value)


def rows_as_text(rows: list[tuple]) -> str:
    return "\n".join(f"({', '.join(map(literal, row))})" for row in rows) or "(no rows)"
