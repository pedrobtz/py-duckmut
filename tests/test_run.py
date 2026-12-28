"""Verdicts of the run, on planted tests, and the sample drawn from them."""

import json
from collections import Counter

import duckdb
import pytest

from layer_a.queries import RowTest, row_query, same_rows, verdict
from layer_a.report import draw, folded, main
from layer_a.run import changed_text, run_query
from layer_a.tpch_tests import SCHEMA, TESTS

pytestmark = pytest.mark.usefixtures("con")  # skips on DuckDB 1.x

TABLE = "CREATE TABLE t (id INTEGER, n INTEGER);"
SQL = "SELECT id\nFROM t\nWHERE n > 1"
WEAK = RowTest("weak", "INSERT INTO t VALUES (1, 0), (2, 5)", [(2,)])
STRONG = RowTest("strong", "INSERT INTO t VALUES (1, 0), (2, 1), (3, 5)", [(3,)])


def planted(*tests, sql=SQL, limit=5.0):
    return row_query("planted", "q", sql, TABLE, list(tests), limit)


def verdicts(query):
    return {row["change"]: row["verdict"] for row in run_query(query)}


def test_a_weak_test_leaves_its_mutant_alive_and_a_strong_one_kills_it():
    assert verdicts(planted(WEAK))["> -> >="] == "survived"
    assert verdicts(planted(STRONG))["> -> >="] == "killed"
    assert verdicts(planted(WEAK, STRONG))["> -> >="] == "killed"


def test_a_row_says_what_changed_and_where():
    row = next(r for r in run_query(planted(WEAK)) if r["change"] == "> -> >=")
    assert (row["line"], row["operator"], row["tests"]) == (3, "comparison", ["weak"])
    assert row["mutant_sql"] == "SELECT id FROM t WHERE (n >= 1)"
    assert row["diff"] == "SELECT id FROM t WHERE (n [->-] {+>=+} 1)"


def test_the_changed_words_do_not_overlap_the_words_around_them():
    assert changed_text("a b b c", "a b c") == "a b [-b-] {++} c"
    assert changed_text("a b c", "a b b c") == "a b [--] {+b+} c"


def test_a_mutant_that_does_not_bind_is_not_run():
    found = verdicts(planted(STRONG, sql="SELECT id FROM t WHERE n > 1 GROUP BY id, n"))
    assert found["drop GROUP BY key 1"] == "invalid"


def test_failure_error_and_timeout_are_told_apart():
    judge = planted(WEAK, limit=0.2).judge
    assert judge("SELECT 2") == {"weak": "passed"}
    assert judge("SELECT 1") == {"weak": "killed"}
    assert judge("SELECT error('no') FROM t") == {"weak": "error"}
    slow = "SELECT count(*) FROM range(1000000) a(x), range(1000000) b(y) WHERE x + y = 7"
    assert judge(slow) == {"weak": "timeout"}
    assert judge("SELECT 2") == {"weak": "passed"}  # the interrupt does not linger


def test_out_of_memory_is_a_limit_too():
    judge = planted(WEAK, limit=20.0).judge
    assert judge("SELECT list(range) FROM range(1000000000)") == {"weak": "timeout"}


def test_one_failure_outranks_errors_and_an_error_outranks_a_timeout():
    assert verdict({"a": "passed", "b": "error", "c": "killed"}) == "killed"
    assert verdict({"a": "timeout", "b": "error"}) == "error"
    assert verdict({"a": "passed", "b": "timeout"}) == "timeout"
    assert verdict({"a": "passed"}) == "survived"


def test_a_mutant_killed_only_by_an_error_is_reported_apart():
    sql = "SELECT CASE WHEN n > 0 AND id > 1 THEN 1 ELSE error('no') END FROM t"
    only_row = RowTest("t", "INSERT INTO t VALUES (2, 1)", [(1,)])
    found = verdicts(planted(only_row, sql=sql))
    assert found["> -> ="] == "error"
    assert found["AND -> OR"] == "survived"


def test_rows_are_compared_as_multisets_unless_the_test_checks_order():
    assert same_rows([(1,), (2,), (2,)], [(2,), (1,), (2,)], ordered=False)
    assert not same_rows([(1,), (2,)], [(1,), (2,), (2,)], ordered=False)
    assert not same_rows([(1,), (2,)], [(2,), (1,)], ordered=True)
    assert same_rows([(0.1 + 0.2, None)], [(0.3, None)], ordered=True)
    assert not same_rows([(None,)], [(0,)], ordered=False)


def test_a_test_that_fails_unmutated_stops_the_run():
    wrong = RowTest("wrong", WEAK.fixtures, [(1,)])
    with pytest.raises(ValueError, match="fails unmutated"):
        run_query(planted(wrong))


def test_a_second_run_gives_the_same_rows():
    assert run_query(planted(WEAK)) == run_query(planted(WEAK))


@pytest.mark.parametrize("number", TESTS)
def test_the_tpch_fixtures_fit_the_tables(number):
    with duckdb.connect() as con:
        con.execute(SCHEMA + TESTS[number][0])


# --- the sample ------------------------------------------------------------------------


def survivors():
    """Set a has 90 survivors, nearly all of one query and operator; set b has 10."""
    rows = [("a", "big", "comparison")] * 80 + [("a", f"q{i}", "like") for i in range(10)]
    rows += [("b", f"q{i}", "logic") for i in range(10)]
    return [
        {"set": s, "query": q, "at": f"{s}/{q}", "operator": o, "line": 1, "mutant": f"{i:03}"}
        | {"verdict": "survived"}
        for i, (s, q, o) in enumerate(rows)
    ] + [{"verdict": "killed", "mutant": "no"}]


def test_the_sample_depends_only_on_the_rows_and_the_seed():
    rows = survivors()
    sample = draw(rows, seed=1, size=20)
    assert draw(rows[::-1], seed=1, size=20) == sample
    assert draw(rows, seed=2, size=20) != sample


def test_the_sample_is_spread_over_sets_queries_and_operators():
    sample = draw(survivors(), seed=1, size=20)
    assert Counter(r["set"] for r in sample) == {"a": 10, "b": 10}
    assert sum(r["query"] == "big" for r in sample) <= 6


def test_a_small_set_of_survivors_is_taken_whole():
    assert len(draw(survivors(), seed=1, size=500)) == 100


def test_the_report_counts_and_the_sample_can_be_read_alone(tmp_path, capsys):
    query = planted(WEAK)
    rows = run_query(query)
    (tmp_path / "planted.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    shared = {"sql": query.sql, "schema": query.schema, "tests": [vars(t) for t in query.tests]}
    (tmp_path / "planted.queries.json").write_text(json.dumps({"q": shared}))
    assert main(["--seed", "1", "--results", str(tmp_path)]) == 0
    alive = sum(r["verdict"] == "survived" for r in rows)
    assert f"{len(rows)} mutants, {alive} survivors" in capsys.readouterr().out
    dead = len(rows) - alive
    counts = f"| planted | {len(rows)} | 0 | 0 | {dead} | 0 | 0 | {alive} |"
    assert counts in (tmp_path / "report.md").read_text()
    sample = (tmp_path / "sample-planted.md").read_text()
    column = "- `n`: not known to be NOT NULL as `t.n`"
    for text in ("WHERE n > 1", "WHERE (n >= 1)", TABLE, WEAK.fixtures, "(2)", column):
        assert text in sample


def test_a_long_expected_table_is_folded_and_a_short_one_is_not():
    assert folded("a\n" * 9) == "a\n" * 9
    assert "<summary>60 lines</summary>" in folded("a\n" * 60)


def test_a_test_may_check_some_columns_only():
    some = RowTest("some", WEAK.fixtures, [(5,)], columns=("n",))
    assert planted(some, sql="SELECT id, n FROM t WHERE n > 1").judge("SELECT 0 AS id, 5 AS n") == {
        "some": "passed"
    }
    assert planted(some, sql="SELECT id, n FROM t WHERE n > 1").judge("SELECT 5 AS id, 0 AS n") == {
        "some": "killed"
    }


def test_a_test_with_its_own_sql_gets_the_same_change_made_to_it():
    own = RowTest(
        "own", "INSERT INTO t VALUES (1, 6), (2, 7)", [(2,)], own_sql=SQL.replace("1", "6")
    )
    query = planted(own)
    assert query.judge(SQL) == {"own": "passed"}
    # n > 1 would return both rows, and n > 6 returns one: so its own SQL was run.
    changed = {r["change"]: r["verdict"] for r in run_query(query)}
    assert changed["> -> >="] == "killed"
    assert changed["> -> ="] == "killed"


def test_tables_made_by_the_fixtures_are_not_made_twice():
    test = RowTest("made", TABLE + WEAK.fixtures, [(2,)])
    query = row_query("planted", "q", SQL, "-- to read", [test], known={"t": {"id": "a test"}})
    assert query.judge(SQL) == {"made": "passed"}
    assert (query.schema, query.known) == ("-- to read", {"t": {"id": "a test"}})
