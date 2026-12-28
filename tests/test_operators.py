"""Each operator against results worked out by hand, and where it must refuse."""

import subprocess
import sys

import pytest
from conftest import CORPUS

from layer_a.mutate import OPERATORS, changed_trees, get, mutants, parse, replaced, walk

N = None
A_LEFT_B = "SELECT a.x, b.z FROM a LEFT JOIN b ON a.x = b.x"
UNION_ALL = "SELECT x FROM a UNION ALL SELECT x FROM b"
CHAIN = "SELECT x FROM a UNION ALL SELECT x FROM b UNION ALL SELECT 9"
AND = "SELECT x FROM a WHERE x > 1 AND y IS NOT NULL"
TWO_KEYS = "SELECT count(*) FROM (VALUES (1, 1), (1, 2)) t(p, q) GROUP BY p, q"

# operator, change, query, its rows, the mutant's rows
CASES = [
    ("join_type", "LEFT JOIN -> INNER JOIN", A_LEFT_B,
     [(1, N), (2, "two"), (2, "two"), (3, N)], [(2, "two"), (2, "two")]),
    ("join_type", "LEFT JOIN -> RIGHT JOIN", A_LEFT_B,
     [(1, N), (2, "two"), (2, "two"), (3, N)], [(2, "two"), (2, "two"), (N, "four")]),
    ("join_type", "LEFT JOIN -> FULL JOIN", A_LEFT_B,
     [(1, N), (2, "two"), (2, "two"), (3, N)],
     [(1, N), (2, "two"), (2, "two"), (3, N), (N, "four")]),
    ("join_type", "SEMI JOIN -> ANTI JOIN", "SELECT x FROM a SEMI JOIN b USING (x)",
     [(2,), (2,)], [(1,), (3,)]),
    ("distinct_drop", "drop DISTINCT", "SELECT DISTINCT x FROM a",
     [(1,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    ("distinct_drop", "drop DISTINCT ON", "SELECT DISTINCT ON (x) x FROM a ORDER BY x",
     [(1,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    ("distinct_add", "add DISTINCT", "SELECT x FROM a",
     [(1,), (2,), (2,), (3,)], [(1,), (2,), (3,)]),
    ("aggregate", "sum() -> avg()", "SELECT sum(x) FROM a", [(8,)], [(2.0,)]),
    ("aggregate", "min() -> max()", "SELECT min(x) FROM a", [(1,)], [(3,)]),
    ("aggregate", "count(x) -> count(*)", "SELECT count(y) FROM a", [(3,)], [(4,)]),
    ("aggregate", "count(DISTINCT x) -> count(x)", "SELECT count(DISTINCT x) FROM a",
     [(3,)], [(4,)]),
    ("set_operation", "UNION ALL -> UNION", UNION_ALL,
     [(1,), (2,), (2,), (2,), (3,), (4,)], [(1,), (2,), (3,), (4,)]),
    ("set_operation", "UNION ALL -> INTERSECT", UNION_ALL,
     [(1,), (2,), (2,), (2,), (3,), (4,)], [(2,)]),
    ("set_operation", "UNION ALL -> EXCEPT", UNION_ALL,
     [(1,), (2,), (2,), (2,), (3,), (4,)], [(1,), (3,)]),
    ("set_operation", "UNION ALL -> EXCEPT (number 1)", CHAIN,
     [(1,), (2,), (2,), (2,), (3,), (4,), (9,)], [(1,), (3,), (9,)]),
    ("set_operation", "UNION ALL -> EXCEPT (number 2)", CHAIN,
     [(1,), (2,), (2,), (2,), (3,), (4,), (9,)], [(1,), (2,), (3,), (4,)]),
    ("group_drop", "drop GROUP BY key 2", TWO_KEYS, [(1,), (1,)], [(2,)]),
    ("order_drop", "drop ORDER BY key 1", "SELECT x FROM a ORDER BY x DESC, y LIMIT 1",
     [(3,)], [(1,)]),
    ("order_drop", "drop ORDER BY key 1", "SELECT x FROM a ORDER BY x DESC LIMIT 1",
     [(3,)], [(1,)]),
    ("filter_drop", "drop WHERE", "SELECT x FROM a WHERE x > 1",
     [(2,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    ("filter_drop", "drop HAVING", "SELECT x FROM a GROUP BY x HAVING count(*) > 1",
     [(2,)], [(1,), (2,), (3,)]),
    ("filter_drop", "drop FILTER", "SELECT count(*) FILTER (WHERE x > 1) FROM a", [(3,)], [(4,)]),
    ("filter_drop", "drop condition 1 of 2", AND, [(2,), (2,)], [(1,), (2,), (2,)]),
    ("filter_drop", "drop condition 2 of 2", AND, [(2,), (2,)], [(2,), (2,), (3,)]),
    ("filter_drop", "drop condition 2 of 2", "SELECT a.x FROM a JOIN b ON a.x = b.x AND z = 'q'",
     [], [(2,), (2,)]),
    ("comparison", "> -> >=", "SELECT x FROM a WHERE x > 2", [(3,)], [(2,), (2,), (3,)]),
    ("comparison", "> -> =", "SELECT x FROM a WHERE x > 2", [(3,)], [(2,), (2,)]),
    ("comparison", ">= -> >", "SELECT x FROM a WHERE x >= 2", [(2,), (2,), (3,)], [(3,)]),
    ("comparison", "< -> <=", "SELECT x FROM a WHERE x < 2", [(1,)], [(1,), (2,), (2,)]),
    ("comparison", "<= -> <", "SELECT x FROM a WHERE x <= 2", [(1,), (2,), (2,)], [(1,)]),
    ("comparison", "= -> >=", "SELECT x FROM a WHERE x = 2", [(2,), (2,)], [(2,), (2,), (3,)]),
    ("comparison", "= -> <=", "SELECT x FROM a WHERE x = 2", [(2,), (2,)], [(1,), (2,), (2,)]),
    ("comparison", "<> -> =", "SELECT x, x <> 2 FROM a WHERE x > 1",
     [(2, False), (2, False), (3, True)], [(2, True), (2, True), (3, False)]),
    ("logic", "AND -> OR", AND, [(2,), (2,)], [(1,), (2,), (2,), (3,)]),
    ("logic", "OR -> AND", "SELECT x FROM a WHERE x = 1 OR y = 20", [(1,), (2,), (2,)], []),
    ("arithmetic", "+ -> -", "SELECT x + 1 FROM a WHERE x < 2", [(2,)], [(0,)]),
    ("arithmetic", "- -> +", "SELECT x - 1 FROM a WHERE x < 2", [(0,)], [(2,)]),
    ("between", "BETWEEN excludes its lower bound", "SELECT x FROM a WHERE x BETWEEN 1 AND 2",
     [(1,), (2,), (2,)], [(2,), (2,)]),
    ("between", "BETWEEN excludes its upper bound", "SELECT x FROM a WHERE x BETWEEN 1 AND 2",
     [(1,), (2,), (2,)], [(1,)]),
    ("like", "LIKE '%o%' -> 'o%'", "SELECT z FROM b WHERE z LIKE '%o%'",
     [("four",), ("two",)], []),
    ("like", "LIKE '%o%' -> '%o'", "SELECT z FROM b WHERE z LIKE '%o%'",
     [("four",), ("two",)], [("two",)]),
    ("is_null", "IS NULL -> IS NOT NULL", "SELECT x, y IS NULL FROM a WHERE x <> 2",
     [(1, False), (3, True)], [(1, True), (3, False)]),
    ("null_as_value", "= -> IS NOT DISTINCT FROM",
     "SELECT count(*) FROM a p JOIN a q ON p.y = q.y", [(5,)], [(6,)]),
    ("null_as_value", "<> -> IS DISTINCT FROM", "SELECT x FROM a WHERE y <> 10",
     [(2,), (2,)], [(2,), (2,), (3,)]),
    ("coalesce_drop", "COALESCE(x, ...) -> x", "SELECT coalesce(y, 0) FROM a WHERE x = 3",
     [(0,)], [(N,)]),
]  # fmt: skip


def rows(con, sql):
    return sorted(con.execute(sql).fetchall(), key=repr)


@pytest.mark.parametrize(
    ("operator", "change", "sql", "before", "after"), CASES, ids=[f"{c[0]}: {c[1]}" for c in CASES]
)
def test_the_mutant_gives_the_worked_out_rows(con, operator, change, sql, before, after):
    found = [m for m in mutants(con, sql) if (m.operator, m.change) == (operator, change)]
    assert len(found) == 1
    assert rows(con, sql) == sorted(before, key=repr)
    assert rows(con, found[0].sql) == sorted(after, key=repr)


def test_every_operator_has_a_case():
    names = {operator.__name__ for family in OPERATORS.values() for operator in family}
    assert {case[0] for case in CASES} == names


# Operator, and a query it must leave alone.
REFUSALS = [
    ("distinct_add", "SELECT x, count(*) FROM a GROUP BY x"),
    ("distinct_add", "SELECT sum(x) FROM a"),
    ("distinct_drop", "SELECT DISTINCT x FROM a UNION SELECT DISTINCT x FROM b"),
    ("order_drop", "SELECT count(*) FROM (SELECT x FROM a ORDER BY x)"),
    ("group_drop", "SELECT x FROM a GROUP BY x"),
    ("group_drop", "SELECT x, y FROM a GROUP BY ROLLUP (x, y)"),
    ("comparison", "SELECT x FROM a WHERE x <> 1"),  # a negated filter: filter_drop is harder
    ("is_null", "SELECT x FROM a WHERE x > 1 AND y IS NULL"),
    ("arithmetic", "SELECT -x FROM a"),
    ("like", "SELECT z FROM b WHERE z LIKE z"),
    ("join_type", "SELECT * FROM a CROSS JOIN b"),
    ("set_operation", "SELECT x FROM a UNION BY NAME SELECT x FROM b"),
]


@pytest.mark.parametrize(("operator", "sql"), REFUSALS)
def test_an_operator_refuses(con, operator, sql):
    con.execute(sql)  # the query itself is valid
    assert operator not in {m.operator for m in mutants(con, sql)}


def test_distinct_is_not_added_where_duplicates_cannot_be_seen(con):
    sql = "SELECT x FROM a WHERE x IN (SELECT x FROM b)"
    assert [m.path for m in mutants(con, sql) if m.operator == "distinct_add"] == [
        ("statements", 0, "node")
    ]
    # Under a LIMIT the duplicates decide which rows are kept.
    sql = "SELECT x FROM a WHERE x IN (SELECT x FROM b LIMIT 1)"
    assert len([m for m in mutants(con, sql) if m.operator == "distinct_add"]) == 2


@pytest.mark.parametrize("sql", CORPUS)
def test_only_the_reported_node_changes(con, sql):
    """Put the original node back, and only a kept column name may differ."""
    tree = parse(con, sql)
    for path, _, operator, change, new in changed_trees(con, tree):
        assert get(new, path) != get(tree, path), (operator, change)
        restored = replaced(new, path, get(tree, path))
        for (where, before), (_, after) in zip(walk(tree), walk(restored), strict=True):
            named = where[-2:-1] == ("select_list",)
            if named and after["alias"] != before["alias"]:
                assert before["alias"] == "" and where == path[: len(where)]
                after["alias"] = ""
        assert restored == tree, (operator, change)


@pytest.mark.parametrize("sql", CORPUS)
def test_mutants_keep_the_column_names(con, sql):
    names = [column[0] for column in con.execute(sql).description]
    for mutant in mutants(con, sql):
        try:
            changed = con.execute(mutant.sql).description
        except Exception:
            continue  # an invalid mutant; test_filters covers those
        assert [column[0] for column in changed] == names, mutant


def test_the_line_counts_bytes_not_characters(con):
    sql = "SELECT 'éééééééé' AS s,\n  x\nFROM a\nWHERE x > 2\n\n\nORDER BY 1"
    lines = {m.operator: m.line for m in mutants(con, sql)}
    assert lines["comparison"] == 4


def test_a_change_is_reported_on_its_own_line(con):
    sql = """SELECT x, count(*)
    FROM a
    WHERE x > 1
      AND y IS NOT NULL
    GROUP BY x,
      y
    HAVING count(*) > 0
    ORDER BY x,
      y"""
    lines = {(m.operator, m.change): m.line for m in mutants(con, sql)}
    assert lines["filter_drop", "drop condition 1 of 2"] == 3
    assert lines["filter_drop", "drop condition 2 of 2"] == 4
    assert lines["group_drop", "drop GROUP BY key 2"] == 6
    assert lines["filter_drop", "drop HAVING"] == 7
    assert lines["order_drop", "drop ORDER BY key 1"] == 8
    assert lines["order_drop", "drop ORDER BY key 2"] == 9


def test_a_dropped_condition_is_found_beside_an_or(con):
    sql = "SELECT x FROM a WHERE (x = 1 OR x = 2)\n AND y = 20"
    lines = {m.change: m.line for m in mutants(con, sql) if m.operator == "filter_drop"}
    assert lines == {"drop condition 1 of 2": 1, "drop condition 2 of 2": 2}


def test_names_are_unique_and_the_same_in_another_process(con, tmp_path):
    query = tmp_path / "q.sql"
    query.write_text(CORPUS[3])
    names = [m.name for m in mutants(con, CORPUS[3])]
    assert len(set(names)) == len(names) > 5
    command = [sys.executable, "-m", "layer_a.mutate", str(query)]
    out = subprocess.run(command, capture_output=True, text=True, check=True).stdout
    assert [line.split()[0] for line in out.splitlines()[:-1]] == names


def test_layout_does_not_change_the_names(con):
    one = mutants(con, "SELECT x FROM a WHERE x > 1")
    two = mutants(con, "select x\nfrom a  -- a comment\nwhere x > 1")
    assert [m.name for m in one] == [m.name for m in two]


@pytest.mark.parametrize("sql", ["CREATE TABLE z (i INTEGER)", "SELEC 1", "SELECT 1; SELECT 2"])
def test_anything_but_one_select_is_an_error(con, sql):
    with pytest.raises(ValueError):
        mutants(con, sql)
