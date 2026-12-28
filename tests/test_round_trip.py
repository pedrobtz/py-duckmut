"""With nothing mutated, a query survives the trip through DuckDB's JSON."""

import pytest
from conftest import CORPUS

from pytest_duckmut.tree import parse, unparse


@pytest.mark.parametrize("sql", CORPUS)
def test_the_round_trip_keeps_names_and_rows(con, sql):
    def result(query):
        cursor = con.execute(query)
        return [c[0] for c in cursor.description], sorted(map(repr, cursor.fetchall()))

    assert result(unparse(con, parse(con, sql))) == result(sql)
