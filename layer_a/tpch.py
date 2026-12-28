"""The `tpch` query set: TPC-H's 22 queries, with the tests of tpch_tests.py.

The queries come from DuckDB's tpch extension, which DuckDB downloads once.
"""

from __future__ import annotations

import re
from pathlib import Path

import duckdb

from layer_a.queries import (
    CONFIG,
    TIME_LIMIT,
    Query,
    Test,
    outcome,
    rows_as_text,
    same_rows,
    time_limit,
)
from layer_a.tpch_tests import SCHEMA, TESTS


def query(number: int, sql: str) -> Query:
    fixtures, expected = TESTS[number]
    con = duckdb.connect(config=CONFIG)
    con.execute(SCHEMA + fixtures)
    name = f"q{number:02}"
    ordered = "ORDER BY" in sql

    def judge(mutant: str) -> dict[str, str]:
        with time_limit(con, TIME_LIMIT):
            check = outcome(lambda: same_rows(con.execute(mutant).fetchall(), expected, ordered))
        return {f"test_{name}": check}

    # Only the tables this query reads, or the reader has eight to look through.
    words = set(re.findall(r"\w+", sql))
    tables = [t + ";\n" for t in SCHEMA.split(";\n") if t and t.split()[2] in words]
    note = "in this order" if ordered else "in any order"
    test = Test(f"test_{name}", fixtures, f"{rows_as_text(expected)}\n-- {note}")
    return Query("tpch", name, sql, "".join(tables), [test], con, judge)


def load(_work: Path) -> list[Query]:
    with duckdb.connect() as con:
        con.execute("INSTALL tpch; LOAD tpch")
        found = con.execute("SELECT query_nr, query FROM tpch_queries()").fetchall()
    return [query(number, sql.strip().removesuffix(";")) for number, sql in found]
