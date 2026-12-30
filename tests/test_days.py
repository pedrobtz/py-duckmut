"""A day more or less in a range: which day, and where it is left alone."""

from functools import partial

import duckdb
import pytest

from pytest_duckmut.mutate import NAMES, mutants

moved = partial(mutants, off={*NAMES} - {"day_shift"})


@pytest.fixture
def con():
    with duckdb.connect(config={"threads": 1}) as con:
        con.execute("CREATE TABLE e (ts TIMESTAMP, tz TIMESTAMPTZ, d DATE, name VARCHAR)")
        con.execute("""INSERT INTO e SELECT t, t::VARCHAR::TIMESTAMPTZ, t::DATE, t::VARCHAR
            FROM range(TIMESTAMP '2026-02-26', TIMESTAMP '2026-03-06', INTERVAL 6 HOUR) r(t)""")
        yield con


@pytest.mark.parametrize(
    ("where", "expected"),
    [
        # The last day of times becomes its midnight, as when `<=` is written for a date.
        ("ts < TIMESTAMP '2026-03-02'", ["< 2026-03-02 -> <= 2026-03-01"]),
        ("tz < TIMESTAMPTZ '2026-03-02 00:00:00'", ["< 2026-03-02 -> <= 2026-03-01"]),
        ("'2026-03-02' > ts", ["> 2026-03-02 -> >= 2026-03-01"]),
        # Of dates, `<=` the day before is the same as `<`.
        ("d < '2026-03-02'", ["2026-03-02 -> 2026-03-01"]),
        ("ts::DATE < DATE '2026-03-02'", ["2026-03-02 -> 2026-03-01"]),
        # To where `comparison` does not move it.
        ("d <= '2026-03-01'", ["2026-03-01 -> 2026-03-02"]),
        ("d > '2026-02-28'", ["2026-02-28 -> 2026-03-01"]),
        ("d >= '2026-03-01'", ["2026-03-01 -> 2026-02-28"]),
        ("DATE '2026-03-01' <= d", ["2026-03-01 -> 2026-02-28"]),
        (
            "d BETWEEN '2026-02-28' AND '2026-03-01'",
            ["2026-02-28 -> 2026-02-27", "2026-03-01 -> 2026-03-02"],
        ),
    ],
)
def test_a_range_ends_a_day_earlier_or_later(con, where, expected):
    sql = f"SELECT count(*) FROM e WHERE {where}"
    found = moved(con, sql)
    assert [m.change for m in found] == expected
    # Neither the query nor another change of the same comparison gives that many rows.
    others = [m.sql for m in mutants(con, sql, off=()) if m.operator == "comparison"]
    counts = {con.execute(q).fetchone() for q in [sql, *others]}
    assert not counts & {con.execute(m.sql).fetchone() for m in found}


@pytest.mark.parametrize(
    "where",
    [
        "ts < '2026-03-02 08:00'",  # not a whole day
        "tz < '2026-03-02 00:00:00+10'",  # the midnight of another place
        "name < '2026-03-02'",  # a text
        "d = DATE '2026-03-02'",  # not a range
        "d < current_date",
        "d < '9999-12-31' AND d > '1900-01-01' AND ts > '1970-01-01'",  # never and always
    ],
)
def test_what_is_not_the_day_of_a_range_stays(con, where):
    sql = f"SELECT count(*) FROM e WHERE {where}"
    con.execute(sql)
    assert moved(con, sql) == []


def test_a_day_that_does_not_exist_stays(con):
    assert moved(con, "SELECT count(*) FROM e WHERE ts < '2026-02-30'") == []
