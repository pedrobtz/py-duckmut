"""Which mutants are dropped before any test runs."""

import importlib
import os
import subprocess
import sys

import duckdb
import pytest
from conftest import CORPUS

from layer_a.queries import every_mutant
from pytest_duckmut.files import Files
from pytest_duckmut.mutate import classify, main, optimised_plan
from pytest_duckmut.record import Passing, Recorder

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


def test_a_longer_text_does_not_hide_an_equal_plan(con):
    """What comes after the change moves, and the plan says where it stands."""
    sql = "SELECT z FROM b WHERE 1 = 1 AND lower(z) = 'two'"
    for change in ("= -> >=", "= -> <="):
        assert verdict(con, sql, change) == ["equivalent", "run"]
    assert verdict(con, sql, "drop condition 1 of 2") == ["equivalent"]
    sql = "SELECT a.x FROM a JOIN b ON a.x = b.x WHERE lower(z) = 'two' AND a.x > 1"
    assert verdict(con, sql, "INNER JOIN -> LEFT JOIN") == ["equivalent"]
    sql = "SELECT a.x FROM a JOIN b ON a.x = b.x WHERE a.x > 1"
    assert verdict(con, sql, "INNER JOIN -> LEFT JOIN") == ["run"]


@pytest.mark.parametrize(
    "sql",
    [
        """SELECT '"query_location":{},' AS a FROM a""",
        """SELECT 'query_location":{},' AS a FROM a""",
        """SELECT '\\"query_location":{},"query_location_length":1,' AS a FROM a""",
        "SELECT {{'query_location': {}, 'b': 1}} AS a FROM a",
        "SELECT map {{'query_location': {}, 'b': 1}} AS a FROM a",
        "SELECT struct_pack(query_location := {}, b := 1) AS a FROM a",
        "SELECT x FROM a AS query_location LIMIT {}",
    ],
)
def test_only_positions_are_taken_out_of_a_plan(con, sql):
    one, other = (optimised_plan(con, sql.format(n)) for n in (5, 60))
    assert one and other and one != other


# What DuckDB takes out of the arguments or keeps in another place, each in two lengths.
@pytest.mark.parametrize(
    ("expression", "values"),
    [
        ("round(y * 1.5, {})", (1, 10)),
        ("quantile_cont(y, {})", ("0.5", "0.25")),
        ("string_agg(x, {})", ("','", "'; '")),
        ("list(x ORDER BY y {})", ("ASC", "DESC")),
        ("sum(y) FILTER (WHERE x > {})", (9, 10)),
        ("lag(y, {}) OVER (ORDER BY x)", (9, 10)),
        ("sum(y) OVER (ORDER BY x ROWS {} PRECEDING)", (9, 10)),
        ("list_transform([x], lambda i: i + {})", (9, 10)),
        ("list_sort([x], {})", ("'ASC'", "'DESC'")),
        ("strftime(DATE '2024-01-01' + x, {})", ("'%Y'", "'%Y-%m'")),
        ("x AS {}", ("n", "name")),
    ],
)
def test_what_can_matter_stays_in_a_plan(con, expression, values):
    one, other = (optimised_plan(con, f"SELECT {expression.format(v)} FROM a") for v in values)
    assert one and other and one != other


@pytest.mark.parametrize(
    "value",
    [
        "getvariable('n') + 0",
        "'n'.getvariable()",
        "over()",
        "(SELECT n FROM seen)",
        "current_setting('threads')",
        "len(current_schema())",
        "year(current_date)",
        "year(now())",
        "epoch(localtimestamp)",
    ],
)
def test_a_value_of_the_session_makes_no_mutant_equivalent(con, value):
    con.execute("SET VARIABLE n = 5")
    con.execute("CREATE MACRO \"o-n\"() AS getvariable('n')")
    con.execute('CREATE MACRO over() AS "o-n"()')
    con.execute("CREATE VIEW seen AS SELECT over() AS n")
    sql = f"SELECT x FROM a WHERE {value} >= 1"
    assert set(verdict(con, sql, ">= -> >")) == {"run"}


def test_a_name_like_one_of_the_session_does_not_count(con):
    con.execute("CREATE MACRO other() AS getvariable('n')")
    sql = "SELECT x AS now FROM a WHERE x > 1 AND 1 < x AND 'now()' <> 'getvariable()'"
    assert verdict(con, sql, "drop condition 2 of 3") == ["equivalent"]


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
    assert out.splitlines()[-1] == "4 changes, 4 run"
    assert main([str(query), "--schema", str(schema), "--all"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "5 changes, 5 run"  # and a DISTINCT


@pytest.mark.usefixtures("con")
def test_the_command_reports_a_bad_query(tmp_path, capsys):
    query = tmp_path / "q.sql"
    query.write_text("SELEC 1")
    assert main([str(query)]) == 2
    assert "syntax error" in capsys.readouterr().err


@pytest.mark.usefixtures("con")
def test_the_command_explains_a_file_that_is_not_there(tmp_path, capsys):
    query = tmp_path / "q.sql"
    for options in ([], ["--schema", str(tmp_path / "missing.sql")]):
        assert main([str(query), *options]) == 2
        (line,) = capsys.readouterr().err.splitlines()
        assert line.startswith("error: ") and "No such file" in line
        query.write_text("SELECT 1")


@pytest.mark.usefixtures("con")
def test_the_command_explains_an_older_duckdb(tmp_path, capsys, monkeypatch):
    query = tmp_path / "q.sql"
    query.write_text("SELECT 1")
    monkeypatch.setattr(duckdb, "__version__", "2.0.0")
    assert main([str(query)]) == 2
    assert capsys.readouterr().err == (
        "error: pytest-duckmut needs DuckDB 2.0.1 or newer, this is 2.0.0\n"
    )


def test_the_same_plan_is_checked_once(con, monkeypatch):
    change = importlib.import_module("pytest_duckmut.change")
    asked = []
    monkeypatch.setattr(change, "classify", lambda con, sql, found: asked.append(sql) or {})
    check = change.Check([])
    for sql in (ORIGINAL, "SELECT id FROM o WHERE 1 < c", ORIGINAL.replace("1", "2")):
        con.execute("CREATE TABLE IF NOT EXISTS o (id INTEGER, c INTEGER)")
        check.run(con, sql, str, None)
    assert asked == [ORIGINAL, ORIGINAL.replace("1", "2")]


def test_the_command_prints_any_character_to_any_stream(tmp_path):
    query = tmp_path / "q.sql"
    query.write_text("SELECT x FROM a WHERE x LIKE '%→'", "utf-8")
    command = [sys.executable, "-m", "pytest_duckmut.mutate", str(query)]
    environment = os.environ | {"PYTHONIOENCODING": "cp1252"}  # what a pipe has on Windows
    ran = subprocess.run(command, capture_output=True, env=environment, check=False)
    assert ran.returncode == 0, ran.stderr
    assert b"LIKE '%\\u2192' -> '\\u2192'" in ran.stdout


# --- files, whose plan DuckDB does not write out --------------------------------------------


@pytest.fixture
def recorder(con):
    recorder = Recorder(Passing(lambda: None))
    recorder.start()
    yield recorder
    recorder.stop()


@pytest.fixture
def same(con, recorder):
    """Whether two queries get one plan without the rows of their files."""

    def ask(one, other):
        with pytest.raises(RuntimeError):  # the reason for all this
            optimised_plan(con, one)
        files = Files(recorder, con)
        try:
            files.match(con, recorder.catalog(con, True))
            plans = [optimised_plan(files.con, files.text(sql)) for sql in (one, other)]
        finally:
            files.close()
        assert None not in plans
        return plans[0] == plans[1]

    return ask


@pytest.fixture(params=["csv", "parquet"])
def file(request, con, tmp_path):
    """Writes a query's rows to a file, and gives what reads it."""

    def write(name, sql):
        path = tmp_path / f"{name}.{request.param}"
        con.execute(f"COPY ({sql}) TO '{path}'")
        options = ", types = {'c': 'INTEGER'}" if request.param == "csv" and name == "o" else ""
        return f"read_{request.param}('{path}'{options})"

    return write


ROWS = "SELECT i::INTEGER AS id, c::INTEGER AS c FROM (VALUES {}) v(i, c) WHERE c < 9"
EMPTY = ROWS.format("(9, 9)")
AGREEING, DIFFERING = ROWS.format("(1, 5), (2, 6)"), ROWS.format("(1, 0), (2, 1), (3, 2)")


@pytest.mark.parametrize("rows", [EMPTY, AGREEING, DIFFERING], ids=DATA.keys())
@pytest.mark.parametrize("through", ["", "a view", "a view of a view"])
def test_the_known_pairs_over_a_file(con, file, same, rows, through):
    source = file("o", rows)
    for i, _ in enumerate(through.split(" of ") if through else []):
        con.execute(f"CREATE VIEW v{i} AS SELECT * FROM {source}")
        source = f"v{i}"
    original = f"SELECT id FROM {source} WHERE c > 1"
    assert same(original, f"SELECT id FROM {source} WHERE 1 < c")
    assert not same(original, f"SELECT id FROM {source} WHERE c >= 1")


def test_a_join_of_two_files(file, same):
    one, two = file("one", "SELECT 1 AS k, 2 AS v"), file("two", "SELECT 1 AS k, 2 AS v")
    join = "SELECT o.v, t.v AS w FROM {} o {} JOIN {} t ON o.k = t.k"
    both = f"(SELECT a.* FROM {one} a JOIN {two} b USING (k))"
    inner, right = join.format(both, "INNER", two), join.format(both, "RIGHT", two)
    # Without a match `o.v` is NULL, which the WHERE leaves out.
    assert same(f"{inner} WHERE o.v > 0", f"{right} WHERE o.v > 0")
    assert not same(f"{inner} WHERE t.v > 0", f"{right} WHERE t.v > 0")
    # The same columns do not make it the same file, but the same call does.
    assert not same(join.format(one, "LEFT", two), join.format(two, "LEFT", one))
    assert not same(f"SELECT * FROM {one}", f"SELECT * FROM {two}")
    assert same(join.format(one, "LEFT", one), join.format(one, "LEFT", one))


def test_how_a_file_is_read_counts(con, same, tmp_path):
    path = tmp_path / "o.csv"
    path.write_text("a,b\n1,2\n3,4\n")
    call = f"SELECT * FROM read_csv('{path}', header = true, skip = {{}}, names = ['a', 'b'])"
    assert not same(call.format(0), call.format(1))


def test_a_file_named_as_a_table(con, same, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    con.execute("COPY (SELECT 1 AS c) TO 'o.parquet'; COPY (SELECT 1 AS c) TO 'p.csv'")
    for name, alias in (("o.parquet", "o"), ("p.csv", "p"), ("*.parquet", '"*.parquet"')):
        original = f"SELECT {alias}.c FROM '{name}' WHERE c > 1"
        assert same(original, original.replace("c > 1", "1 < c"))
        assert not same(original, original.replace(">", ">="))


def test_the_columns_of_a_file_are_all_there(con, same, tmp_path):
    for year in (2025, 2026):
        (tmp_path / f"year={year}").mkdir()
        path = tmp_path / f"year={year}" / "a.parquet"
        con.execute(
            f"COPY (SELECT 1 AS c, 'a'::ENUM ('a', 'b') AS e, {year} AS n{year}) TO '{path}'"
        )
    options = "hive_partitioning = true, union_by_name = true, filename = true"
    original = (
        f"SELECT * FROM read_parquet('{tmp_path}/*/*.parquet', {options}) "
        "WHERE year > 2025 AND n2025 IS NULL AND filename > 'a'"
    )
    assert same(original, original.replace("year > 2025", "2025 < year"))
    assert not same(original, original.replace("year >", "year >="))


# What an empty table in the file's place may not show, on the connection of the test.
OWN = "something of its own"
UNSURE = {
    "a hidden column": ("", "SELECT filename FROM {} WHERE c > 1", "hidden"),
    "one under another name": ("", "SELECT 1 AS file_index FROM {} WHERE file_index = 0", "hidden"),
    "a macro": ("CREATE TEMP MACRO lower(x) AS x", "SELECT lower('A') FROM {}", OWN),
    # DuckDB shows it as 953.6 MiB, and makes 953.5 MiB of that.
    "a setting": ("SET operator_memory_limit = '1GB'", "SELECT * FROM {}", OWN),
    "a variable": ("SET VARIABLE n = 1", "SELECT getvariable('n') FROM {}", OWN),
    "a temporary table": ("CREATE TEMP TABLE a AS SELECT 1 AS x", "SELECT * FROM {}, a", OWN),
    "a new table": ("BEGIN; CREATE TABLE new (i INTEGER)", "SELECT * FROM {}, new", OWN),
    "another kind of file": ("", "SELECT * FROM {}, read_text('nothing')", "no plan"),
}


@pytest.mark.parametrize(("before", "sql", "reason"), UNSURE.values(), ids=UNSURE.keys())
def test_what_a_stand_in_may_hide_is_an_error(con, file, same, before, sql, reason):
    source = file("o", AGREEING)
    con.execute(before)
    with pytest.raises((ValueError, RuntimeError), match=reason):
        same(sql.format(source), sql.format(source))


def test_settings_are_those_of_the_test(con, file, same):
    sql = f"SELECT id FROM {file('o', AGREEING)} ORDER BY c"
    assert not same(sql, f"{sql} DESC")
    con.execute("SET default_order = 'desc'")
    assert same(sql, f"{sql} DESC")


def test_nothing_is_left_on_the_tests_connection(con, file, same):
    before = [con.execute(q).fetchall() for q in ("FROM duckdb_tables()", "FROM duckdb_settings()")]
    same(*[f"SELECT * FROM {file('o', AGREEING)}"] * 2)
    after = [con.execute(q).fetchall() for q in ("FROM duckdb_tables()", "FROM duckdb_settings()")]
    assert after == before
