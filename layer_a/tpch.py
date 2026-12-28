"""The `tpch` query set: TPC-H's 22 queries, with the tests of tpch_tests.py.

The queries come from DuckDB's tpch extension, which DuckDB downloads once.
"""

from __future__ import annotations

import re

import duckdb

from layer_a.queries import Query, RowTest, row_query
from layer_a.tpch_tests import SCHEMA, TESTS


def query(number: int, sql: str) -> Query:
    fixtures, expected = TESTS[number]
    # Only the tables this query reads, or the reader has eight to look through.
    words = set(re.findall(r"\w+", sql))
    tables = [t + ";\n" for t in SCHEMA.split(";\n") if t and t.split()[2] in words]
    test = RowTest(f"test_q{number:02}", fixtures, expected, ordered="ORDER BY" in sql)
    return row_query("tpch", f"q{number:02}", sql, "".join(tables), [test])


def load() -> list[Query]:
    with duckdb.connect() as con:
        con.execute("INSTALL tpch; LOAD tpch")
        found = con.execute("SELECT query_nr, query FROM tpch_queries()").fetchall()
    return [query(number, sql.strip().removesuffix(";")) for number, sql in found]
