"""Each operator against results worked out by hand, and where it must refuse."""

import subprocess
import sys
from functools import partial

import duckdb
import pytest
from conftest import CORPUS, SCHEMA

from pytest_duckmut.mutate import OPERATORS, changed_trees, mutants
from pytest_duckmut.tree import AGGREGATES, get, parse, replaced, walk

everything = partial(mutants, off=(), rules=False)

N = None
A_LEFT_B = "SELECT a.x, b.z FROM a LEFT JOIN b ON a.x = b.x"
UNION_ALL = "SELECT x FROM a UNION ALL SELECT x FROM b"
CHAIN = "SELECT x FROM a UNION ALL SELECT x FROM b UNION ALL SELECT 9"
AND = "SELECT x FROM a WHERE x > 1 AND y IS NOT NULL"
FRAME = "SELECT sum(x) OVER (ORDER BY x ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) FROM a"
RANK = "SELECT x, rank() OVER (ORDER BY x) FROM a"
QUALIFY = "SELECT x FROM a QUALIFY count(*) OVER (PARTITION BY x) > 1"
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
    ("aggregate", "sum(DISTINCT x) -> sum(x)", "SELECT sum(DISTINCT y) FROM a", [(30,)], [(50,)]),
    ("aggregate", "avg(DISTINCT x) -> avg(x)", "SELECT avg(DISTINCT y) FROM a", [(15,)], [(50 / 3,)]),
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
    ("group_distinct_drop", "drop GROUP BY", "SELECT x FROM a GROUP BY x",
     [(1,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    ("group_distinct_drop", "drop GROUP BY", "SELECT x + 1 AS up FROM a GROUP BY ALL ORDER BY up",
     [(2,), (3,), (4,)], [(2,), (3,), (3,), (4,)]),
    ("group_distinct_drop", "drop GROUP BY", "SELECT 0 FROM a WHERE x > 1 GROUP BY x",
     [(0,), (0,)], [(0,), (0,), (0,)]),
    ("group_distinct_drop", "drop GROUP BY",
     "SELECT x, (SELECT max(x) FROM b) FROM a WHERE x = 2 GROUP BY 1", [(2, 4)], [(2, 4), (2, 4)]),
    # The GROUP BY comes before the window, and the IN after it.
    ("group_distinct_drop", "drop GROUP BY",
     "SELECT 1 WHERE 4 IN (SELECT row_number() OVER () FROM a GROUP BY x)", [], [(1,)]),
    ("order_drop", "drop ORDER BY key 1", "SELECT x FROM a ORDER BY x DESC, y LIMIT 1",
     [(3,)], [(1,)]),
    ("order_drop", "drop ORDER BY key 1", "SELECT x FROM a ORDER BY x DESC LIMIT 1",
     [(3,)], [(1,)]),
    ("order_drop", "drop ORDER BY key 2", "SELECT p, q FROM (SELECT DISTINCT ON (p) p, q "
     "FROM (VALUES (1, 5), (1, 7)) t(p, q) ORDER BY p, q DESC)", [(1, 7)], [(1, 5)]),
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
    ("frame_mode", "RANGE -> ROWS", "SELECT sum(x) OVER (ORDER BY x) FROM a",
     [(1,), (5,), (5,), (8,)], [(1,), (3,), (5,), (8,)]),
    ("frame_mode", "ROWS -> RANGE", FRAME, [(1,), (3,), (4,), (5,)], [(1,), (5,), (5,), (7,)]),
    ("frame_bound", "frame bound 1 -> 2", FRAME,
     [(1,), (3,), (4,), (5,)], [(1,), (3,), (5,), (7,)]),
    ("frame_bound", "frame bound 1 -> 0", FRAME,
     [(1,), (3,), (4,), (5,)], [(1,), (2,), (2,), (3,)]),
    ("partition_drop", "drop PARTITION BY key 1", "SELECT x, count(*) OVER (PARTITION BY x) FROM a",
     [(1, 1), (2, 2), (2, 2), (3, 1)], [(1, 4), (2, 4), (2, 4), (3, 4)]),
    ("lag_lead", "lag() -> lead()", "SELECT x, lag(x) OVER (ORDER BY x) FROM a",
     [(1, N), (2, 1), (2, 2), (3, 2)], [(1, 2), (2, 2), (2, 3), (3, N)]),
    ("lag_lead", "lead() -> lag()", "SELECT x, lead(x) OVER (ORDER BY x) FROM a",
     [(1, 2), (2, 2), (2, 3), (3, N)], [(1, N), (2, 1), (2, 2), (3, 2)]),
    ("ranking", "rank() -> dense_rank()", RANK,
     [(1, 1), (2, 2), (2, 2), (3, 4)], [(1, 1), (2, 2), (2, 2), (3, 3)]),
    ("ranking", "rank() -> row_number()", RANK,
     [(1, 1), (2, 2), (2, 2), (3, 4)], [(1, 1), (2, 2), (2, 3), (3, 4)]),
    ("qualify_drop", "drop QUALIFY", QUALIFY, [(2,), (2,)], [(1,), (2,), (2,), (3,)]),
    ("qualify_drop", "drop QUALIFY condition 1 of 2", f"{QUALIFY} AND x < 3",
     [(2,), (2,)], [(1,), (2,), (2,)]),
    ("qualify_drop", "drop QUALIFY condition 1 of 2",
     "SELECT x FROM a WHERE x > 1 QUALIFY row_number() OVER (ORDER BY x) < 2 AND y > 0",
     [(2,)], [(2,), (2,)]),
    ("qualify_drop", "drop QUALIFY condition 1 of 2",
     "SELECT x FROM a GROUP BY x QUALIFY row_number() OVER (ORDER BY x) < 3 AND x > 1",
     [(2,)], [(2,), (3,)]),
    ("asof_reverse", "ASOF >= -> <=", "SELECT a.x, b.x FROM a ASOF JOIN b ON a.x >= b.x",
     [(2, 2), (2, 2), (3, 2)], [(1, 2), (2, 2), (2, 2), (3, 4)]),
    ("asof_reverse", "ASOF < -> >",
     "SELECT a.x, b.x FROM a ASOF JOIN b ON a.x * 0 = b.x * 0 AND a.x < b.x",
     [(1, 2), (2, 4), (2, 4), (3, 4)], [(3, 2)]),
    ("query_order_reverse", "ORDER BY key 1: ASC -> DESC", "SELECT x FROM a ORDER BY x LIMIT 1",
     [(1,)], [(3,)]),
    ("query_order_reverse", "ORDER BY key 1: DESC -> ASC", "SELECT x FROM a ORDER BY x DESC LIMIT 2",
     [(2,), (3,)], [(1,), (2,)]),
    ("query_order_reverse", "ORDER BY key 2: ASC -> DESC",
     "SELECT DISTINCT ON (p) p, q FROM (VALUES (1, 1), (1, 2)) t(p, q) ORDER BY p, q",
     [(1, 1)], [(1, 2)]),
    ("order_reverse", "ORDER BY key 1: ASC -> DESC", "SELECT x, rank() OVER (ORDER BY x) FROM a",
     [(1, 1), (2, 2), (2, 2), (3, 4)], [(1, 4), (2, 2), (2, 2), (3, 1)]),
    ("order_reverse", "ORDER BY key 1: DESC -> ASC",
     "SELECT string_agg(z, ',' ORDER BY x DESC NULLS FIRST) FROM b", [("four,two",)],
     [("two,four",)]),
    ("constant", "1 -> 2", "SELECT x FROM a WHERE x > 1", [(2,), (2,), (3,)], [(3,)]),
    ("constant", "2 -> 1", "SELECT x FROM a WHERE 2 > x", [(1,)], []),
    ("constant", "2 -> 1", "SELECT x FROM a WHERE x >= 2",
     [(2,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    ("constant", "2 -> 1", "SELECT x FROM a WHERE x BETWEEN 2 AND x",
     [(2,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    ("constant", "3 -> 4", "SELECT x * 3 FROM a WHERE x IS NOT DISTINCT FROM 1::INTEGER",
     [(3,)], [(4,)]),
    ("constant", "1 -> 2", "SELECT x FROM a ORDER BY x LIMIT 1", [(1,)], [(1,), (2,)]),
    ("constant", "1 -> 2", "SELECT x FROM a WHERE x IN (1, y)", [(1,)], [(2,), (2,)]),
    ("column_swap", "x -> y", "SELECT max(x) FROM a", [(3,)], [(20,)]),
    ("column_swap", "a.x -> a.y", "SELECT z FROM a JOIN b ON a.x = b.x", [("two",), ("two",)], []),
    ("join_swap", "p.x = q.x -> p.y = q.y", "SELECT p.x, q.x FROM a p JOIN a q ON p.x = q.x",
     [(1, 1), (2, 2), (2, 2), (2, 2), (2, 2), (3, 3)],
     [(1, 1), (2, 2), (2, 2), (2, 2), (2, 2)]),
    ("day_shift", "2026-01-03 -> 2026-01-02",
     "SELECT d::VARCHAR FROM (SELECT DATE '2026-01-01' + x AS d FROM a) WHERE d < DATE '2026-01-03'",
     [("2026-01-02",)], []),
    ("or_drop", "drop alternative 1 of 2", "SELECT x FROM a WHERE x = 1 OR x = 3",
     [(1,), (3,)], [(3,)]),
    ("or_drop", "drop alternative 2 of 3", "SELECT x FROM a WHERE x = 1 OR x = 2 OR x = 3",
     [(1,), (2,), (2,), (3,)], [(1,), (3,)]),
    ("count_column", "count(*) -> count(b.x)", "SELECT count(*) FROM a LEFT JOIN b ON a.x = b.x",
     [(4,)], [(2,)]),
    ("count_column", "count(*) -> count(a.y)", "SELECT count(*) FROM a WHERE x > 0", [(4,)], [(3,)]),
    ("count_column", "count(*) -> count(a.y)", "SELECT count(*), max(y) FROM a",
     [(4, 20)], [(3, 20)]),
    ("text", "'two' -> 'two_duckmut'", "SELECT x FROM b WHERE z = 'two'", [(2,)], []),
    ("text", "'' -> '_duckmut'", "SELECT coalesce(z, '') FROM a LEFT JOIN b USING (x)",
     [("",), ("",), ("two",), ("two",)], [("_duckmut",), ("_duckmut",), ("two",), ("two",)]),
]  # fmt: skip


def rows(con, sql):
    return sorted(con.execute(sql).fetchall(), key=repr)


@pytest.mark.parametrize(
    ("operator", "change", "sql", "before", "after"), CASES, ids=[f"{c[0]}: {c[1]}" for c in CASES]
)
def test_the_mutant_gives_the_worked_out_rows(con, operator, change, sql, before, after):
    found = [m for m in everything(con, sql) if (m.operator, m.change) == (operator, change)]
    assert len(found) == 1
    assert rows(con, sql) == sorted(before, key=repr)
    assert rows(con, found[0].sql) == sorted(after, key=repr)


def test_every_aggregate_of_duckdb_is_known(con):
    """If this fails with a new DuckDB, add the names that are missing."""
    sql = "SELECT function_name FROM duckdb_functions() WHERE function_type = 'aggregate'"
    assert {name for (name,) in con.execute(sql).fetchall()} <= AGGREGATES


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
    ("group_distinct_drop", "SELECT x, count(*) FROM a GROUP BY x"),
    ("group_distinct_drop", "SELECT x FROM a GROUP BY x ORDER BY max(y)"),
    ("group_distinct_drop", "SELECT x, grouping(x) FROM a GROUP BY x"),
    ("group_distinct_drop", "SELECT x, sum(count(*)) OVER () FROM a GROUP BY ALL"),
    ("group_distinct_drop", "SELECT x FROM a GROUP BY x HAVING count(*) > 1"),
    ("group_distinct_drop", "SELECT x, y FROM a GROUP BY ROLLUP (x, y)"),
    ("group_distinct_drop", "SELECT DISTINCT x FROM a GROUP BY x"),
    ("group_distinct_drop", "SELECT x FROM a WHERE x IN (SELECT x FROM b GROUP BY x)"),
    ("group_distinct_drop", "SELECT x FROM a GROUP BY x UNION SELECT x FROM b"),
    ("comparison", "SELECT x FROM a WHERE x <> 1"),  # a negated filter: filter_drop is harder
    ("is_null", "SELECT x FROM a WHERE x > 1 AND y IS NULL"),
    ("arithmetic", "SELECT -x FROM a"),
    ("like", "SELECT z FROM b WHERE z LIKE z"),
    ("join_type", "SELECT * FROM a CROSS JOIN b"),
    ("set_operation", "SELECT x FROM a UNION BY NAME SELECT x FROM b"),
    ("frame_mode", "SELECT rank() OVER (ORDER BY x) FROM a"),  # has no use for a frame
    ("frame_mode", "SELECT sum(x) OVER (PARTITION BY y) FROM a"),
    ("frame_mode", "SELECT sum(x) OVER (ORDER BY x, y ROWS 1 PRECEDING) FROM a"),  # invalid
    ("frame_bound", "SELECT lag(x) OVER (ORDER BY x ROWS 1 PRECEDING) FROM a"),
    ("asof_reverse", "SELECT * FROM a JOIN b ON a.x >= b.x"),
    ("asof_reverse", "SELECT * FROM a ASOF JOIN b USING (x) WHERE a.x > 1"),
    # Its `= -> >=` is always true, so it drops the condition already.
    ("qualify_drop", "SELECT x FROM a QUALIFY row_number() OVER (ORDER BY y) = 1"),
    ("constant", "SELECT DISTINCT ON (1) x, count(*) FROM a GROUP BY 1 ORDER BY 1"),
    ("constant", "SELECT rank() OVER (PARTITION BY 1 ORDER BY 1) FROM a"),
    ("constant", "SELECT sum(x) OVER (ORDER BY x ROWS 1 PRECEDING) FROM a"),  # frame_bound
    ("constant", "SELECT x::DECIMAL(9, 2) FROM a, (VALUES (1, 2)) v"),
    ("constant", "SELECT count(1) FROM a"),
    ("constant", "SELECT x FROM a WHERE EXISTS (SELECT 1 FROM b LIMIT 1)"),
    ("constant", "SELECT 1.5, '1', DATE '2020-01-01'"),
    ("column_swap", "SELECT x, z FROM b"),  # no other of its type
    ("column_swap", "SELECT count(*) FROM a WHERE x = y"),  # nobody writes `y = y`
    ("column_swap", "SELECT x, count(*) FROM a GROUP BY x"),  # invalid
    ("column_swap", "SELECT v.c FROM (SELECT x * 2 AS c, 1 / 2 AS d FROM b) v"),  # what type?
    ("column_swap", "SELECT list_transform([1], lambda x: x + 1) FROM a"),
    ("query_order_reverse", "SELECT count(*) FROM (SELECT x FROM a ORDER BY x)"),
    ("or_drop", "SELECT x FROM a WHERE x > 1 AND y > 1"),
    ("count_column", "SELECT count(x) FROM a"),
    ("count_column", "SELECT count(*) FROM (VALUES (1)) v"),  # which column can be NULL?
    ("count_column", "SELECT x, y, count(*) FROM a GROUP BY x, y"),
    ("text", "SELECT x FROM b WHERE z <> 'two' AND z NOT IN ('four')"),  # filter_drop
    ("text", "SELECT x FROM b WHERE z LIKE '%o%' AND regexp_matches(z, 'o')"),
    ("text", "SELECT date_trunc('month', DATE '2020-01-01'), strftime(DATE '2020-01-01', '%Y')"),
    ("text", "SELECT INTERVAL '1 day', '7'::INTEGER, ('2020' || '-01-01')::DATE"),
    ("text", "SELECT x FROM a WHERE x = '1' OR current_date = '2020-01-01'"),
    ("text", "SELECT '{\"k\": 1}'::JSON ->> '$.k', {'k': 1}['k']"),
    ("text", "SELECT x FROM a, (VALUES ('v')) v WHERE EXISTS (SELECT 'one' FROM b)"),
]


@pytest.mark.parametrize(("operator", "sql"), REFUSALS)
def test_an_operator_refuses(con, operator, sql):
    con.execute(sql)  # the query itself is valid
    assert operator not in {m.operator for m in everything(con, sql)}


@pytest.mark.parametrize(("asked", "names"), [("= 1", ["rank"]), ("<= 2", ["rank", "dense_rank"])])
def test_the_two_ranks_are_one_mutant_if_only_the_first_is_asked(con, asked, names):
    sql = f"SELECT x FROM a QUALIFY row_number() OVER (ORDER BY x) {asked}"
    changes = [m.change for m in everything(con, sql) if m.operator == "ranking"]
    assert changes == [f"row_number() -> {name}()" for name in names]


# --- rules: equivalent by the query and the declared constraints ---------------------------

FAMILY = """
CREATE TABLE parent (id INTEGER PRIMARY KEY, n INTEGER);
CREATE TABLE child (
    id INTEGER NOT NULL,
    up INTEGER NOT NULL REFERENCES parent (id),
    maybe INTEGER REFERENCES parent (id)
);
"""
FAMILY_ROWS = """
INSERT INTO parent VALUES (1, 10), (2, NULL), (3, 30);
INSERT INTO child VALUES (7, 1, NULL), (8, 2, 2);
"""
EQUAL = "= -> IS NOT DISTINCT FROM"
UNEQUAL = "<> -> IS DISTINCT FROM"
TO_ALL = "UNION -> UNION ALL"
TO_INNER = "LEFT JOIN -> INNER JOIN"
A_OR_B = "SELECT x FROM a UNION SELECT x FROM b"
THREE = f"{A_OR_B} UNION SELECT 1"
UP = "SELECT c.id, p.n FROM child c LEFT JOIN parent p"
INNER_UP = "SELECT c.id, p.id FROM child c JOIN parent p"
TO_LEFT, TO_RIGHT = "INNER JOIN -> LEFT JOIN", "INNER JOIN -> RIGHT JOIN"
TO_FULL = "INNER JOIN -> FULL JOIN"
JOINED = "a JOIN b ON a.x = b.x"
A_B = f"SELECT a.x, b.z FROM {JOINED}"
TWICE = [(2, "two"), (2, "two")]
TWO_UPS = [(1, 1), (2, 2), (2, 2)]
TO_ROWS, DENSE = "RANGE -> ROWS", "rank() -> dense_rank()"
BY_ID = "SELECT id, sum(1) OVER (ORDER BY id) FROM parent"
AROUND = "SELECT first_value(x) OVER (ORDER BY x ROWS BETWEEN 1 PRECEDING AND 3 FOLLOWING) FROM a"
RANKED = "SELECT x, rank() OVER (ORDER BY x) AS r FROM a"

# Change, a query it cannot change, that query's rows.
REFUSED = {
    "a filter drops NULL and false": (EQUAL, "SELECT id FROM child WHERE maybe = 2", [(8,)]),
    "neither side can be NULL": (EQUAL, "SELECT id = up FROM child", [(False,), (False,)]),
    "an OR in a filter": (EQUAL, "SELECT id FROM child WHERE maybe = 2 OR id > 7", [(8,)]),
    "neither side of <>": (UNEQUAL, "SELECT id FROM child WHERE up <> 1", [(8,)]),
    "a CASE condition":
        (EQUAL, "SELECT CASE WHEN maybe = 2 THEN 1 ELSE 0 END FROM child", [(0,), (1,)]),
    "a join condition":
        (EQUAL, "SELECT c.id FROM child c JOIN parent p ON c.maybe = p.id", [(8,)]),
    "a column of an inner join":
        (EQUAL, "SELECT p.id, c.up = 1 FROM parent p JOIN child c ON c.up >= p.id AND c.id < 8",
         [(1, True)]),
    "through a CTE":
        (EQUAL, "WITH t(k) AS (SELECT up FROM child) SELECT k = 1 FROM t", [(True,), (False,)]),
    "a filter in a subquery":
        (EQUAL, "SELECT id FROM child WHERE id IN (SELECT 7 FROM parent WHERE n = 10)", [(7,)]),
    "a UNION under EXCEPT": (TO_ALL, f"({A_OR_B}) EXCEPT SELECT 1", [(2,), (3,), (4,)]),
    "a UNION in a UNION": (f"{TO_ALL} (number 1)", THREE, [(1,), (2,), (3,), (4,)]),
    "a UNION under IN":
        (TO_ALL, "SELECT z FROM b WHERE x IN (SELECT x FROM a UNION SELECT 2)", [("two",)]),
    "a UNION ALL under EXCEPT":
        ("UNION ALL -> UNION", f"({UNION_ALL}) EXCEPT SELECT 1", [(2,), (3,), (4,)]),
    "a foreign key": (TO_INNER, f"{UP} ON c.up = p.id", [(7, 10), (8, N)]),
    "a foreign key, the other way round": (TO_INNER, f"{UP} ON p.id = c.up", [(7, 10), (8, N)]),
    "INNER to LEFT with a foreign key": (TO_LEFT, f"{INNER_UP} ON c.up = p.id", [(7, 1), (8, 2)]),
    "INNER to RIGHT with one on the right":
        (TO_RIGHT, "SELECT c.id, p.id FROM parent p JOIN child c ON c.up = p.id",
         [(7, 1), (8, 2)]),
    "RIGHT to INNER with one on the right":
        ("RIGHT JOIN -> INNER JOIN", "SELECT c.id FROM parent p RIGHT JOIN child c ON c.up = p.id",
         [(7,), (8,)]),
    "INNER to LEFT under a WHERE":
        (TO_LEFT, f"{INNER_UP} ON c.up = p.id WHERE p.n IS NULL", [(8, 2)]),
    "INNER to LEFT before another join":
        (TO_LEFT, f"{INNER_UP} ON c.up = p.id SEMI JOIN a ON a.x = p.id AND a.y = 10", [(7, 1)]),
    "a WHERE drops the added rows": (TO_LEFT, f"{A_B} WHERE b.z = 'two'", TWICE),
    "a WHERE on the other side": (TO_RIGHT, f"{A_B} WHERE a.x > 0", TWICE),
    "a WHERE on both sides": (TO_FULL, f"{A_B} WHERE a.x > 0 AND b.x > 0", TWICE),
    "a foreign key for one side and a WHERE for the other":
        (TO_FULL, f"{INNER_UP} ON c.up = p.id WHERE c.id < 9", [(7, 1), (8, 2)]),
    "a WHERE that drops what a LEFT JOIN adds": (TO_INNER, f"{A_LEFT_B} WHERE b.x IS NOT NULL", TWICE),
    "a LEFT JOIN on the way":
        (TO_LEFT, f"{A_B} LEFT JOIN parent p ON p.n = a.y WHERE b.x = 2", TWICE),
    "a comma on the way": (TO_LEFT, f"{A_B}, parent p WHERE p.id = b.x", TWICE),
    "an IN": (TO_LEFT, f"{A_B} WHERE b.z IN ('two', 'six')", TWICE),
    "a BOOLEAN column":
        (TO_LEFT, "SELECT a.x FROM a JOIN flags f ON a.x = f.x WHERE f.yes", [(1,)]),
    "beside conditions that let NULL through":
        (TO_LEFT, f"{A_B} WHERE (a.y IS NULL OR NOT a.y = 1) AND b.x = 2", TWICE),
    "ORDER BY a key": (TO_ROWS, BY_ID, [(1, 1), (2, 2), (3, 3)]),
    "ORDER BY and PARTITION BY the keys of a GROUP BY":
        (TO_ROWS, "SELECT x, sum(count(*)) OVER (PARTITION BY y ORDER BY x) FROM a GROUP BY x, y",
         [(1, 1), (2, 2), (3, 1)]),
    "the first row of the partition":
        (TO_ROWS, "SELECT first_value(x) OVER (ORDER BY x) FROM a", [(1,)] * 4),
    "the last row of the partition":
        (TO_ROWS, "SELECT last_value(x) OVER (ORDER BY x RANGE BETWEEN CURRENT ROW AND "
         "UNBOUNDED FOLLOWING) FROM a", [(3,)] * 4),
    "the end of a frame for its first row": ("frame bound 3 -> 2", AROUND, [(1,), (1,), (2,), (2,)]),
    "a key that another one decides":
        ("drop PARTITION BY key 2", "SELECT p.id, count(*) OVER (PARTITION BY p.id, p.n) "
         "FROM parent p JOIN child c ON c.id > p.id", [(i, 2) for i in (1, 1, 2, 2, 3, 3)]),
    "a key given twice":
        ("drop PARTITION BY key 1", "SELECT x, sum(1) OVER (PARTITION BY x, x) FROM a",
         [(1, 1), (2, 2), (2, 2), (3, 1)]),
    "rank 1": (DENSE, "SELECT x FROM a QUALIFY rank() OVER (ORDER BY x DESC) = 1", [(3,)]),
    "rank 1, from the other side":
        (DENSE, "SELECT x, 2 <= rank() OVER (ORDER BY x) FROM a WHERE x < 3",
         [(1, False), (2, True), (2, True)]),
    "rank 1 of a subquery": (DENSE, f"SELECT x FROM ({RANKED}) WHERE r = 1", [(1,)]),
    "rank 1 of a CTE": (DENSE, f"WITH t AS ({RANKED}) SELECT x FROM t WHERE t.r > 1",
        [(2,), (2,), (3,)]),
    "a rank without ORDER BY":
        (DENSE, "SELECT x, rank() OVER (PARTITION BY x) FROM a",
         [(1, 1), (2, 1), (2, 1), (3, 1)]),
    "a rank without ties":
        ("rank() -> row_number()", "SELECT rank() OVER (ORDER BY id) FROM parent",
         [(1,), (2,), (3,)]),
    "a GROUP BY with a key of the table":
        ("drop GROUP BY", "SELECT n, id FROM parent GROUP BY n, id", [(10, 1), (N, 2), (30, 3)]),
    "a default that is never used": ("0 -> 1", "SELECT coalesce(id, 0) FROM child", [(7,), (8,)]),
}  # fmt: skip

# Change, a near twin of one of those, its rows, the mutant's rows.
KEPT = {
    "a GROUP BY with a key of one of two tables":
        ("drop GROUP BY", "SELECT p.id FROM parent p JOIN a ON a.x = p.id GROUP BY p.id",
         [(1,), (2,), (3,)], [(1,), (2,), (2,), (3,)]),
    "the select list shows NULL":
        (EQUAL, "SELECT id, maybe = 2 FROM child", [(7, N), (8, True)], [(7, False), (8, True)]),
    "one side can be NULL":
        (EQUAL, "SELECT id = maybe FROM child", [(N,), (False,)], [(False,), (False,)]),
    "a NOT in a filter":
        (EQUAL, "SELECT id FROM child WHERE NOT (maybe = 2 AND id < 8)", [(8,)], [(7,), (8,)]),
    "one side of <>": (UNEQUAL, "SELECT id FROM child WHERE maybe <> 1", [(8,)], [(7,), (8,)]),
    "a CASE result":
        (EQUAL, "SELECT CASE WHEN id > 0 THEN maybe = 2 END FROM child",
         [(N,), (True,)], [(False,), (True,)]),
    "both sides of a join condition":
        (EQUAL, "SELECT c.id FROM child c JOIN a ON c.maybe = a.y", [], [(7,)]),
    "a column of a left join":
        (EQUAL,
         "SELECT p.id, c.up = 1 FROM parent p LEFT JOIN child c ON c.up >= p.id AND c.id < 8",
         [(1, True), (2, N), (3, N)], [(1, True), (2, False), (3, False)]),
    "a CTE that loses the constraint":
        (EQUAL, "WITH t(k) AS (SELECT nullif(up, 2) FROM child) SELECT k = 1 FROM t",
         [(True,), (N,)], [(True,), (False,)]),
    "a subquery's value":
        (EQUAL, "SELECT (SELECT n = 10 FROM parent WHERE id < 3 AND id > 1)", [(N,)], [(False,)]),
    "a UNION under EXCEPT ALL":
        (TO_ALL, f"({A_OR_B}) EXCEPT ALL SELECT 1",
         [(2,), (3,), (4,)], [(2,), (2,), (2,), (3,), (4,)]),
    "the last UNION":
        (f"{TO_ALL} (number 2)", THREE, [(1,), (2,), (3,), (4,)], [(1,), (1,), (2,), (3,), (4,)]),
    "the first UNION ALL of three parts":
        ("UNION ALL -> UNION (number 1)", CHAIN,
         [(1,), (2,), (2,), (2,), (3,), (4,), (9,)], [(1,), (2,), (3,), (4,), (9,)]),
    "a UNION that is counted":
        (TO_ALL, "SELECT count(*) FROM (SELECT x FROM a UNION SELECT 2)", [(3,)], [(5,)]),
    "a foreign key that can be NULL":
        (TO_INNER, f"{UP} ON c.maybe = p.id", [(7, N), (8, N)], [(8, N)]),
    "a second condition":
        (TO_INNER, f"{UP} ON c.up = p.id AND p.n > 5", [(7, 10), (8, N)], [(7, 10)]),
    "a comparison that is not =":
        (TO_INNER, f"{UP} ON c.up > p.id", [(7, N), (8, 10)], [(8, 10)]),
    "another column":
        (TO_INNER, f"{UP} ON c.id = p.id", [(7, N), (8, N)], []),
    "the key's side can be missing":
        (TO_INNER, "SELECT p.id, c.id FROM parent p LEFT JOIN child c ON p.id = c.up",
         [(1, 7), (2, 8), (3, N)], [(1, 7), (2, 8)]),
    "a filtered right side":
        (TO_INNER, f"{UP.removesuffix('parent p')}(SELECT * FROM parent WHERE id > 1) p "
         "ON c.up = p.id", [(7, N), (8, N)], [(8, N)]),
    "a sampled right side":
        (TO_INNER, f"{UP} TABLESAMPLE 0 ROWS ON c.up = p.id", [(7, N), (8, N)], []),
    "a CTE with the table's name":
        (TO_INNER, f"WITH parent AS (SELECT 1 AS id, 5 AS n) {UP} ON c.up = p.id",
         [(7, 5), (8, N)], [(7, 5)]),
    "an earlier left join":
        (TO_INNER, "SELECT q.id, p.id FROM parent q FULL JOIN child c ON c.id = q.id "
         "LEFT JOIN parent p ON c.up = p.id",
         [(1, N), (2, N), (3, N), (N, 1), (N, 2)], [(N, 1), (N, 2)]),
    "INNER to LEFT after a RIGHT JOIN":
        (TO_LEFT, "SELECT a.x, p.id FROM child c RIGHT JOIN a ON c.up = a.x "
         "JOIN parent p ON c.up = p.id", TWO_UPS, [*TWO_UPS, (3, N)]),
    "INNER to LEFT with a key that can be NULL":
        (TO_LEFT, f"{INNER_UP} ON c.maybe = p.id", [(8, 2)], [(7, N), (8, 2)]),
    "INNER to RIGHT with the key on the left":
        (TO_RIGHT, f"{INNER_UP} ON c.up = p.id", [(7, 1), (8, 2)], [(7, 1), (8, 2), (N, 3)]),
    "INNER to FULL":
        ("INNER JOIN -> FULL JOIN", f"{INNER_UP} ON c.up = p.id",
         [(7, 1), (8, 2)], [(7, 1), (8, 2), (N, 3)]),
    "INNER to LEFT where an earlier join drops parents":
        (TO_LEFT, "SELECT c.id, p.id FROM child c JOIN (parent p SEMI JOIN a ON a.y = p.n) "
         "ON c.up = p.id", [(7, 1)], [(7, 1), (8, N)]),
    "a WHERE that says nothing of the added rows":
        (TO_LEFT, f"{A_B} WHERE a.x < 3", TWICE, [(1, N), *TWICE]),
    "a WHERE for one of FULL's two sides":
        (TO_FULL, f"{A_B} WHERE b.x > 0", TWICE, [*TWICE, (N, "four")]),
    "a WHERE for the side that is not missing":
        (TO_RIGHT, f"{A_B} WHERE b.x > 0", TWICE, [*TWICE, (N, "four")]),
    "IS NULL": (TO_LEFT, f"{A_B} WHERE b.x IS NULL", [], [(1, N), (3, N)]),
    "IS NOT DISTINCT FROM": (TO_LEFT, f"{A_B} WHERE b.x IS NOT DISTINCT FROM NULLIF(a.y, a.y)",
         [], [(1, N), (3, N)]),
    "IS DISTINCT FROM": (TO_LEFT, f"{A_B} WHERE b.x IS DISTINCT FROM 2", [], [(1, N), (3, N)]),
    "an OR with the other side":
        (TO_LEFT, f"{A_B} WHERE b.x = 2 OR a.x = 1", TWICE, [(1, N), *TWICE]),
    "a NOT": (TO_LEFT, f"{A_B} WHERE NOT (b.x = 2 AND a.x = 2)", [], [(1, N), (3, N)]),
    "a COALESCE": (TO_LEFT, f"{A_B} WHERE coalesce(b.x, 2) = 2", TWICE, [(1, N), *TWICE, (3, N)]),
    "a CASE": (TO_LEFT, f"{A_B} WHERE CASE WHEN b.x = 2 THEN a.x = 2 ELSE true END",
         TWICE, [(1, N), *TWICE, (3, N)]),
    "a macro": (TO_LEFT, f"{A_B} WHERE two(b.x) = 2", TWICE, [(1, N), *TWICE, (3, N)]),
    "a + that takes NULL for an empty list":
        (TO_LEFT, "SELECT a.x FROM a JOIN flags f ON a.x = f.x WHERE f.list + [1] = [1]",
         [(1,)], [(1,), (2,), (2,), (3,)]),
    "a name of the select list":
        (TO_LEFT, "SELECT coalesce(b.x, 2) AS two FROM a JOIN b ON a.x = b.x WHERE two = 2",
         [(2,), (2,)], [(2,)] * 4),
    "the ON of a later LEFT JOIN":
        (TO_LEFT, f"{A_B} LEFT JOIN parent p ON p.id = b.x", TWICE, [(1, N), *TWICE, (3, N)]),
    "the ON of a later FULL JOIN":
        (TO_LEFT, f"{A_B} FULL JOIN parent p ON p.id = b.x AND p.id = 2",
         [*TWICE, (N, N), (N, N)], [(1, N), *TWICE, (3, N), (N, N), (N, N)]),
    "the ON of a later ANTI JOIN":
        (TO_LEFT, f"{A_B} ANTI JOIN parent p ON p.id = b.x", [], [(1, N), (3, N)]),
    "a later POSITIONAL JOIN":
        (TO_RIGHT, "SELECT b.z, p.id FROM b JOIN a ON a.x = b.x POSITIONAL JOIN parent p "
         "WHERE b.x = 2", [("two", 1), ("two", 2)], [("two", 2), ("two", 3)]),
    "a sample of the joined rows":
        (TO_LEFT, f"{A_B} WHERE b.x = 2 USING SAMPLE reservoir(2 ROWS) REPEATABLE (2)", TWICE, []),
    "ORDER BY a key after a join":
        (TO_ROWS, "SELECT sum(1) OVER (ORDER BY p.id) FROM parent p JOIN child c ON c.id > p.id",
         [(2,), (2,), (4,), (4,), (6,), (6,)], [(1,), (2,), (3,), (4,), (5,), (6,)]),
    "ORDER BY something else than the keys of a GROUP BY":
        (TO_ROWS, "SELECT sum(1) OVER (ORDER BY y IS NULL) FROM a GROUP BY x, y",
         [(2,), (2,), (3,)], [(1,), (2,), (3,)]),
    "an offset in rows or in values":
        ("ROWS -> RANGE", "SELECT sum(1) OVER (ORDER BY id ROWS 1 PRECEDING) FROM parent WHERE id <> 2",
         [(1,), (2,)], [(1,), (1,)]),
    "the first row with a value":
        (TO_ROWS, "SELECT first_value(nullif(x, 1) IGNORE NULLS) OVER (ORDER BY x > 2) FROM a",
         [(2,), (2,), (2,), (2,)], [(N,), (2,), (2,), (2,)]),
    "the start of a frame for its first row":
        ("frame bound 1 -> 2", AROUND, [(1,), (1,), (2,), (2,)], [(1,), (1,), (1,), (2,)]),
    "the end of a frame without its current row":
        ("frame bound 1 -> 0", "SELECT x, first_value(x) OVER (ORDER BY x ROWS BETWEEN UNBOUNDED "
         "PRECEDING AND 1 FOLLOWING EXCLUDE CURRENT ROW) FROM a",
         [(1, 2), (2, 1), (2, 1), (3, 1)], [(1, N), (2, 1), (2, 1), (3, 1)]),
    "the end of a frame that can be empty":
        ("frame bound 1 -> 2", "SELECT first_value(x) OVER (ORDER BY x ROWS BETWEEN 3 PRECEDING "
         "AND 1 PRECEDING) FROM a", [(N,), (1,), (1,), (1,)], [(N,), (N,), (1,), (1,)]),
    "the key that decides the other":
        ("drop PARTITION BY key 1", "SELECT id, sum(1) OVER (PARTITION BY id, n > 5) FROM parent",
         [(1, 1), (2, 1), (3, 1)], [(1, 2), (2, 1), (3, 2)]),
    "a key beside one of the two in a GROUP BY":
        ("drop PARTITION BY key 2", TWO_KEYS.replace("count(*)", "count(*) OVER (PARTITION BY p, q > 1)"),
         [(1,), (1,)], [(2,), (2,)]),
    "a key that another table's decides":
        ("drop PARTITION BY key 2", "SELECT sum(1) OVER (PARTITION BY p.id, c.id) "
         "FROM parent p JOIN child c ON c.id > p.id", [(1,)] * 6, [(2,)] * 6),
    "rank 3":
        (DENSE, "SELECT x FROM a QUALIFY rank() OVER (ORDER BY x) = 3", [], [(3,)]),
    "rank 1 to row_number":
        ("rank() -> row_number()", "SELECT x FROM a QUALIFY rank() OVER (ORDER BY x > 2) = 1",
         [(1,), (2,), (2,)], [(1,)]),
    "rank 1 of a subquery that also gives it":
        (DENSE, f"SELECT x, r FROM ({RANKED}) WHERE r <> 1", [(2, 2), (2, 2), (3, 4)],
         [(2, 2), (2, 2), (3, 3)]),
    "rank 1 of a subquery under a *":
        (DENSE, f"SELECT * FROM ({RANKED}) WHERE r <> 1", [(2, 2), (2, 2), (3, 4)],
         [(2, 2), (2, 2), (3, 3)]),
    "rank 1 of a subquery read as a whole":
        (DENSE, f"SELECT s FROM ({RANKED}) s WHERE r > 1 AND x > 2",
         [({"x": 3, "r": 4},)], [({"x": 3, "r": 3},)]),
    "rank 1 of a renamed subquery":
        (DENSE, f"SELECT q FROM ({RANKED}) s(r, q) WHERE r > 1", [(2,), (2,), (4,)], [(2,), (2,), (3,)]),
    "a rank under IN":
        (DENSE, "SELECT x FROM a WHERE x IN (SELECT rank() OVER (ORDER BY x) AS r FROM a)",
         [(1,), (2,), (2,)], [(1,), (2,), (2,), (3,)]),
    "a default that is used": ("0 -> 1", "SELECT coalesce(maybe, 0) FROM child",
         [(0,), (2,)], [(1,), (2,)]),
}  # fmt: skip


def with_change(found, change):
    return [m for m in found if m.change == change]


@pytest.fixture
def family(con):
    con.execute(FAMILY + FAMILY_ROWS)
    con.execute("CREATE TABLE flags (x INTEGER, yes BOOLEAN, list INTEGER[])")
    con.execute("INSERT INTO flags VALUES (1, true, []), (4, false, [4])")
    con.execute("CREATE MACRO two(i) AS coalesce(i, 2)")
    return con


@pytest.mark.parametrize(("change", "sql", "expected"), REFUSED.values(), ids=REFUSED.keys())
def test_a_rule_refuses(family, change, sql, expected):
    (mutant,) = with_change(everything(family, sql), change)
    assert rows(family, sql) == rows(family, mutant.sql) == sorted(expected, key=repr)
    assert with_change(mutants(family, sql, off=()), change) == []


@pytest.mark.parametrize(("change", "sql", "before", "after"), KEPT.values(), ids=KEPT.keys())
def test_a_rule_keeps_the_near_twin(family, change, sql, before, after):
    (mutant,) = with_change(mutants(family, sql, off=()), change)
    assert rows(family, sql) == sorted(before, key=repr)
    assert rows(family, mutant.sql) == sorted(after, key=repr)


# Change, a join, and a later join that always drops the rows which that change adds.
LATER_ON = [
    (TO_LEFT, f"{A_B} JOIN parent p ON p.id = b.x"),
    (TO_LEFT, f"SELECT a.x, b.z FROM parent p JOIN ({JOINED}) ON p.id = b.x"),
    (TO_LEFT, f"{A_B} JOIN parent p ON p.id BETWEEN b.x AND 2"),
    (TO_LEFT, f"{A_B} LEFT JOIN flags f ON f.x = a.x JOIN parent p ON p.id = b.x"),
    (TO_FULL, f"{A_B} JOIN parent p ON p.id = b.x WHERE a.y <> 0"),
    (TO_FULL, f"{A_B} JOIN parent p ON p.id = b.x AND p.id = a.x"),
]


def of_first_join(found, change):
    """The mutant that changes the join which the others are made on."""
    return [m for m in with_change(found, change) if is_deepest(m, found)]


def is_deepest(mutant, found):
    return len(mutant.path) == max(len(m.path) for m in found if m.operator == "join_type")


@pytest.mark.parametrize(("change", "sql"), LATER_ON)
def test_a_later_join_drops_the_added_rows(family, change, sql):
    found = everything(family, sql)
    (mutant,) = of_first_join(found, change)
    assert rows(family, sql) == rows(family, mutant.sql) == TWICE
    assert mutant.name not in {m.name for m in mutants(family, sql, off=())}


S_F = "SELECT s.k FROM s JOIN f ON s.k = f.k"
# The rows that INNER to LEFT adds are dropped, but only with them DuckDB meets a value that
# it cannot cast or add. On the right: what is changed to have none of it, so it is refused.
RAISES = [
    (f"{S_F} JOIN p ON p.b = f.k AND p.a = s.words", "s.words", "s.k"),
    (f"{S_F} JOIN p ON p.b = f.k AND p.noon = s.day", "p.noon = s.day", "p.a = s.k"),
    (f"{S_F} JOIN p ON p.b = f.k AND p.a <> s.big + s.k", "s.big + s.k", "s.big"),
]


@pytest.mark.parametrize(("sql", "part", "harmless"), RAISES)
def test_a_join_that_makes_the_query_fail_is_kept(con, sql, part, harmless):
    con.execute("SET threads = 1")
    con.execute("CREATE TABLE s (k INTEGER, words VARCHAR, day DATE, big INTEGER)")
    con.execute("INSERT INTO s VALUES (1, '1', '2020-01-01', 5)")
    con.execute("INSERT INTO s VALUES (2, 'two', '5881580-07-10', 2147483647)")
    con.execute("CREATE TABLE f (k INTEGER); INSERT INTO f VALUES (1), (3)")
    con.execute("CREATE TABLE p (a INTEGER, b INTEGER, noon TIMESTAMP)")
    con.execute(f"INSERT INTO p VALUES ({2 if 'big' in sql else 1}, 1, '2020-01-01')")
    (mutant,) = of_first_join(mutants(con, sql), TO_LEFT)
    assert rows(con, sql) == [(1,)]
    with pytest.raises(duckdb.Error, match=r"Conversion|Out of Range"):
        con.execute(mutant.sql).fetchall()
    fine = sql.replace(part, harmless)
    (same,) = of_first_join(everything(con, fine), TO_LEFT)
    assert same.name not in {m.name for m in mutants(con, fine)}


# No data tells these from the original, but the rule does not claim to know.
IN_DOUBT = {
    "a type that is not known": f"{A_B} JOIN (SELECT x + 0 AS x FROM a) c ON c.x = a.x WHERE b.x = 2",
    "text in the join's own ON": "SELECT a.x FROM a JOIN b ON a.x = b.z WHERE b.x = 2",
    "a parameter on the way": f"{A_B} WHERE b.x = 2 AND a.x = ?",
    "a function beside it": f"{A_B} WHERE b.x = 2 AND abs(a.x) = 2",
    "a volatile function beside it": f"{A_B} WHERE b.x = 2 AND random() < 2",
    "a subquery beside it": f"{A_B} WHERE b.x = 2 AND a.x IN (SELECT id FROM parent)",
    "a LATERAL subquery": f"{A_B}, LATERAL (SELECT a.x + 1 AS i) l WHERE b.x = 2",
    "a table function": f"{A_B}, unnest([a.x]) u(i) WHERE b.x = 2",
    "USING": "SELECT a.y FROM a JOIN b USING (x) WHERE b.z = 'two'",
    "a later USING": f"{A_B} JOIN (SELECT 20 AS y) c USING (y) WHERE b.x = 2",
    "a later USING of a table": f"{A_B} JOIN a c USING (y) WHERE b.x = 2",
    "NATURAL": "SELECT a.y FROM a NATURAL JOIN b WHERE b.z = 'two'",
    "a later SEMI JOIN": f"{A_B} SEMI JOIN parent p ON p.id = a.x WHERE b.x = 2",
    "a later ASOF JOIN": f"{A_B} ASOF JOIN parent p ON a.x >= p.id WHERE b.x = 2",
    "a later RIGHT JOIN": f"{A_B} RIGHT JOIN parent p ON p.id = a.x WHERE b.x = 2",
    "a POSITIONAL JOIN after the drop":
        f"{A_B} JOIN parent p ON p.id = b.x POSITIONAL JOIN flags f",
    "to the right of a LEFT JOIN":
        f"SELECT p.id FROM parent p LEFT JOIN ({JOINED}) ON p.id = a.x WHERE b.x = 2",
    "a filter in the query around it": f"SELECT * FROM (SELECT b.x FROM {JOINED}) WHERE x = 2",
}  # fmt: skip


@pytest.mark.parametrize("sql", IN_DOUBT.values(), ids=IN_DOUBT.keys())
def test_a_join_is_kept_in_doubt(family, sql):
    assert of_first_join(mutants(family, sql), TO_LEFT)


def test_a_parameter_can_be_the_key_of_the_join_itself(family):
    sql = f"WITH a AS (SELECT unnest(?) AS x) {A_B} WHERE b.x = 2"
    (mutant,) = with_change(everything(family, sql), TO_LEFT)
    for text in (sql, mutant.sql):
        assert family.execute(text, [[1, 2, 2]]).fetchall() == TWICE
    assert with_change(mutants(family, sql), TO_LEFT) == []
    assert with_change(mutants(family, sql.replace("unnest(?)", "abs(?)")), TO_LEFT)


# Each reads a column named like a NOT NULL one that is not it, or is no longer.
LOOKALIKES = {
    "ROLLUP": "SELECT up = 1 FROM child GROUP BY ROLLUP (up)",
    "ROLLUP in a CTE":
        "WITH t AS (SELECT up FROM child GROUP BY ROLLUP (up)) SELECT up = 1 FROM t",
    "ROLLUP under a *":
        "WITH t AS (SELECT * FROM (SELECT up FROM child) GROUP BY ROLLUP (up)) SELECT up = 1 FROM t",
    "* REPLACE": "SELECT up = 1 FROM (SELECT * REPLACE (NULL::INTEGER AS up) FROM child)",
    "a lambda's parameter": "SELECT list_transform([NULL, 1], lambda up: up = 1) FROM child",
    "a table function":
        "SELECT (SELECT bool_and(up = 1) FROM unnest([NULL::INTEGER]) u(up)) FROM child",
    "a view": "SELECT (SELECT bool_and(up = 1) FROM nothing) FROM child",
    "a struct": "SELECT (SELECT bool_and(c.up = 1) FROM (SELECT {'up': NULL::INTEGER} AS c)) "
        "FROM child c",
    "POSITIONAL JOIN": "SELECT c.up = 1 FROM a POSITIONAL JOIN child c",
    "a later CTE":
        "WITH t AS (SELECT * FROM a), a AS (SELECT up AS y FROM child) SELECT y = 1 FROM t",
    "a CTE's own name": "WITH a AS (SELECT 1 AS y, y = 1 AS e FROM a) SELECT e FROM a",
    "a recursive CTE":
        "WITH RECURSIVE a AS (SELECT 1 AS y, true AS e UNION ALL "
        "SELECT NULL, y = 1 FROM a WHERE e) SELECT e FROM a",
    "UNION": "SELECT up = 1 FROM (SELECT up FROM child UNION ALL SELECT NULL)",
    "a temporary table": "SELECT id = 1 FROM parent",
    "JSON": "SELECT j = 1 FROM holders",
    "a UNION type": "SELECT u = 1 FROM holders",
}  # fmt: skip


@pytest.mark.parametrize("sql", LOOKALIKES.values(), ids=LOOKALIKES.keys())
def test_a_lookalike_of_a_not_null_column_is_kept(family, sql):
    family.execute("CREATE VIEW nothing AS SELECT NULL::INTEGER AS up")
    family.execute("CREATE TEMP TABLE parent AS SELECT NULL::INTEGER AS id")
    family.execute("CREATE TABLE holders (j JSON NOT NULL, u UNION(i INTEGER) NOT NULL)")
    family.execute("INSERT INTO holders VALUES ('null', union_value(i := NULL::INTEGER))")
    (mutant,) = with_change(mutants(family, sql, off=()), EQUAL)
    assert family.execute(sql).fetchall() != family.execute(mutant.sql).fetchall()


# Change, query, tables with a gap for the constraint, and the constraint.
CONSTRAINTS = [
    (EQUAL, "SELECT k = 1 FROM t", "CREATE TABLE t (k INTEGER {})", "NOT NULL"),
    (EQUAL, "SELECT k = 1 FROM t", "CREATE TABLE t (k INTEGER {})", "PRIMARY KEY"),
    (UNEQUAL, "SELECT k FROM s.t WHERE k <> 1",
     "CREATE SCHEMA s; CREATE TABLE t (k INTEGER NOT NULL); CREATE TABLE s.t (k INTEGER {})",
     "NOT NULL"),
    (TO_INNER, "SELECT * FROM t LEFT JOIN p ON t.k = p.i",
     "CREATE TABLE p (i INTEGER PRIMARY KEY); CREATE TABLE t (k INTEGER NOT NULL {})",
     "REFERENCES p (i)"),
    (TO_INNER, "SELECT * FROM t LEFT JOIN p ON t.k = p.i",
     "CREATE TABLE p (i INTEGER PRIMARY KEY); CREATE TABLE t (k INTEGER {} REFERENCES p (i))",
     "NOT NULL"),
    (TO_INNER, "SELECT * FROM t LEFT JOIN p USING (i, j)",
     "CREATE TABLE p (i INTEGER, j INTEGER, PRIMARY KEY (i, j)); "
     "CREATE TABLE t (i INTEGER NOT NULL, j INTEGER NOT NULL {})",
     ", FOREIGN KEY (i, j) REFERENCES p (i, j)"),
    (TO_LEFT, "SELECT * FROM t JOIN p ON t.k = p.i",
     "CREATE TABLE p (i INTEGER PRIMARY KEY); CREATE TABLE t (k INTEGER NOT NULL {})",
     "REFERENCES p (i)"),
    (TO_ROWS, "SELECT sum(1) OVER (ORDER BY k) FROM t", "CREATE TABLE t (k INTEGER {})",
     "PRIMARY KEY"),
    (TO_ROWS, "SELECT sum(1) OVER (ORDER BY k) FROM t", "CREATE TABLE t (k INTEGER NOT NULL {})",
     "UNIQUE"),
    # Without it, many rows can hold NULL.
    (TO_ROWS, "SELECT sum(1) OVER (ORDER BY k) FROM t", "CREATE TABLE t (k INTEGER UNIQUE {})",
     "NOT NULL"),
    (TO_ROWS, "SELECT sum(1) OVER (PARTITION BY i ORDER BY j DESC) FROM t",
     "CREATE TABLE t (i INTEGER, j INTEGER {})", ", PRIMARY KEY (j, i)"),
]  # fmt: skip


@pytest.mark.parametrize(("change", "sql", "tables", "constraint"), CONSTRAINTS)
def test_only_the_constraint_makes_a_rule_refuse(con, change, sql, tables, constraint):
    con.execute(tables.format(constraint))
    assert with_change(mutants(con, sql, off=()), change) == []
    con.execute("DROP TABLE IF EXISTS s.t" if "s.t" in tables else "DROP TABLE t")
    bare = tables[tables.rindex("CREATE TABLE") :].format("")
    con.execute(bare)
    assert len(with_change(mutants(con, sql, off=()), change)) == 1


def test_a_join_on_part_of_a_key_or_crosswise_is_kept(con):
    con.execute(
        "CREATE TABLE p (i INTEGER, j INTEGER, PRIMARY KEY (i, j));"
        "CREATE TABLE t (i INTEGER NOT NULL, j INTEGER NOT NULL,"
        " FOREIGN KEY (i, j) REFERENCES p (i, j))"
    )
    for on in ("t.i = p.i", "t.i = p.j AND t.j = p.i"):
        sql = f"SELECT * FROM t LEFT JOIN p ON {on}"
        assert len(with_change(mutants(con, sql), TO_INNER)) == 1, on


def test_a_key_compared_within_one_side_is_kept(con):
    con.execute("CREATE TABLE t (i INTEGER PRIMARY KEY, up INTEGER NOT NULL REFERENCES t (i))")
    sql = "SELECT * FROM t LEFT JOIN t u ON u.i = u.up"
    assert len(with_change(mutants(con, sql), TO_INNER)) == 1
    assert with_change(mutants(con, sql.replace("u.up", "t.up")), TO_INNER) == []


def test_a_key_on_text_can_tie(con):
    """Its values differ, but an ORDER BY can ignore their case."""
    con.execute("SET default_collation = 'nocase'")
    con.execute("CREATE TABLE t (k VARCHAR PRIMARY KEY); INSERT INTO t VALUES ('a'), ('A')")
    sql = "SELECT sum(1) OVER (ORDER BY k) FROM t"
    (mutant,) = with_change(mutants(con, sql, off=()), TO_ROWS)
    assert rows(con, sql) == [(2,), (2,)]
    assert rows(con, mutant.sql) == [(1,), (2,)]


def test_no_rule_reads_the_rows(con):
    con.execute(FAMILY + "DELETE FROM a; DELETE FROM b")
    queries = [sql for _, sql, *_ in [*REFUSED.values(), *KEPT.values()]]
    empty = [mutants(con, sql, off=()) for sql in queries]
    # Every column holds a value, and every parent has a child.
    con.execute("INSERT INTO a VALUES (1, 1); INSERT INTO b VALUES (1, 'one')")
    con.execute("INSERT INTO parent VALUES (1, 1); INSERT INTO child VALUES (1, 1, 1)")
    assert [mutants(con, sql, off=()) for sql in queries] == empty
    con.execute(FAMILY_ROWS.replace("(1, 10), ", "") + "INSERT INTO a VALUES (NULL, NULL)")
    assert [mutants(con, sql, off=()) for sql in queries] == empty


@pytest.mark.parametrize(
    ("operator", "sql"),
    [
        ("distinct_add", "SELECT x FROM a"),
        ("group_drop", TWO_KEYS),
        ("ranking", RANK),
        ("frame_mode", FRAME),
        ("null_as_value", "SELECT x = y FROM a"),
        ("query_order_reverse", "SELECT x FROM a ORDER BY x"),
    ],
)
def test_a_noisy_operator_is_off_until_asked_for(con, operator, sql):
    assert operator not in {m.operator for m in mutants(con, sql)}
    assert operator in {m.operator for m in mutants(con, sql, off=())}


def test_the_order_of_a_query_is_another_operator_than_that_of_a_window(con):
    """The first is off by default, wherever the query stands."""
    window = "SELECT rank() OVER (ORDER BY x), list(y ORDER BY y) FROM a GROUP BY x"
    query = (
        "WITH c AS (SELECT x FROM a ORDER BY x LIMIT 2) FROM (FROM c ORDER BY x LIMIT 1) ORDER BY x"
    )
    for sql, operator, count in (
        (window, "order_reverse", 2),
        (query, "query_order_reverse", 3),
        (f"{window} ORDER BY 1", "query_order_reverse", 1),
    ):
        found = [m for m in mutants(con, sql, off=()) if "-> DESC" in m.change]
        assert len([m for m in found if m.operator == operator]) == count
        on = [m for m in mutants(con, sql) if "-> DESC" in m.change]
        assert on == [m for m in found if m.operator == "order_reverse"]


def test_distinct_is_not_added_where_duplicates_cannot_be_seen(con):
    sql = "SELECT x FROM a WHERE x IN (SELECT x FROM b)"
    assert [m.path for m in everything(con, sql) if m.operator == "distinct_add"] == [
        ("statements", 0, "node")
    ]
    # Under a LIMIT the duplicates decide which rows are kept.
    sql = "SELECT x FROM a WHERE x IN (SELECT x FROM b LIMIT 1)"
    assert len([m for m in everything(con, sql) if m.operator == "distinct_add"]) == 2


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
    for mutant in everything(con, sql):
        try:
            changed = con.execute(mutant.sql).description
        except Exception:
            continue  # an invalid mutant; test_filters covers those
        assert [column[0] for column in changed] == names, mutant


@pytest.mark.parametrize(
    "item",
    [
        "coalesce(COLUMNS(*), 0)",
        "sum(COLUMNS('x|y')) + 1",
        "sum(COLUMNS(*)) OVER (PARTITION BY x, y ORDER BY x)",
        "x + (SELECT max(COLUMNS('x')) FROM b)",
        'max(coalesce(COLUMNS(*), 1)) AS "m_\\0"',
    ],
)
def test_a_mutant_keeps_the_names_that_columns_gives(con, item):
    test_mutants_keep_the_column_names(con, f"SELECT {item} FROM a")


def test_a_bound_in_a_range_is_kept(con):
    """It is added to a value, and `day - 2` may be too low for the type where `day - 1` is not."""
    frame = "SELECT first_value(x) OVER (ORDER BY x {} BETWEEN 1 PRECEDING AND 3 FOLLOWING) FROM a"
    ends = {
        kind: len([m for m in mutants(con, frame.format(kind)) if "3 ->" in m.change])
        for kind in ("ROWS", "GROUPS", "RANGE")
    }
    assert ends == {"ROWS": 0, "GROUPS": 0, "RANGE": 2}


def test_a_frame_bound_is_never_below_zero(con):
    sql = "SELECT sum(x) OVER (ORDER BY x ROWS 0 PRECEDING) FROM a"
    found = [m.change for m in mutants(con, sql) if m.operator == "frame_bound"]
    assert found == ["frame bound 0 -> 1"]


def test_a_sampled_table_is_no_obstacle(con):
    sql = "SELECT x IS NULL FROM a TABLESAMPLE 1 ROWS"
    assert [m.operator for m in mutants(con, sql)] == ["is_null", "column_swap"]


def test_the_line_counts_bytes_not_characters(con):
    sql = "SELECT 'éééééééé' AS s,\n  x\nFROM a\nWHERE x > 2\n\n\nORDER BY 1"
    lines = {m.operator: m.line for m in everything(con, sql)}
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
    lines = {(m.operator, m.change): m.line for m in everything(con, sql)}
    assert lines["filter_drop", "drop condition 1 of 2"] == 3
    assert lines["filter_drop", "drop condition 2 of 2"] == 4
    assert lines["group_drop", "drop GROUP BY key 2"] == 6
    assert lines["filter_drop", "drop HAVING"] == 7
    assert lines["order_drop", "drop ORDER BY key 1"] == 8
    assert lines["order_drop", "drop ORDER BY key 2"] == 9


def test_a_dropped_condition_is_found_beside_an_or(con):
    sql = "SELECT x FROM a WHERE (x = 1 OR x = 2)\n AND y = 20"
    lines = {m.change: m.line for m in everything(con, sql) if m.operator == "filter_drop"}
    assert lines == {"drop condition 1 of 2": 1, "drop condition 2 of 2": 2}


def test_names_are_unique_and_the_same_in_another_process(con, tmp_path):
    query, schema = tmp_path / "q.sql", tmp_path / "s.sql"
    query.write_text(CORPUS[3])
    schema.write_text(SCHEMA)
    found = everything(con, CORPUS[3])
    names = [m.name for m in found]
    assert len(set(names)) == len(names) > 5
    assert "column_swap" in {m.operator for m in found}
    command = [sys.executable, "-m", "pytest_duckmut.mutate", "--all", str(query)]
    command += ["--schema", str(schema)]
    out = subprocess.run(command, capture_output=True, text=True, check=True).stdout
    assert [line.split()[0] for line in out.splitlines()[:-1]] == names


def test_layout_does_not_change_the_names(con):
    one = everything(con, "SELECT x FROM a WHERE x > 1")
    two = everything(con, "select x\nfrom a  -- a comment\nwhere x > 1")
    assert [m.name for m in one] == [m.name for m in two]


@pytest.mark.parametrize("sql", ["CREATE TABLE z (i INTEGER)", "SELEC 1", "SELECT 1; SELECT 2"])
def test_anything_but_one_select_is_an_error(con, sql):
    with pytest.raises(ValueError):
        everything(con, sql)


def test_a_named_argument_of_a_table_function_is_not_a_comparison(con):
    sql = "SELECT * FROM read_csv('a.csv', header = true, delim = ',') WHERE x = 1"
    assert {m.change for m in everything(con, sql) if m.operator == "comparison"} == {
        "= -> >=",
        "= -> <=",
    }
    paths = {m.path for m in everything(con, sql) if m.operator == "comparison"}
    assert {path[-1] for path in paths} == {"where_clause"}
    assert "comparison" in {m.operator for m in everything(con, "SELECT coalesce(x = 1) FROM a")}
    assert "comparison" in {m.operator for m in everything(con, "FROM range(if(1 = 2, 3, 4))")}


def test_a_count_of_a_column_that_is_never_null_is_not_tried(con):
    con.execute(
        "CREATE TABLE sure (id INTEGER NOT NULL, n INTEGER); CREATE TABLE key (id INTEGER NOT NULL)"
    )
    found = {
        t: [m.change for m in everything(con, f"SELECT count(*) FROM {t}")] for t in ("sure", "key")
    }
    assert "count(*) -> count(sure.n)" in found["sure"]
    assert not [change for change in found["key"] if change.startswith("count(*)")]
