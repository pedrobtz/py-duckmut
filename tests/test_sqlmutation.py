"""The mutants that SQLMutation publishes for its example queries, against ours.

Two sources, both read and not run:

- `serialize-mutation.xml` in the tests of https://github.com/giis-uniovi/tdrules
  (Apache-2.0, commit d8fcb9b3): every mutant of one query.
- Tuya, Suárez-Cabal and de la Riva, "SQLMutation: A tool to generate mutants of SQL
  database queries", 2006: https://digibuo.uniovi.es/dspace/handle/10651/30892

Mutants are compared by the rows they return, as each tool writes SQL its own way.
"""

import duckdb
import pytest

from pytest_duckmut.mutate import mutants

SELECTION = "SELECT * FROM t WHERE a > 'x'"
STAFF = "SELECT empname FROM staff WHERE empnum = 'E1'"

ADOPTED = [
    (SELECTION, "SELECT DISTINCT * FROM t WHERE a > 'x'"),
    (SELECTION, "SELECT * FROM t WHERE a = 'x'"),
    (SELECTION, "SELECT * FROM t WHERE a >= 'x'"),
    (SELECTION, "SELECT * FROM t WHERE (1=1)"),
    (STAFF, "SELECT DISTINCT empname FROM staff WHERE empnum = 'E1'"),
]
# Not in design §4, or not built yet: other comparisons for `>` than `>=` and `=`, a
# condition that is never true, `IS NULL` put beside a column, one column for another.
LEFT_OUT = [
    (SELECTION, "SELECT * FROM t WHERE a <> 'x'"),
    (SELECTION, "SELECT * FROM t WHERE a < 'x'"),
    (SELECTION, "SELECT * FROM t WHERE a <= 'x'"),
    (SELECTION, "SELECT * FROM t WHERE (1=0)"),
    (SELECTION, "SELECT * FROM t WHERE (t.a IS NULL OR a > 'x')"),
    (SELECTION, "SELECT * FROM t WHERE (t.a IS NULL OR NOT a > 'x')"),
    (SELECTION, "SELECT * FROM t WHERE (t.a IS NULL)"),
    (SELECTION, "SELECT * FROM t WHERE (t.a IS NOT NULL)"),
    (STAFF, "SELECT staff.empnum FROM staff WHERE empnum = 'E1'"),
]


@pytest.fixture
def published(con):
    con.execute("CREATE TABLE t (a VARCHAR)")
    con.execute("INSERT INTO t VALUES ('w'), ('x'), ('y'), ('y'), (NULL)")
    con.execute("CREATE TABLE staff (empnum VARCHAR, empname VARCHAR)")
    con.execute("INSERT INTO staff VALUES ('D1', 'Di'), ('E1', 'Al'), ('E1', 'Al'), ('F1', 'Bo')")
    return con


def rows(con: duckdb.DuckDBPyConnection, sql: str) -> list[str]:
    return sorted(map(repr, con.execute(sql).fetchall()))


def ours(con: duckdb.DuckDBPyConnection, query: str) -> list[list[str]]:
    return [rows(con, m.sql) for m in mutants(con, query, off=())]


@pytest.mark.parametrize(("query", "mutant"), ADOPTED)
def test_ours_contain_theirs(published, query, mutant):
    assert rows(published, mutant) != rows(published, query)
    assert rows(published, mutant) in ours(published, query)


@pytest.mark.parametrize(("query", "mutant"), LEFT_OUT)
def test_the_families_left_out_are_known(published, query, mutant):
    assert rows(published, mutant) not in ours(published, query)
