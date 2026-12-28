"""Which mutants are dropped before any test runs."""

import pytest
from conftest import CORPUS

from layer_a.queries import every_mutant
from pytest_duckmut.mutate import classify, main, optimised_plan

DATA = {
    "empty": "",
    "agreeing": "INSERT INTO o VALUES (1, 5), (2, 6)",  # c > 1 and c >= 1 both keep all
    "differing": "INSERT INTO o VALUES (1, 0), (2, 1), (3, 2)",
}
ORIGINAL = "SELECT id FROM o WHERE c > 1"


@pytest.mark.parametrize("rows", DATA.values(), ids=DATA.keys())
def test_equal_plans_do_not_depend_on_the_rows(con, rows):
    con.execute("CREATE TABLE o (id INTEGER, c INTEGER)")
    if rows:
        con.execute(rows)
    plan = optimised_plan(con, ORIGINAL)
    assert optimised_plan(con, "SELECT id FROM o WHERE 1 < c") == plan
    assert optimised_plan(con, "SELECT id FROM o WHERE c >= 1") != plan


def test_the_optimiser_setting_is_restored(con):
    con.execute("SET disabled_optimizers = 'join_order'")
    optimised_plan(con, "SELECT x FROM a")
    optimised_plan(con, "SELECT nope FROM a")
    setting = con.execute("SELECT current_setting('disabled_optimizers')").fetchone()[0]
    assert setting == "join_order"


def verdict(con, sql, change):
    found = every_mutant(con, sql)
    verdicts = classify(con, sql, found)
    return [verdicts[m.name] for m in found if m.change == change]


def test_a_mutant_that_does_not_bind_is_invalid(con):
    sql = "SELECT x, y FROM a GROUP BY x, y"
    assert verdict(con, sql, "drop GROUP BY key 1") == ["invalid"]


def test_a_mutant_with_the_same_plan_is_equivalent(con):
    sql = "SELECT x FROM a WHERE x > 1 AND 1 < x"
    assert verdict(con, sql, "drop condition 2 of 2") == ["equivalent"]
    assert verdict(con, "SELECT x FROM a WHERE x > 1", "> -> >=") == ["run"]


def test_no_dropped_mutant_gives_different_rows(con):
    for sql in CORPUS:
        found = every_mutant(con, sql)
        verdicts = classify(con, sql, found)
        rows = sorted(map(repr, con.execute(sql).fetchall()))
        for mutant in found:
            if verdicts[mutant.name] == "equivalent":
                assert sorted(map(repr, con.execute(mutant.sql).fetchall())) == rows, mutant


def test_an_original_that_does_not_bind_is_an_error(con):
    with pytest.raises(ValueError, match="does not bind"):
        classify(con, "SELECT nope FROM a", [])


@pytest.mark.usefixtures("con")
def test_the_command_prints_verdicts(tmp_path, capsys):
    query, schema = tmp_path / "q.sql", tmp_path / "s.sql"
    query.write_text("SELECT x\nFROM t\nWHERE x > 1")
    schema.write_text("CREATE TABLE t (x INTEGER)")
    assert main([str(query), "--schema", str(schema)]) == 0
    out = capsys.readouterr().out
    assert f"run        {query}:3  comparison: > -> >=" in out
    assert out.splitlines()[-1] == "3 mutants, 3 run"
    assert main([str(query), "--schema", str(schema), "--all"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "4 mutants, 4 run"  # and a DISTINCT


@pytest.mark.usefixtures("con")
def test_the_command_reports_a_bad_query(tmp_path, capsys):
    query = tmp_path / "q.sql"
    query.write_text("SELEC 1")
    assert main([str(query)]) == 2
    assert "syntax error" in capsys.readouterr().err
