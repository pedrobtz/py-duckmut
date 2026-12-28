"""Which columns a change involves, and where `NOT NULL` is known from."""

import pytest

from layer_a.nullness import columns_involved
from layer_a.queries import every_mutant
from pytest_duckmut.tree import parse

KNOWN = {"a": {"x": "DDL", "y": ""}, "b": {"x": "DDL", "z": ""}}
X, Y = "NOT NULL (DDL) as `a.x`", "not known to be NOT NULL as `a.y`"
COMPUTED = "computed, not known"


def involved(con, sql, change):
    tree = parse(con, sql)
    found = [m for m in every_mutant(con, sql) if m.change == change]
    assert found, [m.change for m in every_mutant(con, sql)]
    return columns_involved(tree, found[0], KNOWN)


@pytest.mark.parametrize(
    ("sql", "facts"),
    [
        ("SELECT 1 FROM a WHERE x > y", [f"`x`: {X}", f"`y`: {Y}"]),
        ("SELECT 1 FROM a AS t WHERE t.x > 1", [f"`t.x`: {X}"]),
        ("SELECT 1 FROM b, a WHERE a.x > 1", [f"`a.x`: {X}"]),
        ("WITH c AS (SELECT x AS n FROM a) SELECT 1 FROM c WHERE n > 1", [f"`n`: {X}"]),
        ("WITH c AS (SELECT * FROM a) SELECT 1 FROM c WHERE y > 1", [f"`y`: {Y}"]),
        ("WITH c(n) AS (SELECT x FROM a) SELECT 1 FROM c WHERE n > 1", [f"`n`: {X}"]),
        ("WITH c(n) AS (SELECT x FROM a) SELECT 1 FROM c AS t(m) WHERE m > 1", [f"`m`: {X}"]),
        # A CTE named like the table it reads.
        ("WITH a AS (SELECT * FROM a) SELECT 1 FROM a WHERE x > 1", [f"`x`: {X}"]),
        ("SELECT 1 FROM (SELECT x AS n FROM a) WHERE n > 1", [f"`n`: {X}"]),
        ("SELECT 1 FROM (SELECT x + 1 AS n FROM a) WHERE n > 1", [f"`n`: {COMPUTED}"]),
        (
            "SELECT 1 FROM (SELECT x FROM a UNION ALL SELECT x FROM b) WHERE x > 1",
            [f"`x`: {COMPUTED}"],
        ),
        # Correlated: found in the query around it.
        (
            "SELECT (SELECT 1 FROM b WHERE z > y) FROM a",
            [
                "`z`: not known to be NOT NULL as `b.z`",
                f"`y`: {Y}",
            ],
        ),
    ],
)
def test_a_column_is_followed_to_its_table(con, sql, facts):
    assert involved(con, sql, "> -> >=") == facts


def test_an_outer_join_can_add_nulls_but_not_in_its_own_condition(con):
    sql = "SELECT 1 FROM a LEFT JOIN b ON b.x > 1"
    known = "`b.x`: NOT NULL (DDL) as `b.x`"
    assert involved(con, sql, "> -> >=") == [known]
    sql = "SELECT 1 FROM a LEFT JOIN b ON true WHERE b.x > 1"
    assert involved(con, sql, "> -> >=") == [f"{known}, but read through an outer join"]
    sql = "SELECT 1 FROM b RIGHT JOIN a ON true WHERE a.x > 1"
    assert involved(con, sql, "> -> >=") == [f"`a.x`: {X}"]
    sql = "SELECT 1 FROM b RIGHT JOIN a ON true WHERE b.x > 1"
    assert involved(con, sql, "> -> >=") == [f"{known}, but read through an outer join"]


@pytest.mark.parametrize(
    ("sql", "change", "facts"),
    [
        ("SELECT y FROM a WHERE x > 1", "drop WHERE", [f"`x`: {X}"]),
        ("SELECT y FROM a WHERE x > 1 AND y > 1", "drop condition 2 of 2", [f"`y`: {Y}"]),
        ("SELECT y FROM a WHERE x > 1", "add DISTINCT", [f"`y`: {Y}"]),
        ("SELECT * FROM a", "add DISTINCT", ["`*`: every column, not listed"]),
        (
            "SELECT 1 FROM a JOIN b ON a.x = b.z",
            "INNER JOIN -> LEFT JOIN",
            [
                f"`a.x`: {X}",
                "`b.z`: not known to be NOT NULL as `b.z`",
            ],
        ),
    ],
)
def test_only_the_changed_part_counts(con, sql, change, facts):
    assert involved(con, sql, change) == facts
