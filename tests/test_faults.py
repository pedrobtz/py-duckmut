"""Ten faults that real projects fixed: does a default mutant bring each one back?

`faults/README.md` says how they were chosen, before any of their mutants was made.
"""

import json
import random
import re
from collections import Counter
from pathlib import Path

import duckdb
import pytest

from pytest_duckmut.mutate import NAMES, OFF_BY_DEFAULT, mutants

FAULTS = Path(__file__).parent / "faults"
SAMPLES = 60

# The mutants that give the faulty query's rows wherever it differs from the fixed one. An
# empty list is a miss, and stays here as one.
CAUGHT = {
    "agentflow": [
        ("filter_drop", "drop condition 1 of 2"),
        # `status != 'cancelled'` is always true for a tenant, so it is the same as the drop.
        ("column_swap", "status -> tenant_id"),
    ],
    "agentsview": [],
    # This operator was made because of this fault.
    "birdcurve-dashboard": [("day_shift", "< 2026-01-03 -> <= 2026-01-02")],
    # `or_drop` was made because of this fault.
    "candela": [("logic", "OR -> AND"), ("or_drop", "drop alternative 1 of 2")],
    "claude-sql": [
        ("comparison", "= -> >="),
        # Only because no sentiment repeats in the few rows of the file.
        ("column_swap", "prev_uuid -> curr_sentiment"),
        ("column_swap", "curr_uuid -> curr_sentiment"),
    ],
    "koality": [("comparison", "> -> =")],
    "linkml-map-rs": [("comparison", "= -> >=")],
    # This operator was made because of this fault.
    "msgvault": [("group_distinct_drop", "drop GROUP BY")],
    "nba-monte-carlo": [("constant", "7 -> 6")],
    # This operator was made because of this fault.
    "savage-labs": [("join_swap", "r.sleep_id = s.id -> r.date = s.night_date")],
}
# These mutants give other rows where the faulty query is right: with a project to filter by,
# and for a day without rows. So a test that does not see the fault can still kill them.
ONLY_WHERE_WRONG = {"candela": "logic", "koality": "comparison"}


def rows(con, sql, parameters):
    """The rows in no order, or None if there is an error."""
    used = {name: value for name, value in parameters.items() if f"${name}" in sql}
    try:
        return Counter(map(repr, con.execute(sql, used).fetchall()))
    except duckdb.Error:
        return None


def reproducing(tables, fixed, faulty, off=OFF_BY_DEFAULT):
    """The mutants of `fixed` that are `faulty` where the two differ, and those that always are.

    One set of rows could agree by chance, so samples of the rows are tried too.
    """
    given = re.match(r"-- parameters: (.*)", tables)
    chance = random.Random(0)
    where_wrong = always = None
    for sample in range(SAMPLES):
        with duckdb.connect(config={"threads": 1}) as con:
            con.execute(tables)
            names = con.execute("SELECT table_name FROM duckdb_tables()").fetchall()
            for (table,) in names if sample else ():  # the first sample has all rows
                for (row,) in con.execute(f"SELECT rowid FROM {table}").fetchall():
                    if chance.random() < 0.3:
                        con.execute(f"DELETE FROM {table} WHERE rowid = {row}")
            for parameters in json.loads(given[1]) if given else [{}]:
                right, wrong = rows(con, fixed, parameters), rows(con, faulty, parameters)
                assert right is not None and wrong is not None
                if always is None:
                    assert right != wrong
                    where_wrong = always = mutants(con, fixed, off=off)
                same = [m for m in where_wrong if rows(con, m.sql, parameters) == wrong]
                always = [m for m in always if m in same]
                if right != wrong:
                    where_wrong = same
    return [[(m.operator, m.change) for m in found] for found in (where_wrong, always)]


def test_every_fault_has_an_expected_result():
    assert {path.stem for path in FAULTS.glob("*.sql")} == set(CAUGHT)
    assert len(CAUGHT) == 10


def test_what_is_under_the_apache_licence_says_that_it_was_changed():
    texts = [path.read_text("utf-8").partition("-- tables")[0] for path in FAULTS.glob("*.sql")]
    apache = [text for text in texts if "Apache-2.0" in text]
    assert len(apache) == 3
    assert all("LICENSE-Apache-2.0" in text and "file was changed" in text for text in apache)
    licence = (FAULTS / "LICENSE-Apache-2.0").read_text("utf-8")
    assert "Version 2.0, January 2004" in licence and "END OF TERMS AND CONDITIONS" in licence


def parts_of(name):
    text = (FAULTS / f"{name}.sql").read_text(encoding="utf-8")
    return re.split(r"^-- (?:tables|fixed|faulty)\n", text, flags=re.MULTILINE)[1:]


@pytest.mark.parametrize("name", CAUGHT)
def test_a_default_mutant_is_the_fault_or_it_is_a_known_miss(name):
    where_wrong, always = reproducing(*parts_of(name))
    assert where_wrong == CAUGHT[name]
    assert always == [m for m in CAUGHT[name] if m[0] != ONLY_WHERE_WRONG.get(name)]


@pytest.mark.parametrize("name", CAUGHT)
def test_the_direction_of_a_query_is_none_of_the_faults(name):
    """It is off by default, and would catch nothing more here."""
    off = {*NAMES} - {"query_order_reverse"}
    assert reproducing(*parts_of(name), off=off) == [[], []]


def test_the_values_that_were_counted_are_imitated_if_asked_for():
    """`count_column` was made because of this fault, but gave almost only noise elsewhere."""
    exact = [("count_column", "count(*) -> count(orders.amount)")]
    assert reproducing(*parts_of("koality"), off={*NAMES} - {"count_column"}) == [exact, exact]


def test_the_join_on_the_wrong_columns_is_only_half_imitated():
    tables, fixed, _ = parts_of("savage-labs")
    with duckdb.connect() as con:
        con.execute(tables)
        found = mutants(con, fixed, off={*NAMES} - {"column_swap"})
    assert [m.change for m in found] == ["r.sleep_id -> r.id"]
