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
    "agentflow": [("filter_drop", "drop condition 1 of 2")],
    "agentsview": [],
    "birdcurve-dashboard": [],
    "candela": [("logic", "OR -> AND")],
    "claude-sql": [("comparison", "= -> >=")],
    "koality": [("comparison", "> -> =")],
    "linkml-map-rs": [("comparison", "= -> >=")],
    "msgvault": [],
    "nba-monte-carlo": [("constant", "7 -> 6")],
    "savage-labs": [],
}
# These mutants give other rows where the faulty query is right: with a project to filter by,
# and for a day without rows. So a test that does not see the fault can still kill them.
ONLY_WHERE_WRONG = {"candela", "koality"}
# What another column or another text brings back; both are off by default. Neither fault is
# new: `status != 'cancelled'` is always true for a tenant, and in the few rows of `claude-sql`
# no sentiment repeats. They catch none of the four that are missed. In `savage-labs` both
# columns of the join are wrong, and a mutant changes one.
SWAPS = {
    "agentflow": [("column_swap", "status -> tenant_id")],
    "claude-sql": [
        ("column_swap", "prev_uuid -> curr_sentiment"),
        ("column_swap", "curr_uuid -> curr_sentiment"),
    ],
}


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
    assert always == ([] if name in ONLY_WHERE_WRONG else CAUGHT[name])


@pytest.mark.parametrize("name", CAUGHT)
def test_what_the_later_operators_do_for_the_fault(name):
    off = {*NAMES} - {"column_swap", "text", "order_reverse"}
    where_wrong, always = reproducing(*parts_of(name), off=off)
    assert where_wrong == always == SWAPS.get(name, [])


def test_the_join_on_the_wrong_columns_is_only_half_imitated():
    tables, fixed, _ = parts_of("savage-labs")
    with duckdb.connect() as con:
        con.execute(tables)
        found = mutants(con, fixed, off={*NAMES} - {"column_swap"})
    assert [m.change for m in found] == ["r.sleep_id -> r.id"]
