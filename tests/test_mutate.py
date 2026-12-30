"""`pytest --duckmut`, on small suites that pytest runs with the plugin."""

import importlib
import json
import re
import sys
import time
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import duckdb
import pytest

from pytest_duckmut.judge import locked
from pytest_duckmut.mutate import OFF_BY_DEFAULT
from pytest_duckmut.record import IN_WRITE

pytest_plugins = ["pytester"]


@pytest.fixture(autouse=True)
def root(pytester):
    """The suites have a root of their own, also with a --basetemp inside this repository."""
    pytester.makeini("[pytest]")


# These suites write their queries in the test file, which a run leaves out without this.
JUDGE = ("--duckmut", "--duckmut-test-queries")

# The types of `x` and `y` differ, so that no change puts one in the place of the other.
CONFTEST = """
import duckdb
import pytest

@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("CREATE TABLE t (x INTEGER, y SMALLINT)")
    con.execute("INSERT INTO t VALUES (1, 10), (2, 20), (3, 30)")
    con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
    con.execute("CREATE VIEW w AS SELECT x FROM v WHERE x < 3")
    return con
"""
# The changes of `x > 1` in the view `v`, and what they give for x in 1, 2, 3.
OF_V = {"drop WHERE": [1, 2, 3], "> -> >=": [1, 2, 3], "> -> =": [1], "1 -> 2": [3]}


class Found:
    def __init__(self, result, path):
        self.result = result
        self.json = json.loads(path.read_text("utf-8"))
        self.left_out = {k.split("::", 1)[1]: v for k, v in self.json.get("left_out", {}).items()}

    def entry(self, **what):
        ((key, value),) = what.items()
        (entry,) = [e for e in self.json["recorded"] if e[key] == value]
        return entry

    def verdicts(self, **what):
        return {m["change"]: m.get("verdict") for m in self.entry(**what)["mutants"]}

    def reasons(self, **what):
        return {m.get("reason") for m in self.entry(**what)["mutants"]}

    @property
    def text(self):
        return self.result.stdout.str().partition("= duckmut =")[2]


@pytest.fixture
def mutate(pytester):
    def run(test_file, *options, conftest=CONFTEST, **outcomes):
        pytester.makeconftest(conftest)
        pytester.makepyfile(test_file)
        out = pytester.path / "out.json"
        result = pytester.runpytest_inprocess(*JUDGE, "--duckmut-json", str(out), *options)
        result.assert_outcomes(**(outcomes or {"passed": test_file.count("def test_")}))
        return Found(result, out)

    return run


def reads_v(body, before=""):
    """A suite with one test, which gets the rows of `v` from `body` as `rows`."""
    body = "\n    ".join(body.strip().splitlines())
    return f"""
import duckdb
import pytest
{before}

def test_it(con):
    {body}
    assert sorted(rows) == [(2,), (3,)]
"""


def assert_killed(found, view="main.v"):
    assert found.verdicts(view=view) == dict.fromkeys(OF_V, "killed")


# --- verdicts ---------------------------------------------------------------------------


def test_a_weak_suite_has_exactly_its_known_survivors(mutate):
    found = mutate("""
        def test_weak(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()

        def test_query(con):
            assert con.execute("SELECT y FROM t WHERE x >= 3").fetchall() == [(30,)]
    """)
    assert found.verdicts(view="main.v") == {
        "drop WHERE": "survived",
        "> -> >=": "survived",
        "> -> =": "killed",
        "1 -> 2": "survived",
    }
    assert found.verdicts(sql="SELECT y FROM t WHERE x >= 3") == {
        "drop WHERE": "killed",
        ">= -> >": "killed",
        ">= -> =": "survived",
        "3 -> 2": "killed",
    }
    assert found.json["counts"] == {"survived": 4, "killed": 4}
    assert found.json["score"] == 50
    assert found.result.ret == 0
    found.result.stdout.fnmatch_lines(
        [
            "view main.v: 3 survived",
            "  line 1: drop WHERE  [[]*",
            "  line 1: > -> >=  [[]*",
            "    test_*.py::test_weak",
            "Score: 50.0%, 4 of 8 changes were noticed",
            "     4  killed *",
            "     4  survived *",
        ]
    )


def test_a_strong_suite_has_no_survivor(mutate):
    found = mutate("""
        def test_strong(con):
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
            assert con.execute("SELECT x FROM w").fetchall() == [(2,)]
            assert con.execute("SELECT y FROM t WHERE x > 2").fetchall() == [(30,)]
    """)
    assert found.json["score"] == 100
    assert found.json["counts"] == {"killed": 12}


def test_each_mutant_reruns_exactly_the_tests_that_read_it(mutate, pytester):
    mutate("""
        from pathlib import Path

        import pytest

        @pytest.fixture(autouse=True)
        def log(request):
            with Path("log.txt").open("a") as file:
                file.write(request.node.name + "\\n")

        def test_w(con):
            con.execute("SELECT x FROM w")

        def test_nothing(con):
            con.execute("CREATE TABLE new (x INTEGER)")

        def test_v(con):
            con.execute("SELECT x FROM v")

        def test_neither(con):
            con.execute("SELECT x FROM t WHERE x = 1")
    """)
    ran = (pytester.path / "log.txt").read_text().split()
    suite = ["test_w", "test_nothing", "test_v", "test_neither"]
    again = ["test_w", "test_v", "test_neither"]
    # Four mutants each, between two runs with the original.
    w, v, query = ["test_w"] * 6, ["test_w", "test_v"] * 6, ["test_neither"] * 6
    assert ran == [*suite, *again, *w, *v, *query]


def test_a_killed_mutant_runs_no_more_tests(mutate, pytester):
    test = """
        def test_{}(con):
            with open("log.txt", "a") as file:
                file.write("ran\\n")
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
    """
    assert_killed(mutate(test.format("one") + test.format("two")))
    ran = (pytester.path / "log.txt").read_text().split()
    assert len(ran) == 2 * 2 + 2 * 2 + 4 * 1


def test_failure_error_and_timeout_are_apart(mutate):
    joined = "FROM range(300000) a, range(300000) b WHERE a.range = b.range"
    slow, hidden = f"SELECT count(*) {joined}", f"SELECT count(*), 1 {joined}"
    found = mutate(
        f"""
        import duckdb

        def test_failure(con):
            assert con.execute("SELECT x FROM t WHERE x > 2").fetchall() == [(3,)]

        def test_error(con):
            con.execute("SELECT 1 / 1, CAST(if(x > 1, '1', 'no') AS INTEGER) FROM t WHERE x > 1")

        def test_timeout(con):
            assert con.sql("{slow}").fetchall() == [(300000,)]

        def test_timeout_that_the_code_hides(con):
            try:
                con.execute("{hidden}")
            except duckdb.InterruptException:
                pass
    """,
        "--duckmut-timeout=0.3",
    )
    assert set(found.verdicts(sql="SELECT x FROM t WHERE x > 2").values()) == {"killed"}
    errors = "SELECT 1 / 1, CAST(if(x > 1, '1', 'no') AS INTEGER) FROM t WHERE x > 1"
    assert found.verdicts(sql=errors)["drop WHERE"] == "query error"
    assert found.verdicts(sql=slow)["drop WHERE"] == "timeout"
    assert found.verdicts(sql=hidden)["drop WHERE"] == "timeout"
    assert found.json["counts"]["timeout"] >= 1
    assert re.search(r"[1-9]  query error ", found.text)
    assert re.search(r"[1-9]  timeout ", found.text)


TWO_ROWS = """
        import duckdb

        QUERY = "SELECT x FROM range(3) r(x) WHERE x IS NOT NULL AND x < 2"

        def rows():
            return duckdb.connect().execute(QUERY).fetchall() == [(0,), (1,)]
"""


@pytest.mark.parametrize(
    ("first", "second", "verdict"),
    [
        ("duckdb.ConversionException", "AssertionError", "killed"),
        ("duckdb.OutOfMemoryException", "AssertionError", "killed"),
        ("duckdb.OutOfMemoryException", "duckdb.ConversionException", "query error"),
        ("duckdb.OutOfMemoryException", "duckdb.OutOfMemoryException", "timeout"),
    ],
)
def test_which_of_two_tests_gives_the_verdict(mutate, first, second, verdict):
    """An error does not end it: another test may show that the rows are wrong."""
    found = mutate(f"""{TWO_ROWS}
        def test_first():
            if not rows():
                raise {first}("as DuckDB would")

        def test_second():
            if not rows():
                raise {second}("as DuckDB would")
    """)
    (entry,) = found.json["recorded"]
    assert {m["verdict"] for m in entry["mutants"] if m["change"] == "< -> <="} == {verdict}


@pytest.mark.skipif(pytest.version_tuple < (9,), reason="pytest 8 stops at the first subtest")
def test_which_of_two_failures_of_a_test_gives_the_verdict(mutate):
    found = mutate(f"""{TWO_ROWS}
        import unittest

        class Test(unittest.TestCase):
            def test_it(self):
                same = rows()
                for error in (duckdb.ConversionException, duckdb.OutOfMemoryException, AssertionError):
                    with self.subTest(error):
                        if not same:
                            raise error("as DuckDB would")
    """)
    (entry,) = found.json["recorded"]
    assert {m["verdict"] for m in entry["mutants"] if m["change"] == "< -> <="} == {"killed"}


def test_the_time_that_a_test_takes_anyway_is_not_part_of_the_limit(mutate):
    found = mutate(
        """
        import time

        def test_it(con):
            time.sleep(1)
            assert con.execute("SELECT x FROM t WHERE x IS NULL").fetchall() == []
    """,
        "--duckmut-timeout=0.9",
    )
    query = "SELECT x FROM t WHERE x IS NULL"
    assert found.verdicts(sql=query) == {"drop WHERE": "killed"}


def test_a_query_on_the_default_connection_is_stopped_too(mutate):
    """Python's object for that connection does not last."""
    slow = "SELECT count(*) FROM range(1000000) a, range(1000000) b WHERE a.range = b.range"
    start = time.monotonic()
    found = mutate(
        f"""
        import duckdb

        def test_it():
            assert duckdb.sql("{slow}").fetchall() == [(1000000,)]
    """,
        "--duckmut-timeout=0.3",
    )
    assert found.verdicts(sql=slow)["drop WHERE"] == "timeout"
    assert time.monotonic() - start < 60  # it takes minutes if nothing stops it


def test_the_timeout_can_be_longer_or_shorter(mutate, pytester):
    joined = "FROM range(300000) a, range(300000) b WHERE a.range = b.range"
    start = time.monotonic()
    mutate(
        f"""
        def test_it(con):
            assert con.sql("SELECT count(*) {joined}").fetchall() == [(300000,)]
    """,
        "--duckmut-timeout=0.3",
    )
    assert time.monotonic() - start < 9  # the default is 10


def test_invalid_and_equivalent_mutants_are_dropped_first(mutate, pytester):
    found = mutate("""
        from pathlib import Path

        def test_it(con):
            before = con.execute("SELECT current_setting('disabled_optimizers')").fetchone()
            assert before == ("",)
            assert con.execute("SELECT 'a' AS a WHERE 2.0 > 1.0").fetchall() == [("a",)]
            assert con.execute("SELECT avg(d) FROM (SELECT DATE '2020-01-01' AS d)").fetchone()
            with Path("log.txt").open("a") as file:
                file.write("ran\\n")
    """)
    invalid = found.verdicts(sql="SELECT avg(d) FROM (SELECT DATE '2020-01-01' AS d)")
    assert invalid == {"avg() -> sum()": "invalid"}
    assert found.verdicts(sql="SELECT 'a' AS a WHERE 2.0 > 1.0") == {
        "drop WHERE": "equivalent",
        "> -> >=": "equivalent",
        "> -> =": "killed",
        "'a' -> 'a_duckmut'": "killed",
    }
    assert "Dropped before the tests: 1 that DuckDB refuses, 2 that it runs" in found.text
    ran = (pytester.path / "log.txt").read_text().split()
    # The suite twice; for the first query, two runs with the original, and two mutants that
    # fail before this line; for the second, whose mutant is dropped, one run.
    assert len(ran) == 2 + 2 + 1


# Only the second table has the column that takes the place of `buyer`. `sum` takes no date.
FITS = """
import duckdb
import pytest

COLUMNS = ["id INTEGER, buyer SMALLINT", "id INTEGER, buyer SMALLINT, seller SMALLINT"]
DAYS = ["day DATE", "day INTEGER"]

def made(columns, sql="SELECT buyer FROM orders"):
    con = duckdb.connect()
    con.execute(f"CREATE TABLE orders ({columns})")
    con.execute("INSERT INTO orders (" + columns.split()[0] + ") VALUES (NULL)")
    con.execute(f"CREATE VIEW v AS {sql}")
    return con
"""
FIT_TESTS = {
    "a query": """
@pytest.mark.parametrize("columns", COLUMNS)
def test_it(columns):
    assert len(made(columns).execute("SELECT buyer FROM orders").fetchall()) == 1
""",
    "a view": """
@pytest.mark.parametrize("columns", COLUMNS)
def test_it(columns):
    assert len(made(columns).execute("SELECT count(*) FROM v").fetchall()) == 1
""",
    "a fixture": """
@pytest.fixture(params=COLUMNS)
def rows(request):
    return made(request.param).execute("SELECT buyer FROM orders").fetchall()

def test_it(rows):
    assert len(rows) == 1
""",
    "a fixture of two tests": """
@pytest.fixture(scope="module", params=COLUMNS)
def rows(request):
    return made(request.param).execute("SELECT buyer FROM orders").fetchall()

def test_it(rows):
    assert len(rows) == 1

def test_too(rows):
    assert rows
""",
    "an error that the test catches": """
@pytest.mark.parametrize("columns", COLUMNS)
def test_it(columns):
    try:
        rows = made(columns).execute("SELECT buyer FROM orders").fetchall()
    except duckdb.Error:
        rows = []
    assert len(rows) == 1
""",
    "an aggregate": """
@pytest.mark.parametrize("columns", DAYS)
def test_it(columns):
    assert len(made(columns, "SELECT 1").execute("SELECT avg(day) FROM orders").fetchall()) == 1
""",
}


@pytest.mark.parametrize("workers", [(), ("-n2",)], ids=["", "xdist"])
@pytest.mark.parametrize("body", FIT_TESTS.values(), ids=FIT_TESTS)
def test_a_test_whose_table_the_change_does_not_fit_is_no_proof(mutate, body, workers):
    if workers:
        pytest.importorskip("xdist")
    found = mutate(FITS + body, *workers, passed=2 * body.count("def test_"))
    changes = {m["change"]: m["verdict"] for e in found.json["recorded"] for m in e["mutants"]}
    change = "avg() -> sum()" if "DAYS" in body else "buyer -> seller"
    assert changes[change] == "survived"
    assert "query error" not in found.json["counts"]


def test_the_tests_that_the_change_fits_still_notice_it(mutate):
    body = """
def test_small():
    assert made(COLUMNS[0]).execute("SELECT buyer FROM orders").fetchall() == [(None,)]

def test_large():
    con = made(COLUMNS[1])
    con.execute("UPDATE orders SET buyer = 1, seller = 2")
    assert con.execute("SELECT buyer FROM orders").fetchall() == [(1,)]
"""
    assert mutate(FITS + body).verdicts(view=None)["buyer -> seller"] == "killed"


def test_one_test_with_a_table_that_fits_and_one_that_does_not(mutate):
    """What it says after the refusal may be about that alone."""
    found = mutate(
        FITS
        + """
def test_it():
    for columns in reversed(COLUMNS):
        assert len(made(columns).execute("SELECT buyer FROM orders").fetchall()) == 1
"""
    )
    (change,) = [m for m in found.entry(view=None)["mutants"] if m["change"] == "buyer -> seller"]
    assert change["verdict"] == "not judged"
    assert change["reason"].startswith("DuckDB refuses the changed query")


def test_an_error_from_the_rows_still_counts_as_noticed(mutate):
    found = mutate("""
        def test_it(con):
            con.execute("CREATE TABLE s (good VARCHAR, goods VARCHAR)")
            con.execute("INSERT INTO s VALUES ('1', 'one')")
            assert con.execute("SELECT good::INTEGER FROM s").fetchall()
    """)
    assert found.verdicts(sql="SELECT good::INTEGER FROM s") == {"good -> goods": "query error"}


def test_a_change_equivalent_in_one_database_only_is_judged(mutate, pytester):
    (pytester.path / "one.json").write_text('{"x": 1}')
    found = mutate("""
        import duckdb

        def test_it():
            for source in ("(SELECT 1 AS x)", "'one.json'"):
                con = duckdb.connect()
                con.execute(f"CREATE VIEW one AS FROM {source}")
                con.execute("CREATE VIEW v AS SELECT x FROM one WHERE 2.0 > 1.0")
                assert con.execute("SELECT x FROM v").fetchall() == [(1,)]
    """)
    assert found.verdicts(view="main.v") == {
        "drop WHERE": "survived",
        "> -> >=": "survived",
        "> -> =": "killed",
    }


def test_an_unchecked_mutant_that_does_not_bind_is_invalid(mutate):
    found = mutate("""
        def test_it(con):
            days = con.sql("SELECT DATE '2020-01-01' AS d")
            assert con.execute("SELECT avg(d) FROM days").fetchone()
    """)
    assert found.verdicts(sql="SELECT avg(d) FROM days") == {"avg() -> sum()": "invalid"}


# --- queries ----------------------------------------------------------------------------


def test_parameters_are_kept(mutate):
    found = mutate("""
        def test_it(con):
            q = "SELECT x FROM t WHERE x > ? AND y < ?"
            assert con.execute(q, [1, 30]).fetchall() == [(2,)]
            q = "SELECT x FROM t WHERE y < $2 AND x > $1"
            assert con.sql(q, params=(1, 30)).fetchall() == [(2,)]
            q = "SELECT x FROM t WHERE x > $low AND y < $high AND x > $low - 1"
            assert con.execute(q, parameters={"low": 1, "high": 30}).fetchall() == [(2,)]
            q = "SELECT x FROM t WHERE x > ? AND y <> ?"
            assert con.executemany(q, [[5, 1], [1, 30]]).fetchall() == [(2,)]
    """)
    for entry in found.json["recorded"]:
        verdicts = {m["change"]: m["verdict"] for m in entry["mutants"]}
        assert verdicts["drop condition 1 of 2" if "$low" not in entry["sql"] else "AND -> OR"]
        assert "query error" not in verdicts.values(), entry["sql"]
    two = found.verdicts(sql="SELECT x FROM t WHERE x > ? AND y < ?")
    assert set(two.values()) == {"killed"}
    numbered = found.verdicts(sql="SELECT x FROM t WHERE y < $2 AND x > $1")
    assert set(numbered.values()) == {"killed"}


@pytest.mark.parametrize(
    "body",
    [
        "rows = con.execute(Q).fetchall()",
        "rows = con.cursor().execute(Q).fetchall()",
        "rows = duckdb.sql(Q, connection=con).fetchall()",
        "rows = con.execute(query='INSERT INTO t VALUES (0, 0); ' + Q).fetchall()",
        "rows = con.execute(*con.extract_statements(Q)).fetchall()",
        "data = con.sql('SELECT x FROM t'); rows = con.execute(Q.replace('t W', 'data W')).fetchall()",
        "rows = con.sql(Q); con.execute('SELECT 1').fetchall(); rows = rows.filter('true').fetchall()",
        "con.begin(); rows = con.execute(Q).fetchall(); con.rollback()",
    ],
)
def test_each_way_to_run_a_query_gets_the_change(mutate, body):
    found = mutate(reads_v(body, before="Q = 'SELECT x FROM t WHERE x > 1'"))
    (entry,) = [e for e in found.json["recorded"] if "WHERE" in e["sql"]]
    assert {m["change"]: m["verdict"] for m in entry["mutants"]} == dict.fromkeys(OF_V, "killed")


def test_comments_between_statements(mutate):
    found = mutate("""
        def test_it(con):
            rows = con.execute("SELECT 1 -- one\\n; SELECT x FROM v -- two").fetchall()
            assert rows == [(2,), (3,)]
    """)
    assert_killed(found)


def test_a_view_whose_rows_nobody_gets_is_not_judged(mutate):
    found = mutate("""
        def test_it(con):
            con.execute("SELECT x FROM v; SELECT 1")
    """)
    assert not [e for e in found.json["recorded"] if e["view"]]


def test_result_columns_keep_their_names(mutate):
    found = mutate("""
        def test_it(con):
            rows = con.execute("SELECT sum(x), x + 1, count(y) FROM t WHERE x = 1 GROUP BY ALL")
            assert [c[0] for c in rows.description] == ["sum(x)", "(x + 1)", "count(y)"]
    """)
    (entry,) = found.json["recorded"]
    verdicts = {m["change"]: m["verdict"] for m in entry["mutants"]}
    assert verdicts["sum() -> avg()"] == verdicts["count(x) -> count(*)"] == "survived"


# --- views ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        "rows = con.execute('SELECT x FROM v').fetchall()",
        "rows = con.execute('SELECT V.x FROM memory.main.V').fetchall()",
        "rows = con.execute('SELECT q.a FROM v AS q(a)').fetchall()",
        "rows = con.execute('WITH v AS (SELECT x + 1 AS x FROM v) SELECT x - 1 FROM v').fetchall()",
        "rows = con.table('v').fetchall()",
        "rows = con.view('main.v').filter('v.x > 0').fetchall()",
        "rows = con.sql('SELECT x FROM v'); con.sql('SHOW TABLES').fetchall(); rows = rows.fetchall()",
        "con.execute('CREATE TABLE new AS FROM v'); rows = con.table('new').fetchall()",
        "con.execute('CREATE TABLE new AS SELECT * FROM v; SELECT 1').fetchall(); rows = con.table('new').fetchall()",
        "con.execute('DELETE FROM t WHERE x NOT IN (FROM v)'); rows = con.sql('SELECT x FROM t').fetchall()",
        "con.execute('PREPARE p AS SELECT x FROM v'); rows = con.execute('EXECUTE p').fetchall()",
        "con.begin(); rows = con.cursor().execute('SELECT x FROM v').fetchall(); con.rollback()",
        "con.begin(); con.execute('SELECT 1'); rows = con.execute('FROM v').fetchall(); con.rollback()",
        "con.execute('CREATE TEMP VIEW u AS SELECT x FROM v'); rows = con.execute('FROM u').fetchall()",
        "con.execute('CREATE VIEW u(a) AS SELECT x FROM v'); rows = con.execute('SELECT a FROM u').fetchall()",
        "con.execute('CREATE SCHEMA s; CREATE VIEW s.v AS SELECT 7 AS x WHERE 2 > 1; USE s')\n"
        "assert con.execute('SELECT x FROM v').fetchall() == [(7,)]\n"
        "rows = con.execute('SELECT x FROM main.v').fetchall()",
    ],
)  # fmt: skip
def test_each_way_to_read_a_view_gets_the_change(mutate, body):
    assert_killed(mutate(reads_v(body)))


def test_the_catalog_and_the_database_stay_as_they_were(mutate, pytester):
    found = mutate(
        """
        def test_it(request):
            con = request.config.con
            assert con.execute("SELECT x FROM kept").fetchall() == [(2,)]
            listed = con.execute("SELECT view_name, temporary, sql FROM duckdb_views() WHERE NOT internal")
            assert listed.fetchall() == [("kept", False, request.config.sql)]
    """,
        conftest="""
import duckdb

def pytest_configure(config):
    config.con = duckdb.connect()
    config.con.execute("CREATE TABLE t AS SELECT unnest([1, 2]) AS x")
    config.con.execute("CREATE VIEW kept AS SELECT x FROM t WHERE x > 1")
    config.sql = "CREATE VIEW kept AS SELECT x FROM t WHERE (x > 1);"

def pytest_unconfigure(config):
    rows = config.con.execute("SELECT x FROM kept").fetchall()
    views = config.con.execute("SELECT sql FROM duckdb_views() WHERE NOT internal").fetchall()
    query = config.con.execute("SELECT x FROM t WHERE x > 1").fetchall()
    assert (rows, views, query) == ([(2,)], [(config.sql,)], [(2,)])
    print("as it was")
""",
    )
    assert_killed(found, view="main.kept")
    assert "as it was" in found.result.stdout.str()


def test_views_that_share_a_name_are_changed_apart(mutate):
    found = mutate("""
        def test_it(con):
            con.execute("CREATE SCHEMA s")
            con.execute("CREATE TABLE s.r AS FROM t")
            con.execute("CREATE VIEW s.v AS SELECT x FROM r WHERE x < 2")
            con.execute("CREATE VIEW s.u AS SELECT x FROM v")
            assert con.execute("SELECT x FROM s.u").fetchall() == [(1,)]
            con.execute("CREATE TEMP VIEW v AS SELECT x FROM t WHERE x = 3")
            assert con.execute("SELECT x FROM v").fetchall() == [(3,)]
            assert len(con.execute("SELECT x FROM memory.main.v").fetchall()) > 0
    """)
    assert found.verdicts(view="s.v")["drop WHERE"] == "killed"
    assert found.verdicts(view="temp.v")["drop WHERE"] == "killed"
    assert set(found.verdicts(view="main.v").values()) == {"survived"}


@pytest.mark.parametrize("kind", ["csv", "parquet"])
def test_equivalent_mutants_over_a_file_are_dropped(mutate, kind):
    """`= 1` and `<= 1` are one for a row number, and `x < 2 AND 2 > x` says it twice."""
    found = mutate(
        f"""
        import duckdb

        def test_it(tmp_path):
            file = tmp_path / "a.{kind}"
            con = duckdb.connect()
            con.execute(f"COPY (SELECT unnest([1, 2, 3]) AS x) TO '{{file}}'")
            con.execute(f"CREATE VIEW f AS SELECT * FROM read_{kind}('{{file}}')")
            con.execute("CREATE VIEW first AS SELECT x FROM f"
                " QUALIFY row_number() OVER (ORDER BY x) = 1")
            assert con.execute("SELECT x FROM first").fetchall() == [(1,)]
            assert con.execute("SELECT x FROM f WHERE x < 2 AND 2 > x").fetchall() == [(1,)]
            assert con.execute("SELECT avg(DATE '2020-01-01') FROM f").fetchone()
    """
    )
    first = found.verdicts(view="main.first")
    assert first.pop("= -> <=") == "equivalent"
    assert first == dict.fromkeys(("= -> >=", "1 -> 2", "ORDER BY key 1: ASC -> DESC"), "killed")
    twice = found.entry(sql="SELECT x FROM f WHERE x < 2 AND 2 > x")["mutants"]
    dropped = {m["change"] for m in twice if m["verdict"] == "equivalent"}
    assert dropped >= {"drop condition 1 of 2", "drop condition 2 of 2"}
    invalid = found.verdicts(sql="SELECT avg(DATE '2020-01-01') FROM f")
    assert invalid == {"avg() -> sum()": "invalid"}


def test_a_read_only_database(mutate):
    found = mutate("""
        import duckdb

        def test_it(tmp_path):
            file = str(tmp_path / "a.db")
            with duckdb.connect(file) as con:
                con.execute("CREATE VIEW kept AS SELECT x FROM unnest([1.0, 2.0, 3.0]) r(x) WHERE x > 1")
            with duckdb.connect(file, read_only=True) as con:
                assert con.execute("SELECT x FROM kept").fetchall() == [(2,), (3,)]
    """)
    assert_killed(found, view="main.kept")


def test_a_view_made_again_in_the_test_is_the_new_one(mutate):
    found = mutate("""
        def test_it(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()
            con.execute("CREATE OR REPLACE VIEW v AS SELECT 5 AS x WHERE 2 > 1")
            assert con.execute("SELECT x FROM v").fetchall() == [(5,)]
    """)
    first, second = [e for e in found.json["recorded"] if e["view"] == "main.v"]
    assert [m["verdict"] for m in first["mutants"]] == [
        "survived",
        "survived",
        "killed",
        "survived",
    ]
    assert {m["change"]: m["verdict"] for m in second["mutants"]}["> -> ="] == "killed"


# --- what is not judged -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ("con.execute('PIVOT v ON x USING count(*)').fetchall()", "such as a PIVOT"),
        ("con.execute('PIVOT w ON x USING count(*)').fetchall()", "such as a PIVOT"),
        ("con.execute(\"FROM query_table('v')\").fetchall()", "such as a PIVOT"),
        (
            "con.execute('CREATE MACRO m() AS TABLE FROM w'); con.sql('FROM m()').fetchall()",
            "through a macro",
        ),
        (
            "rows = con.execute('CREATE OR REPLACE VIEW v AS SELECT 5 AS x; SELECT x FROM v')\n"
            "            assert rows.fetchall() == [(5,)]",
            "may have changed before reading it",
        ),
        (
            "con.execute('SELECT 1'); con.sql('SELECT x FROM v').fetchall",
            "could not be recorded: ResourceInUse",
        ),
        ("con.execute('SELECT main.v.x FROM main.v').fetchall()", "writes the same query"),
        ("con.execute(\"COPY t TO 'v.csv' -- not v\")", None),
    ],
)
def test_a_view_that_may_be_read_unchanged_does_not_survive(mutate, body, reason):
    found = mutate(f"""
        def test_it(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()
            {body}
    """)
    verdicts = found.verdicts(view="main.v")
    if reason is None:
        assert verdicts["drop WHERE"] == "survived"
        return
    assert verdicts["drop WHERE"] == "not judged"
    assert verdicts["> -> ="] == ("not judged" if "same query" in reason else "killed")
    assert any(reason in r for r in found.reasons(view="main.v") if r)
    assert reason in found.text


def test_a_way_that_only_a_mutant_takes_is_watched_too(mutate):
    found = mutate("""
        def test_it(con):
            if (1,) in con.execute("SELECT x FROM v").fetchall():
                con.execute("SELECT 1")
                con.sql("SELECT x FROM v").fetchall
    """)
    assert found.verdicts(view="main.v") == {
        **dict.fromkeys(OF_V, "not judged"),
        "1 -> 2": "survived",  # which does not give the row that the test looks for
    }


def test_a_test_that_only_reads_the_view_unseen_counts_too(mutate):
    found = mutate("""
        def test_seen(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()

        def test_unseen(con):
            assert con.execute("PIVOT v ON x USING count(*)").fetchall() == [(1, 1)]
    """)
    assert found.verdicts(view="main.v") == {
        "drop WHERE": "not judged",
        "> -> >=": "not judged",
        "> -> =": "killed",
        "1 -> 2": "not judged",
    }
    assert "::test_unseen" in found.text.partition("Not judged")[2]


def with_weak(body, before=""):
    """A suite with a test that reads `v` and checks little, and one with this body."""
    return f"""
import duckdb
{before}

def test_weak(con):
    assert con.execute("SELECT x FROM v").fetchall()

def test_other(con):
    con.execute("CREATE TABLE n AS SELECT 8 AS x")
    {body}
"""


@pytest.mark.parametrize(
    ("statement", "rows"),
    [
        ("WITH s AS (SELECT * FROM v) INSERT INTO n SELECT x FROM s", [2, 3, 8]),
        ("WITH s AS (FROM v), r(y) AS (SELECT x FROM s) INSERT INTO n FROM r", [2, 3, 8]),
        ("WITH s AS (SELECT count(*) AS x FROM v) UPDATE n SET x = s.x FROM s", [2]),
        ("WITH s AS (FROM v) DELETE FROM n WHERE x - 6 IN (SELECT count(*) FROM s)", []),
        ("INSERT INTO n (SELECT x FROM v)", [2, 3, 8]),
        ("INSERT INTO n (SELECT x FROM v) UNION ALL SELECT 7", [2, 3, 7, 8]),
        ("INSERT INTO n VALUES ((SELECT count(*) FROM v))", [2, 8]),
        ("UPDATE n SET x = (SELECT count(*) FROM v)", [2]),
        ("INSERT INTO n SELECT x + len('é; from') - 7 FROM v -- from", [2, 3, 8]),
    ],
)
def test_a_statement_that_writes_reads_the_change(mutate, statement, rows):
    rows = [(x,) for x in rows]
    body = f"""con.execute({statement!r})
    assert sorted(con.execute("FROM n").fetchall()) == {rows}"""
    assert_killed(mutate(with_weak(body)))


@pytest.mark.parametrize(
    "body",
    [
        "con.execute('UPDATE n SET x = (SELECT count(*) FROM v) FROM t WHERE t.x = 1')",
        "con.execute('UPDATE n SET x = (SELECT count(*) FROM v) + 1')",
        "con.execute('WITH s AS (FROM v) MERGE INTO n USING s ON n.x = s.x WHEN MATCHED THEN DELETE')",
        "con.execute('WITH s AS (PIVOT v ON x USING count(*)) SELECT * FROM s').fetchall()",
        "con.execute('SET VARIABLE n = (SELECT count(*) FROM v) + 1')",
        "con.table('t').project('(SELECT count(*) FROM v)').fetchall()",
        "con.table('t').select(duckdb.SQLExpression('x IN (FROM v)')).fetchall()",
        "con.table('t').filter('x IN (FROM w)').fetchall()",
        "con.table('t').aggregate('max(x) + (SELECT count(*) FROM v)').fetchall()",
        "con.table('t').order('x IN (FROM v)').fetchall()",
        "con.table('t').join(con.table('n'), condition='n.x IN (FROM v)').fetchall()",
        "con.table('t').query('r', 'SELECT * FROM r SEMI JOIN v USING (x)').fetchall()",
        "con.table_function('query', ['FROM v']).fetchall()",
    ],
)
def test_what_is_read_in_part_or_by_a_relation_lets_no_change_survive(mutate, body):
    found = mutate(with_weak(body))
    assert found.verdicts(view="main.v") == dict.fromkeys(OF_V, "not judged")
    assert "::test_other" in found.text.partition("Not judged")[2]


def test_a_relation_of_a_macro_that_reads_the_view(mutate):
    found = mutate(
        with_weak("""con.execute("CREATE MACRO m() AS (SELECT count(*) FROM v)")
    assert con.table("t").project("m()").fetchall()[0] == (2,)""")
    )
    assert found.reasons(view="main.v") == {"it may also read the view through a macro"}


def test_a_relation_that_reads_no_view_changes_no_verdict(mutate):
    found = mutate("""
        def test_it(con):
            assert con.execute("SELECT x FROM v").fetchall()
            v = con.table("t").project("x AS v, y").filter("v > 2")
            assert v.order("v").fetchall() == [(3, 30)]
            con.execute("SET VARIABLE v = 5")
    """)
    assert found.verdicts(view="main.v") == dict.fromkeys(OF_V, "survived")


def test_a_relation_that_only_a_mutant_reads_is_watched_too(mutate):
    found = mutate("""
        def test_it(con):
            if (1,) in con.execute("SELECT x FROM v").fetchall():
                con.table("t").filter("x IN (FROM v)")
    """)
    assert found.verdicts(view="main.v") == {
        **dict.fromkeys(OF_V, "not judged"),
        "1 -> 2": "survived",
    }


@pytest.mark.parametrize("name", ["daily_sales", "daily-sales", 'a "b" c', "it's", "sales$1"])
@pytest.mark.parametrize(
    ("statements", "expected"),
    [
        (["PIVOT {name} ON x USING count(*)"], "not judged"),
        (['CREATE VIEW "o-ver" AS FROM {name}', 'PIVOT "o-ver" ON x'], "not judged"),
        (['CREATE MACRO "m-1"() AS TABLE FROM {name}', 'FROM "m-1"()'], "not judged"),
        (["FROM query_table({name_as_text})"], "not judged"),
        (["PIVOT (SELECT x, {text} AS k FROM t) ON x USING max(k)"], "survived"),
    ],
    ids=["pivot", "view", "macro", "query_table", "text"],
)
def test_a_name_in_quotes_is_found_like_a_plain_one(mutate, name, statements, expected):
    quoted = '"' + name.replace('"', '""') + '"'
    text, name_as_text = ("'" + each.replace("'", "''") + "'" for each in (name, quoted))
    statements = [s.format(name=quoted, text=text, name_as_text=name_as_text) for s in statements]
    view = f"CREATE VIEW {quoted} AS SELECT x FROM t WHERE x > 1"
    found = mutate(f"""
        def test_weak(con):
            con.execute({view!r})
            assert con.execute({f"SELECT x FROM {quoted}"!r}).fetchall()

        def test_unseen(con):
            for statement in {[view, *statements]!r}:
                con.execute(statement)
    """)
    assert set(found.verdicts(view=f"main.{name}").values()) == {expected}


# --- skipped and expected to fail ----------------------------------------------------------


@pytest.mark.parametrize(
    ("mark", "body"),
    [
        ("", "if not rows: pytest.skip('no rows')"),
        ("", "if not rows: pytest.xfail('known')"),
        ("@pytest.mark.xfail(strict=False)", "assert rows"),
        ("", "with subtests.test('part'):\n        if not rows: pytest.skip('no rows')"),
    ],
    ids=["skip", "xfail", "marked", "subtest"],
)
def test_a_change_that_skips_a_test_does_not_survive(mutate, mark, body):
    if "subtests" in body:
        pytest.importorskip("_pytest.subtests", reason="this pytest has no subtests")
    found = mutate(
        f"""
import pytest

{mark}
def test_it(con{", subtests" if "subtests" in body else ""}):
    rows = con.execute("SELECT x FROM t WHERE x > 2").fetchall()
    {body}
""",
        **{"xpassed" if mark else "passed": 1},
    )
    verdicts = found.verdicts(sql="SELECT x FROM t WHERE x > 2")
    assert verdicts.pop("2 -> 3") == "not judged"
    assert set(verdicts.values()) == {"survived"}
    assert "a test skips or fails as expected" in found.text


def test_a_failed_test_outranks_a_skipped_one(mutate):
    found = mutate("""
        import pytest

        QUERY = "SELECT x FROM t WHERE x > 2"

        def test_skips(con):
            if not con.execute(QUERY).fetchall():
                pytest.skip("no rows")

        def test_strong(con):
            assert con.execute(QUERY).fetchall() == [(3,)]
    """)
    assert set(found.verdicts(sql="SELECT x FROM t WHERE x > 2").values()) == {"killed"}


# --- queries in fixtures ----------------------------------------------------------------

BASE = """
import duckdb
import pytest
import unittest

QUERY = "SELECT x FROM t WHERE x > 1"

def ask():
    con = duckdb.connect()
    con.execute("CREATE TABLE t AS SELECT unnest([1, 2, 3]) AS x")
    return con.execute(QUERY).fetchall()
"""
# The query runs before the body of `test_uses` or `test_checks`, or of both. CHECK is in the
# second only, so a kill shows that a fixture set up for the first counts for both.
ROWS = """
def test_uses(rows): pass
def test_checks(rows): CHECK
"""
KEPT = """
kept = {}
def test_uses(): assert "rows" in kept
def test_checks(): rows = kept["rows"]; CHECK
"""
# A fixture that keeps its `request`, so that a later test can ask for `rows` through it.
LATER = (
    """
def test_uses(load): load("rows")
def test_checks(load): rows = load("rows"); CHECK
def test_not_this_one(load): load("nothing")
"""
    + "@pytest.fixture(scope='session')\ndef nothing(): pass\n"
)
LOAD = "return lambda name: request.getfixturevalue(name)"
CASE = """
class Test(unittest.TestCase):
    SETUP
    def test_a_uses(self): pass
    def test_checks(self): rows = self.rows; CHECK
"""


def fixture(name, body, scope="function", asks="", **more):
    options = "".join(f", {key}={value}" for key, value in more.items())
    return f"@pytest.fixture(scope={scope!r}{options})\ndef {name}({asks}): {body}\n"


IN_FIXTURES = {
    "function": fixture("rows", "return ask()") + ROWS,
    "module": fixture("rows", "return ask()", "module") + ROWS,
    "package": fixture("rows", "return ask()", "package") + ROWS,
    "session, with a yield": fixture("rows", "yield ask()", "session") + ROWS,
    "through another": fixture("found", "return ask()", "module")
    + fixture("rows", "return found", asks="found")
    + ROWS,
    # The second test gets `rows` from the first, and pytest does not say that it had `found`.
    "asked for by name": fixture("found", "return ask()", "session")
    + fixture("rows", "return request.getfixturevalue('found')", "module", "request")
    + ROWS,
    "asked for by name, after another test": fixture("found", "return ask()", "session")
    + fixture("rows", "return request.getfixturevalue('found')", "module", "request")
    + "def test_uses(found): pass\ndef test_also(rows): pass\ndef test_checks(rows): CHECK\n",
    "asked for in the body": fixture("late", "return ask()", "module")
    + "def test_uses(late): pass\n"
    + "def test_checks(request): rows = request.getfixturevalue('late'); CHECK\n",
    "overridden": fixture("rows", "return ask()", "module")
    + "class TestInner:\n"
    + "    @pytest.fixture(scope='class')\n    def rows(self, rows): return rows\n"
    + "    def test_uses(self, rows): pass\n    def test_checks(self, rows): CHECK\n",
    "parametrised": fixture("rows", "return [(1,)] if request.param else ask()", "module", "request",
        params=[0, 1]) + "def test_checks(request, rows):\n    if request.node.name[-2] == '0': CHECK\n",
    "autouse": KEPT + fixture("keeps", "kept['rows'] = ask()", "module", autouse=True),
    "usefixtures": KEPT.replace("def test", "@pytest.mark.usefixtures('keeps')\ndef test")
    + fixture("keeps", "kept['rows'] = ask()", "module"),
    "setup_module": KEPT + "def setup_module(): kept['rows'] = ask()\n",
    "setup_function": KEPT + "def setup_function(): kept['rows'] = ask()\n",
    "setUpModule": KEPT + "def setUpModule(): kept['rows'] = ask()\n",
    "setup_class": "class TestIt:\n    def setup_class(cls): cls.rows = ask()\n"
    "    def test_uses(self): pass\n    def test_checks(self): rows = self.rows; CHECK\n",
    "setUp": CASE.replace("SETUP", "def setUp(self): self.rows = ask()"),
    "setUpClass": CASE.replace("SETUP", "@classmethod\n    def setUpClass(cls): cls.rows = ask()"),
    "asyncSetUp": CASE.replace("SETUP", "async def asyncSetUp(self): self.rows = ask()")
    .replace("unittest.TestCase", "unittest.IsolatedAsyncioTestCase"),
    "setUp of async tests": CASE.replace("SETUP", "def setUp(self): self.rows = ask()")
    .replace("unittest.TestCase", "unittest.IsolatedAsyncioTestCase")
    .replace("    def test", "    async def test"),
    **{
        f"through a {scope}'s request": fixture("rows", "return ask()", scope)
        + fixture("load", LOAD, scope, "request")
        + LATER
        for scope in ("module", "package", "session")
    },
    "through a class's request": fixture("rows", "return ask()", "class")
    + "class TestInner:\n    @pytest.fixture(scope='class', autouse=True)\n"
    + "    def keeps(self, request): request.cls.load = request.getfixturevalue\n"
    + "    def test_uses(self): self.load('rows')\n    def test_checks(self): rows = self.load('rows'); CHECK\n"
    + "    def test_not_this_one(self): pass\n",
    "through a request, and other fixtures": fixture("found", "return ask()", "session")
    + fixture("rows", "return found", "session", "found")
    + fixture("first", LOAD, "session", "request")
    + fixture("load", "return first", "module", "first")
    + LATER,
    "through a request, in another fixture": fixture("found", "return ask()", "module")
    + fixture("load", LOAD, "module", "request")
    + fixture("rows", "return load('found')", asks="load")
    + ROWS,
    "through a request, in setUp": fixture("rows", "return ask()", "module")
    + "@pytest.fixture(scope='class')\ndef keeps(request): request.cls.load = request.getfixturevalue\n"
    + CASE.replace("SETUP", "def setUp(self): self.rows = self.load('rows')")
    .replace("class Test", "@pytest.mark.usefixtures('keeps')\nclass Test"),
}  # fmt: skip
QUERY = "SELECT x FROM t WHERE x > 1"


@pytest.mark.parametrize("suite", IN_FIXTURES.values(), ids=IN_FIXTURES.keys())
def test_a_query_in_a_fixture_is_judged_by_the_tests_that_use_it(mutate, suite):
    if not re.search("autouse|def setup_[mf]|setUpModule", suite):  # each test uses those
        suite += "\ndef test_other(): duckdb.connect().execute('SELECT 1')\n"
    for check, survive in (
        ("assert rows == [(2,), (3,)]", set()),
        ("assert (3,) in rows", {change for change, rows in OF_V.items() if 3 in rows}),
    ):
        passed = suite.count("def test_") + ("params=" in suite)
        found = mutate(BASE + suite.replace("CHECK", check), passed=passed)
        tests = {test.rpartition("::")[2] for test in found.entry(sql=QUERY)["tests"]}
        assert tests & {"test_checks", "test_checks[0]"}
        assert not tests & {"test_checks[1]", "test_other", "test_not_this_one"}
        assert found.verdicts(sql=QUERY) == {
            change: "survived" if change in survive else "killed" for change in OF_V
        }


def test_every_test_that_uses_a_fixture_is_named(mutate):
    found = mutate(
        BASE
        + fixture("found", "return ask()", "session")
        + fixture("rows", "return request.getfixturevalue('found')", "module", "request")
        + fixture(
            "each", "return (rows, request.param)", "function", "rows, request", params=[1, 2]
        )
        + "def test_a(each): pass\ndef test_b(): pass\ndef test_c(rows): pass\n",
        passed=4,
    )
    tests = [test.partition("::")[2] for test in found.entry(sql=QUERY)["tests"]]
    assert tests == ["test_a[1]", "test_a[2]", "test_c"]


def test_a_view_that_a_fixture_reads_is_judged_by_the_tests_that_use_it(mutate):
    found = mutate("""
        import pytest

        @pytest.fixture
        def rows(con):
            return con.execute("SELECT x FROM w").fetchall()

        @pytest.fixture
        def lazy(con):
            return con.view("v")

        def test_w(rows):
            assert rows == [(2,)]

        def test_v(lazy):
            assert (3,) in lazy.fetchall()
    """)
    assert set(found.verdicts(view="main.w").values()) == {"killed"}
    assert found.verdicts(view="main.v")["> -> ="] == "killed"
    assert [t.partition("::")[2] for t in found.entry(view="main.v")["tests"]] == [
        "test_w",
        "test_v",
    ]


def test_a_view_that_a_fixture_reads_in_a_pivot_is_not_said_to_survive(mutate):
    """As in a body: the test may have read the original."""
    found = mutate("""
        import pytest

        @pytest.fixture(scope="module")
        def pivot():
            import duckdb
            con = duckdb.connect()
            con.execute("CREATE TABLE t AS SELECT range AS x FROM range(4)")
            con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
            con.execute("PIVOT v ON x USING count(*)").fetchall()
            return con

        def test_uses(pivot): pass

        def test_reads(pivot):
            assert (3,) in pivot.execute("SELECT x FROM v").fetchall()
    """)
    assert found.verdicts(view="main.v")["drop WHERE"] == "not judged"
    reasons = {m.get("reason", "") for m in found.entry(view="main.v")["mutants"]}
    assert any("such as a PIVOT" in reason for reason in reasons)


# A fixture that fails because of the change, and what that is.
FAILS_IN_SETUP = {
    "it checks": (fixture("rows", "assert ask() == [(2,), (3,)]"), "killed"),
    "it breaks": (fixture("rows", "(a,), (b,) = ask()"), "killed"),
    "DuckDB raises": (
        fixture("rows", "duckdb.execute(\"SELECT CAST(if(? = 2, '1', 'no') AS INTEGER)\", [len(ask())]).fetchall()", "module"),
        "query error",
    ),
    "another gets the rows": (
        fixture("found", "return ask()", "module") + fixture("rows", "assert len(found) == 2", asks="found"),
        "killed",
    ),
    "another finds other data": (
        KEPT.splitlines()[1]
        + "\n"
        + fixture("a_first", "kept['rows'] = ask()", "module", autouse=True)
        + fixture("rows", "assert len(kept['rows']) == 2"),
        "killed",
    ),
}  # fmt: skip


@pytest.mark.parametrize(("suite", "verdict"), FAILS_IN_SETUP.values(), ids=FAILS_IN_SETUP.keys())
def test_a_fixture_that_fails_because_of_the_change_notices_it(mutate, suite, verdict):
    found = mutate(BASE + suite + "def test_it(rows): pass\ndef test_too(rows): pass\n")
    verdicts = found.verdicts(sql=QUERY)
    assert {verdicts[change] for change, rows in OF_V.items() if len(rows) != 2} == {verdict}


@pytest.mark.parametrize("base", ["TestCase", "IsolatedAsyncioTestCase"])
def test_a_set_up_that_fails_because_of_the_change_notices_it(mutate, base):
    method = "def setUp" if base == "TestCase" else "async def asyncSetUp"
    found = mutate(f"""{BASE}
class Test(unittest.{base}):
    @classmethod
    def setUpClass(cls): cls.rows = ask()
    {method}(self): self.assertEqual(self.rows, [(2,), (3,)])
    def test_it(self): pass
""")
    assert {found.verdicts(sql=QUERY)[change] for change in OF_V} == {"killed"}


@pytest.mark.parametrize("scope", ["function", "module"])
def test_a_fixture_that_fails_before_the_change_is_not_a_kill(mutate, scope):
    """It fails for another reason, for the first mutant."""
    found = mutate(f"""{BASE}
made = []

@pytest.fixture(scope="{scope}")
def rows():
    made.append(1)
    assert len(made) != 4
    return ask()

def test_it(rows): assert rows == [(2,), (3,)]
""")
    first, *others = found.entry(sql=QUERY)["mutants"]
    assert (first["verdict"], first["reason"]) == (
        "not judged",
        "a fixture, setUp or tearDown failed",
    )
    assert "not judged" not in {m["verdict"] for m in others}


@pytest.mark.parametrize("scope", ["function", "module"])
def test_a_failing_teardown_is_not_a_verdict(mutate, scope):
    found = mutate(f"""{BASE}
@pytest.fixture(scope="{scope}")
def rows():
    rows = ask()
    yield rows
    assert rows == [(2,), (3,)]

def test_it(rows): assert (3,) in rows
""")
    assert found.verdicts(sql=QUERY)["> -> ="] == "killed"
    assert found.verdicts(sql=QUERY)["drop WHERE"] == "not judged"
    assert "a fixture, setUp or tearDown failed" in found.reasons(sql=QUERY)


# What runs the query again in one place, and has kept the rows of the original in another. The
# test would notice each change to those, and none to what it runs again.
AGAIN = "assert ask()\n"
ONCE = "\n@functools.cache\ndef once(): return ask()\n"
KEPT_ROWS = {
    "a fixture, and the body": fixture("a", AGAIN, autouse=True) + "def test_it(): rows = once(); CHECK\n",
    "the body, and a fixture": fixture("rows", "return once()") + "def test_it(rows): ask(); CHECK\n",
    "two fixtures": fixture("a", AGAIN, "module") + fixture("rows", "return once()", "module", "a")
    + "def test_it(rows): CHECK\n",
    "a kept fixture, for the second test": fixture("a", AGAIN, "module", autouse=True)
    + "def test_a(): pass\ndef test_it(): rows = once(); CHECK\n",
    "one body": "def test_it(): ask(); rows = once(); CHECK\n",
    "one body, in turns": "def test_it(): rows = once(); ask(); CHECK\n",
    "one fixture": fixture("rows", "ask(); return once()") + "def test_it(rows): CHECK\n",
    "setUp, and the body": CASE.replace("SETUP", "def setUp(self): ask(); self.rows = []")
    .replace("self.rows; CHECK", "once(); CHECK"),
    "setUpClass, and the body": CASE.replace("SETUP", "@classmethod\n    def setUpClass(cls): ask(); cls.rows = []")
    .replace("self.rows; CHECK", "once(); CHECK"),
    "a query that DuckDB refuses": "def test_it():\n"
    "    with pytest.raises(duckdb.CatalogException): duckdb.connect().execute(QUERY)\n"
    "    rows = once(); CHECK\n",
}  # fmt: skip


@pytest.mark.parametrize("suite", KEPT_ROWS.values(), ids=KEPT_ROWS.keys())
def test_what_runs_the_query_again_says_nothing_of_what_does_not(mutate, suite):
    suite = suite.replace("CHECK", "assert rows == [(2,), (3,)]")
    found = mutate("import functools\n" + BASE + ONCE + suite)
    assert set(found.verdicts(sql=QUERY).values()) == {"not judged"}
    assert "it did not run the query again" in found.text


def test_a_result_that_is_kept_beside_a_text_with_two_queries(mutate):
    """Nobody gets the rows of the first, so it is no second place that reads the view."""
    found = mutate("""
        import functools

        @functools.cache
        def rows():
            import duckdb
            con = duckdb.connect()
            con.execute("CREATE TABLE t AS SELECT range AS x FROM range(4)")
            con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
            return con.execute("SELECT x FROM v").fetchall()

        def test_it(con):
            con.execute("CREATE TABLE IF NOT EXISTS t AS SELECT range AS x FROM range(4)")
            con.execute("CREATE OR REPLACE VIEW v AS SELECT x FROM t WHERE x > 1")
            con.execute("SELECT x FROM v; SELECT 1").fetchall()
            assert rows() == [(2,), (3,)]
    """)
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}


def test_a_test_that_kept_a_result_can_still_notice_a_change(mutate):
    found = mutate(
        "import functools\n" + BASE + ONCE + "def test_it(): assert once()\n"
        "def test_too(): once(); assert (3,) in ask()\n"
    )
    # Only the first test ran it for `once`, so it is no proof, and the second is one.
    verdicts = found.verdicts(sql=QUERY)
    assert verdicts == {c: "not judged" if 3 in rows else "killed" for c, rows in OF_V.items()}
    found = mutate(
        "import functools\n" + BASE + ONCE + "def test_it(): once(); assert (3,) in ask()\n"
    )
    assert found.verdicts(sql=QUERY) == verdicts


def test_a_call_that_duckdb_refuses_is_no_run_of_the_change(mutate):
    """The first call never finds its table. The second is left out for one change only."""
    found = mutate(
        BASE
        + """
def test_it():
    with pytest.raises(duckdb.CatalogException):
        duckdb.connect().execute(QUERY)
    if state["runs"] != 5:
        assert ask()
    state["runs"] += 1

state = {"runs": 1}
"""
    )
    # The suite, the run with nothing changed and the one with the original come first.
    first, second, *_ = [m["verdict"] for m in found.entry(sql=QUERY)["mutants"]]
    assert (first, second) == ("survived", "not judged")


# A query that runs more or less often because of a change, or another number of times for
# another test, and always as often with the original.
OFTEN = {
    "a loop over the rows": "def test_it():\n    for _ in ask(): ask()\n",
    "a loop until there are rows": "def test_it():\n    left = 3\n"
    "    while left and (1,) not in ask(): left -= 1\n",
    "a fixture for each test": fixture("rows", "return ask()")
    + "def test_it(rows): ask()\ndef test_too(rows): ask(); ask()\n",
    "a fixture that is set up again": fixture("rows", "return ask()", "module", "request", params=[1, 2])
    + fixture("other", "pass", "module", params=[1, 2])
    + "def test_a(rows): pass\ndef test_b(other): pass\ndef test_c(rows, other): pass\n",
    "tests in between": fixture("rows", "return ask()", "class")
    + "class TestA:\n    def test_a(self, rows): pass\n    def test_b(self): pass\n    def test_c(self, rows): ask()\n",
    "an error that is expected": "def test_it():\n"
    "    with pytest.raises(duckdb.CatalogException): duckdb.connect().execute(QUERY)\n    ask()\n",
}  # fmt: skip


@pytest.mark.parametrize("suite", OFTEN.values(), ids=OFTEN.keys())
def test_how_often_a_query_runs_can_differ(mutate, suite):
    found = mutate(BASE + suite, passed=8 if "params=" in suite else suite.count("def test_"))
    assert set(found.verdicts(sql=QUERY).values()) == {"survived"}


def test_two_views_with_one_name_in_one_query(mutate):
    found = mutate("""
        def test_it(con):
            con.execute("CREATE SCHEMA s")
            con.execute("CREATE VIEW main.w2 AS SELECT 5 AS x WHERE 1 < 2")
            con.execute("ATTACH ':memory:' AS other")
            con.execute("CREATE VIEW other.main.w2 AS SELECT 5 AS x WHERE 1 < 2")
            con.execute("SELECT * FROM w2 JOIN other.main.w2 AS o USING (x)").fetchall()
    """)
    assert "it did not run the query again" not in found.text


def test_what_prepares_data_in_a_fixture_is_never_changed(mutate, pytester):
    found = mutate(
        """
        import duckdb
        import pytest

        @pytest.fixture(scope="module")
        def data(tmp_path_factory):
            con = duckdb.connect()
            file = tmp_path_factory.mktemp("data") / "t.csv"
            con.execute("CREATE TABLE t AS SELECT range AS x FROM range(9) WHERE range > 2")
            con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x < 6")
            con.execute("CREATE TABLE of_v AS SELECT x FROM v; INSERT INTO of_v SELECT x + 1 FROM v")
            con.execute(f"COPY (SELECT x FROM v WHERE x > 3) TO '{file}'")
            found = [con.table(name).count("*").fetchall()[0][0] for name in ("t", "of_v")]
            with open("seen.txt", "a") as seen:
                print(*found, len(file.read_text().split()), file=seen)
            return con

        def test_it(data):
            assert data.execute("SELECT count(*) FROM v").fetchone()
            assert data.execute("SELECT count(*) FROM of_v").fetchone() == (6,)
        """,
    )
    tried = sum(m["verdict"] == "survived" for e in found.json["recorded"] for m in e["mutants"])
    seen = (pytester.path / "seen.txt").read_text().splitlines()
    assert set(found.verdicts(view="main.v").values()) == {"survived"}
    assert len(seen) > tried > 2
    assert set(seen) == {"6 6 3"}
    reasons = {n["reason"] for n in found.json["not_mutated"]}
    assert reasons == {IN_WRITE, "not a SELECT", "built with relation methods"}


def test_rows_that_a_fixture_loads_again_are_changed(mutate):
    """Nothing tells such a SELECT from one whose rows a test checks."""
    found = mutate("""
        import pytest

        @pytest.fixture
        def more(con):
            (last,) = con.execute("SELECT max(x) FROM t").fetchone()
            con.execute("INSERT INTO t VALUES (?, 0)", [last + 1])
            return con

        def test_it(more):
            assert more.sql("SELECT x FROM t WHERE y = 0").fetchall() == [(4,)]
    """)
    assert found.verdicts(sql="SELECT max(x) FROM t") == {"max() -> min()": "killed"}


def test_no_value_of_a_fixture_lasts_until_the_next_rerun(mutate, monkeypatch):
    """One from another change, or from the suite's own run, would have other rows."""
    made = []
    monkeypatch.setattr(sys, "made_by_fixtures", made, raising=False)
    scopes = ("session", "package", "module", "class", "function")
    fixtures = "".join(fixture(f"of_{s}", f"yield made({s!r})", s, autouse=True) for s in scopes)
    names = [f"of_{scope}" for scope in scopes]
    found = mutate(
        f"""{BASE}
import sys

def made(scope):
    sys.made_by_fixtures.append(scope)
    return ask()

{fixtures}
@pytest.mark.parametrize("n", [1, 2])
def test_it({", ".join(names)}, n):
    assert {" == ".join(names)}
""",
        passed=2,
    )
    verdicts = found.verdicts(sql=QUERY)
    assert set(verdicts.values()) == {"survived"}
    # The suite's own run, the one with nothing changed, and the original before and after.
    reruns = len(verdicts) + 4
    assert {scope: made.count(scope) for scope in scopes} == {
        scope: reruns * (1 + (scope in ("class", "function"))) for scope in scopes
    }


def test_the_limit_is_also_for_a_fixture(mutate):
    slow = "SELECT count(*) FROM range(300000) a, range(300000) b WHERE a.range = b.range"
    found = mutate(
        BASE
        + fixture("rows", f"return duckdb.sql('{slow}').fetchall()", "module")
        + "def test_it(rows): pass\ndef test_too(rows): assert rows == [(300000,)]\n",
        "--duckmut-timeout=0.3",
    )
    assert found.verdicts(sql=slow)["drop WHERE"] == "timeout"


def test_the_limit_is_also_for_a_relation_from_a_fixture(mutate):
    """The second test runs the changed query without any call that has its text."""
    slow = "SELECT count(*) FROM range(1000000) a, range(1000000) b WHERE a.range = b.range"
    start = time.monotonic()
    found = mutate(
        BASE
        + fixture("lazy", f"return duckdb.sql('{slow}')", "module")
        + "def test_it(lazy): pass\ndef test_too(lazy): assert lazy.fetchall() == [(1000000,)]\n",
        "--duckmut-timeout=0.3",
    )
    assert found.verdicts(sql=slow)["drop WHERE"] == "timeout"
    assert time.monotonic() - start < 60


def test_the_time_before_the_change_is_not_part_of_the_limit(mutate):
    """A fixture that is slow only when it is set up for the first mutant."""
    found = mutate(
        BASE
        + "import time\nmade = []\n"
        + fixture("slow", "made.append(1); time.sleep(3 * (len(made) == 4))")
        + "def test_it(slow): assert (3,) in ask()\n",
        "--duckmut-timeout=1",
    )
    assert set(found.verdicts(sql=QUERY).values()) == {"survived", "killed"}


def test_a_slow_fixture_of_an_earlier_test_is_not_part_of_the_limit(mutate):
    """With nothing changed `test_a` waits for it, and with a change `test_b`, after its query."""
    query = "SELECT x FROM (VALUES (true)) r(x) WHERE x"  # with one change
    found = mutate(
        BASE
        + "import time\n"
        + fixture("slow", "time.sleep(0.5)", "session")
        + "def test_a(slow): duckdb.connect().execute('SELECT 1 FROM (VALUES (true)) r(x) WHERE x')\n"
        + "def test_b(request):\n"
        + f"    assert duckdb.connect().execute('{query}').fetchall()\n"
        + "    request.getfixturevalue('slow')\n",
        "--duckmut-timeout=0.4",
    )
    assert found.verdicts(sql=query) == {"drop WHERE": "survived"}


def test_a_change_that_duckdb_refuses_in_a_fixture_is_invalid(mutate):
    """DuckDB gives no plan here, so only running it tells."""
    query = "SELECT avg(DATE '2020-01-01'), max(a) FROM frame WHERE a > 1"
    found = mutate(
        BASE
        + f"""
@pytest.fixture(scope="module")
def row():
    con = duckdb.connect()
    frame = con.sql("FROM range(4) r(a)")
    return con.execute("{query}").fetchone()

def test_uses(row): pass
def test_checks(row): assert row[1] == 3
"""
    )
    verdicts = found.verdicts(sql=query)
    assert verdicts["avg() -> sum()"] == "invalid"
    assert verdicts["max() -> min()"] == "killed"
    assert verdicts["> -> >="] == "survived"


# --- the original does not always bind ------------------------------------------------------


def test_a_query_that_first_meets_no_table(mutate):
    found = mutate("""
        import duckdb
        import pytest

        QUERY = "SELECT avg(DATE '2020-01-01'), max(a) FROM late WHERE a > 1"

        def test_retry():
            con = duckdb.connect()
            with pytest.raises(duckdb.CatalogException):
                con.execute(QUERY)
            con.execute("CREATE TABLE late AS FROM range(4) r(a)")
            assert con.execute(QUERY).fetchone()[1] == 3
    """)
    verdicts = found.verdicts(sql="SELECT avg(DATE '2020-01-01'), max(a) FROM late WHERE a > 1")
    assert verdicts["avg() -> sum()"] == "invalid"
    assert verdicts["max() -> min()"] == verdicts["> -> ="] == "killed"
    assert verdicts["> -> >="] == "survived"


def test_a_variable_of_python_that_is_first_not_there(mutate):
    """DuckDB gives no plan here, so only running a change can tell that it is invalid."""
    found = mutate("""
        import duckdb
        import pytest

        QUERY = "SELECT avg(DATE '2020-01-01'), max(a) FROM late WHERE a > 1"

        def test_retry():
            con = duckdb.connect()
            with pytest.raises(duckdb.CatalogException):
                con.execute(QUERY)
            late = con.sql("FROM range(4) r(a)")
            assert con.execute(QUERY).fetchone()[1] == 3
    """)
    verdicts = found.verdicts(sql="SELECT avg(DATE '2020-01-01'), max(a) FROM late WHERE a > 1")
    assert verdicts["avg() -> sum()"] == "invalid"
    assert verdicts["max() -> min()"] == verdicts["> -> ="] == "killed"
    assert verdicts["> -> >="] == "survived"


def test_a_value_of_the_session_drops_no_change(mutate):
    found = mutate("""
        def test_it(con):
            con.execute("SET VARIABLE level = 5")
            con.execute("CREATE MACRO level() AS getvariable('level')")
            con.execute("CREATE VIEW high AS SELECT x FROM t WHERE level() >= 3")
            assert con.execute("SELECT x FROM high WHERE x < 9 AND 9 > x").fetchall()
            assert con.execute("SELECT y FROM t WHERE getvariable('level') >= 3").fetchall()
    """)
    assert "equivalent" not in found.json["counts"]
    assert found.verdicts(view="main.high")[">= -> >"] == "survived"


def test_a_result_kept_between_tests_is_not_judged(mutate):
    found = mutate("""
        import functools

        @functools.cache
        def rows():
            import duckdb
            return duckdb.connect().execute("SELECT x FROM range(3) r(x) WHERE x < 1").fetchall()

        def test_it(con):
            assert rows() == [(0,)]
            con.execute("SELECT 2.5 AS b")
    """)
    query = "SELECT x FROM range(3) r(x) WHERE x < 1"
    assert set(found.verdicts(sql=query).values()) == {"not judged"}
    assert "it did not run the query again" in found.text
    assert found.json["score"] is None
    assert "Score: none" in found.text


def test_fixtures_of_every_scope_are_new_for_each_mutant(mutate):
    found = mutate("""
        import duckdb
        import pytest

        @pytest.fixture(scope="session")
        def shared():
            con = duckdb.connect()
            con.execute("CREATE TABLE t AS SELECT unnest([1, 2]) AS x")
            con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
            return con

        def test_writes(shared):
            shared.execute("INSERT INTO t SELECT x + 5 FROM v")
            assert shared.execute("SELECT count(*) FROM v").fetchone() == (2,)

        def test_reads(shared):
            assert shared.execute("SELECT x FROM t").fetchall() == [(1,), (2,), (7,)]
            assert shared.execute("SELECT count(*) FROM v").fetchone() == (2,)
    """)
    assert_killed(found)


@pytest.mark.parametrize("asks", ["def con(tmp_path):", "def con(tmp_path_factory):"])
def test_reruns_leave_no_files_in_the_temporary_folder(mutate, pytester, asks):
    """A database for each test of each mutant would fill the disk."""
    base = pytester.path / "base"
    found = mutate(
        f"""
        import duckdb
        import pytest

        @pytest.fixture
        {asks}
            folder = {"tmp_path" if "factory" not in asks else 'tmp_path_factory.mktemp("own")'}
            assert not list(folder.iterdir())
            with duckdb.connect(str(folder / "my.duckdb")) as con:
                con.execute("CREATE TABLE t AS SELECT range AS x FROM range(4)")
                yield con

        def test_weak(con):
            assert con.execute("SELECT x FROM t WHERE x > 1").fetchall()

        def test_strong(con):
            assert len(con.execute("SELECT x FROM t WHERE x > 2").fetchall()) == 1
        """,
        f"--basetemp={base}",
        passed=2,
    )
    verdicts = [m["verdict"] for e in found.json["recorded"] for m in e["mutants"]]
    assert {"killed", "survived"} <= set(verdicts)
    assert len([path for path in base.iterdir() if not path.is_symlink()]) > len(verdicts)
    # The suite's own two are kept, as pytest does.
    assert len(list(base.rglob("my.duckdb"))) == 2


def test_a_file_that_a_test_keeps_open_goes_after_a_later_rerun(mutate, pytester, monkeypatch):
    """Windows does not remove an open file."""
    base = pytester.path / "base"
    kept = []
    monkeypatch.setattr(sys, "kept_by_the_suite", kept, raising=False)
    found = mutate(
        """
        import sys
        import duckdb

        def test_it(tmp_path):
            for file in sys.kept_by_the_suite:
                file.close()
            sys.kept_by_the_suite.append(open(tmp_path / "log.txt", "w"))
            assert duckdb.sql("SELECT x FROM range(4) r(x) WHERE x > 1").fetchall()
        """,
        f"--basetemp={base}",
    )
    kept[-1].close()
    assert len(kept) > 1 + len(found.json["recorded"][0]["mutants"])
    left = {path.parent.name for path in base.rglob("log.txt")}
    # The suite's own, and on Windows the last one, which was still open.
    last = {Path(kept[-1].name).parent.name} if sys.platform == "win32" else set()
    assert left == {Path(kept[0].name).parent.name} | last


@pytest.mark.parametrize(
    "message",
    [
        'Could not set lock on file "/tmp/a.db": Conflicting lock is held in python (PID 7).',
        'Cannot open file "a.db": The process cannot access the file because it is being used by'
        " another process.",
        'Cannot open file "a.db": Der Prozess kann nicht auf die Datei zugreifen, da sie von einem'
        " anderen Prozess verwendet wird.\n\nFile is already open in \npython.exe (PID 7)",
    ],
)
def test_a_locked_file_is_known_on_each_system(message):
    assert locked(duckdb.IOException(f"IO Error: {message}"))
    assert not locked(duckdb.IOException('IO Error: Cannot open file "a.db": No such file'))
    assert not locked(ValueError(message))


def test_what_a_change_leaves_behind_does_not_count(mutate):
    found = mutate("""
        import duckdb

        con = duckdb.connect()
        con.execute("CREATE TABLE log (x INTEGER)")

        def test_it():
            con.execute("INSERT INTO log SELECT 1 WHERE 2 < 1")
            rows = con.execute("SELECT x FROM range(3) r(x) WHERE x > 2").fetchall()
            con.executemany("INSERT INTO log VALUES (?)", rows or [[None]])
            assert con.execute("SELECT count(x) FROM log").fetchone() == (0,)
    """)
    query = "SELECT x FROM range(3) r(x) WHERE x > 2"
    assert set(found.verdicts(sql=query).values()) == {"not judged"}
    assert "a change left something behind" in found.text


def test_a_failed_test_does_not_keep_its_database_open(pytester):
    pytester.makepyfile("""
        from pathlib import Path
        import duckdb

        def test_it():
            Path("fixed.db").unlink(missing_ok=True)
            con = duckdb.connect("fixed.db")
            con.execute("CREATE TABLE t AS SELECT unnest([1, 2, 3]) AS x")
            assert con.execute("SELECT x FROM t WHERE x > 1").fetchall() == [(2,), (3,)]
            con.close()
    """)
    # In this process pytester itself would keep every error.
    result = pytester.runpytest_subprocess(*JUDGE)
    result.stdout.fnmatch_lines(["Score: 100.0%, 4 of 4 changes were noticed", "     4  killed *"])


def test_recording_does_not_keep_a_failed_tests_database_open(pytester):
    pytester.makepyfile("""
        import gc
        import duckdb

        def test_fails():
            con = duckdb.connect("kept.db")
            con.execute("SELECT 1").fetchall()
            con.execute("SELECT nothing")

        def test_other_settings():
            gc.collect()
            duckdb.connect("kept.db", read_only=True)
    """)
    pytester.runpytest_subprocess("-p", "no:duckmut").assert_outcomes(passed=1, failed=1)
    pytester.runpytest_subprocess(*JUDGE).assert_outcomes(passed=1, failed=1)


@pytest.mark.parametrize("scope", ["function", "module"])
def test_a_broken_fixture_is_not_a_kill(mutate, scope):
    found = mutate(f"""
        import duckdb
        import pytest

        made = []

        @pytest.fixture(scope="{scope}")
        def breaks():
            made.append(1)
            assert len(made) not in (4, 5)  # the first two mutants

        def test_it(request):
            request.getfixturevalue("breaks")
            duckdb.connect().execute("SELECT x FROM range(3) r(x) WHERE x < 1").fetchall()
    """)
    entry = found.entry(sql="SELECT x FROM range(3) r(x) WHERE x < 1")
    assert [m["verdict"] for m in entry["mutants"]] == ["not judged"] * 2 + ["survived"] * 3
    assert entry["mutants"][0]["reason"] == "a fixture, setUp or tearDown failed"


def test_a_broken_set_up_is_not_a_kill(mutate):
    found = mutate("""
        import unittest
        import duckdb

        class Test(unittest.TestCase):
            made = []

            def setUp(self):
                self.made.append(1)
                assert len(self.made) != 4  # the first mutant

            def test_it(self):
                duckdb.connect().execute("SELECT x FROM range(3) r(x) WHERE x < 1").fetchall()
    """)
    entry = found.entry(sql="SELECT x FROM range(3) r(x) WHERE x < 1")
    assert [m["verdict"] for m in entry["mutants"]] == ["not judged"] + ["survived"] * 4


def test_a_crash_of_the_plugin_is_not_a_verdict(mutate, monkeypatch):
    change = importlib.import_module("pytest_duckmut.change")

    def broken(self, call):
        raise RuntimeError("a bug")

    monkeypatch.setattr(change.Change, "changed", broken)
    found = mutate(reads_v("rows = con.execute('SELECT x FROM v').fetchall()"))
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}
    assert found.reasons(view="main.v") == {"could not be recorded: RuntimeError: a bug"}


def test_an_interrupt_stops_the_run_and_the_rest_is_not_judged(pytester):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile("""
        runs = []

        def test_it(con):
            rows = con.execute("SELECT x FROM v").fetchall()
            runs.append(1)
            if len(runs) == 5:
                raise KeyboardInterrupt
            assert rows == [(2,), (3,)]
    """)
    out = pytester.path / "out.json"
    result = pytester.runpytest_inprocess(
        *JUDGE, "--duckmut-json", str(out), "--pdb", no_reraise_ctrlc=True
    )
    assert result.ret == pytest.ExitCode.INTERRUPTED
    found = Found(result, out)
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}
    assert "the run was stopped" in found.text


def test_a_test_that_fails_the_second_time_is_named_and_left_out(mutate):
    found = mutate("""
        runs = []

        def test_flaky(con):
            runs.append(1)
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
            assert len(runs) != 2

        def test_steady(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()
    """)
    assert list(found.left_out) == ["test_flaky"]
    assert "::test_flaky: it does not pass a second time with nothing changed" in found.text
    assert found.verdicts(view="main.v")["drop WHERE"] == "survived"
    assert "1 more read it but were left out" in found.text


@pytest.mark.parametrize(
    ("skips", "reason", "outcome"),
    [
        ("True", "it does not pass with nothing changed", {"skipped": 1}),
        (
            "len(runs) == 2",
            "it does not pass a second time with nothing changed, on one DuckDB thread",
            {"passed": 1},
        ),
    ],
)
def test_a_test_that_is_skipped_is_left_out(mutate, skips, reason, outcome):
    found = mutate(
        f"""
        import pytest

        runs = []

        def test_it(con):
            runs.append(1)
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
            if {skips}:
                pytest.skip("not today")
    """,
        **outcome,
    )
    assert found.left_out == {"test_it": reason}
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}


def test_a_test_that_sees_the_check_is_used_all_the_same(mutate):
    """The check runs queries on the test's connection, and this test counts transactions."""
    found = mutate("""
        import duckdb

        def test_it():
            con = duckdb.connect()
            before = con.execute("SELECT txid_current()").fetchall()[0][0]
            rows = con.execute("SELECT x FROM range(3) r(x) WHERE x < 1").fetchall()
            after = con.execute("SELECT txid_current()").fetchall()[0][0]
            assert after < before + 10  # each call takes one or two, the check many
            assert rows == [(0,)]
    """)
    query = "SELECT x FROM range(3) r(x) WHERE x < 1"
    assert found.verdicts(sql=query)["drop WHERE"] == "killed"
    assert not found.entry(sql=query)["not_used"]


def test_a_suite_that_fails_unchanged_says_so(mutate):
    found = mutate(
        """
        def test_fails(con):
            assert con.execute("SELECT x FROM v").fetchall() == []

        def test_passes(con):
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
    """,
        passed=1,
        failed=1,
    )
    assert found.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "THE SUITE FAILS WITH NOTHING CHANGED: 1 failed" in found.text
    assert found.left_out == {"test_fails": "it does not pass with nothing changed"}
    assert_killed(found)


# --- threads ----------------------------------------------------------------------------


BY_K = "SELECT k FROM big WHERE i >= 0 GROUP BY k"


@pytest.mark.parametrize("config", ["", "config={'threads': 8}"])
def test_verdicts_do_not_depend_on_the_order_that_threads_give(mutate, pytester, config):
    (pytester.path / "big.py").write_text(f"""
import duckdb

def big():
    con = duckdb.connect({config})
    con.execute("CREATE TABLE big AS SELECT i, (i % 50000)::INTEGER AS k FROM range(1000000) t(i)")
    return con
""")
    suite = """
        from big import big

        runs = []

        def test_it():
            con = big()
            rows = con.execute("SELECT k FROM big WHERE i >= 0 GROUP BY k").fetchall()
            assert len(rows) == 50000
            runs.append(1)
            assert len(runs) == 1 or rows[0][0] % 2 == 0
            with open("orders.txt", "a") as file:
                file.write(f"{hash(tuple(rows))}\\n")
    """
    orders = set()
    for _ in range(4):
        (pytester.path / "orders.txt").unlink(missing_ok=True)
        found = mutate(suite)
        assert found.verdicts(sql=BY_K) == {
            "drop WHERE": "survived",
            "drop GROUP BY": "killed",
            ">= -> >": "killed",  # without the row with 0, the first row is another
            ">= -> =": "killed",
            "0 -> -1": "survived",
        }
        orders |= set((pytester.path / "orders.txt").read_text().split()[1:])
    assert len(orders) == 1


def test_a_test_that_needs_threads_is_left_out(mutate):
    found = mutate("""
        def test_sets(con):
            con.execute("SET threads = 3")
            assert con.execute("SELECT current_setting('threads')").fetchone() == (3,)
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]

        def test_does_not_look(con):
            con.execute("SET threads = 3")
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
    """)
    assert found.left_out == {
        "test_sets": "it does not pass a second time with nothing changed, on one DuckDB thread"
    }
    assert_killed(found)


def test_threads_set_after_a_relation_was_made(mutate, pytester):
    mutate("""
        def test_it(con):
            rows = con.sql("SELECT current_setting('threads') FROM v")
            con.execute("PRAGMA threads = 3")
            with open("log.txt", "a") as file:
                file.write(f"{rows.fetchall()[0][0]} ")
    """)
    assert set((pytester.path / "log.txt").read_text().split()[1:]) == {"1"}


@pytest.mark.parametrize("state", ["pass", "con.begin()", "abort(con)", "pending(con)"])
def test_threads_are_put_back_and_the_suites_own_run_keeps_them(mutate, pytester, state):
    (pytester.path / "kept.py").write_text("""
import duckdb

def threads(con):
    return con.cursor().execute("SELECT current_setting('threads')").fetchone()[0]

def abort(con):
    con.begin()
    try:
        con.execute("SELECT 1 / 0, error('no')")
    except duckdb.Error:
        pass

def pending(con):
    con.execute("FROM range(1000000)").fetchone()

shared = duckdb.connect(config={"threads": 5})
other = duckdb.connect(config={"threads": 6})  # only ever used through cursors
duckdb.execute("SET threads = 7")
file = duckdb.connect("kept.db")
file.execute("SET threads = 4")
same = duckdb.connect("kept.db")
same.execute("SELECT 1")
read = duckdb.connect(config={"threads": 3})
closed = duckdb.connect()
closed.execute("SELECT 1")
closed.close()
ASKS = "SELECT current_setting('threads')"
made = [read.sql(ASKS), duckdb.sql(ASKS)]  # nothing else is called to read them
""")
    conftest = (
        CONFTEST
        + f"""
import kept
from kept import abort, pending

def now():
    numbers = [r.fetchall()[0][0] for r in kept.made]
    return numbers + [kept.threads(c) for c in (kept.shared, kept.other, kept.file)]

@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtestloop(session):
    con = kept.shared
    {state}
    try:
        return (yield)
    finally:
        with open("after.txt", "w") as file:
            file.write(str(now()))

@pytest.fixture(autouse=True)
def log():
    yield
    with open("log.txt", "a") as file:
        file.write(str(now()) + "\\n")
"""
    )
    mutate(
        """
        import duckdb
        import kept

        def test_it(con):
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
            assert kept.other.cursor().execute("SELECT 1").fetchall()
            assert duckdb.execute("SELECT 1").fetchall()
            duckdb.connect("kept.db").execute("SELECT 1")
    """,
        conftest=conftest,
    )
    lines = (pytester.path / "log.txt").read_text().splitlines()
    assert lines[0] == "[3, 7, 5, 6, 4]"
    assert set(lines[1:]) == {"[1, 1, 1, 1, 1]"}
    assert (pytester.path / "after.txt").read_text() == "[3, 7, 5, 6, 4]"


# --- names and lines --------------------------------------------------------------------


def test_a_view_over_a_temporary_file_keeps_its_names(mutate):
    suite = """
        import duckdb

        def test_it(tmp_path):
            file = tmp_path / "a.parquet"
            con = duckdb.connect()
            con.execute(f"COPY (SELECT unnest([1, 2, 3]) AS x) TO '{file}'")
            con.execute(f"CREATE VIEW f AS SELECT x FROM '{file}' WHERE x > 1")
            assert con.execute("SELECT x FROM f").fetchall() == [(2,), (3,)]
            assert con.execute(f"SELECT x FROM '{file}' WHERE x < 2").fetchall() == [(1,)]
            file.unlink()  # so that no later run can read this one's
    """
    runs = [mutate(suite), mutate(suite)]
    names = [[m["name"] for e in r.json["recorded"] for m in e["mutants"]] for r in runs]
    assert names[0] == names[1] and len(names[0]) == 8
    assert_killed(runs[0], view="main.f")
    assert runs[0].json["counts"] == {"killed": 8}


def test_one_view_over_two_temporary_files_is_one_view(mutate):
    found = mutate("""
        import duckdb

        def reads(tmp_path):
            con = duckdb.connect()
            con.execute(f"COPY (SELECT unnest([1, 2, 3]) AS x) TO '{tmp_path}/a.parquet'")
            con.execute(f"CREATE VIEW f AS SELECT x FROM '{tmp_path}/a.parquet' WHERE x > 1")
            return con.execute("SELECT x FROM f").fetchall()

        def test_one(tmp_path):
            assert len(reads(tmp_path)) == 2

        def test_two(tmp_path):
            assert (2,) in reads(tmp_path)
    """)
    entry = found.entry(view="main.f")
    assert len(entry["tests"]) == 2
    assert {m["line"] for m in entry["mutants"]} == {1}
    assert_killed(found, view="main.f")


def test_two_temporary_folders_in_one_query_stay_apart(mutate):
    found = mutate(
        """
        import duckdb
        import pytest

        @pytest.mark.parametrize("twice", [False, True])
        def test_it(tmp_path_factory, twice):
            con = duckdb.connect()
            one, two = (tmp_path_factory.mktemp("a") for _ in range(2))
            two = one if twice else two
            con.execute(f"COPY (SELECT 1 AS x) TO '{one}/a.parquet'")
            if not twice:
                con.execute(f"COPY (SELECT 2 AS x) TO '{two}/a.parquet'")
            query = f"FROM '{one}/a.parquet' a, '{two}/a.parquet' b SELECT a.x, b.x WHERE a.x < 2"
            assert con.execute(query).fetchall() == [(1, 1 if twice else 2)]
    """,
        passed=2,
    )
    assert not found.left_out
    assert len(found.json["recorded"]) == 2


VIEW = """-- The rows that count.
CREATE VIEW kept AS
SELECT * EXCLUDE (y, x), x AS z
FROM t
WHERE x > 1
  AND y < 90;
"""
READS_KEPT = """
        from pathlib import Path

        def test_it(con):
            con.execute({})
            assert con.execute("SELECT z FROM kept").fetchall() == [(2,), (3,)]
"""


@pytest.mark.parametrize(("copies", "file", "line"), [(1, "sql/a.sql", 6), (2, None, 4)])
def test_a_view_names_its_line_and_sql_file(mutate, pytester, copies, file, line):
    pytester.mkdir("sql")
    pytester.mkdir("build")
    pytester.mkdir("environment")  # which this file makes a virtual one
    (pytester.path / "environment" / "pyvenv.cfg").touch()
    for name in [*["sql/a.sql", "sql/b.sql"][:copies], "build/a.sql", "environment/a.sql"]:
        (pytester.path / name).write_text("SELECT 1;\n" + VIEW)
    found = mutate(READS_KEPT.format("Path('sql/a.sql').read_text()"))
    entry = found.entry(view="main.kept")
    lines = {m["change"]: m["line"] for m in entry["mutants"]}
    assert entry["file"] == file
    assert (lines["> -> >="], lines["< -> <="]) == (line, line + 1)
    where = f"{file}:{line + 1}" if file else f"line {line + 1}"
    assert f"  {where}: < -> <=  [" in found.text


def test_a_statement_read_with_the_line_ends_of_windows_has_its_file(mutate, pytester):
    (pytester.path / "a.sql").write_bytes(("SELECT 1;\n" + VIEW).replace("\n", "\r\n").encode())
    found = mutate(READS_KEPT.format("Path('a.sql').read_bytes().decode()"))
    entry = found.entry(view="main.kept")
    assert entry["file"] == "a.sql"
    assert {m["change"]: m["line"] for m in entry["mutants"]}["> -> >="] == 6


def test_two_statements_for_one_view_give_no_line(mutate):
    found = mutate(
        """
        import duckdb
        import pytest

        @pytest.mark.parametrize("space", [" ", "\\n"])
        def test_it(space):
            con = duckdb.connect()
            con.execute(f"CREATE VIEW v AS{space}SELECT 1 AS x WHERE 1 < 2")
            assert con.execute("SELECT x FROM v").fetchall() == [(1,)]
    """,
        passed=2,
    )
    assert {m["line"] for m in found.entry(view="main.v")["mutants"]} == {None}


def test_a_view_with_exclude_has_its_line(mutate):
    found = mutate("""
        import duckdb

        def test_it():
            con = duckdb.connect()
            con.execute("CREATE TABLE t AS SELECT 1 AS x, 2 AS a, 3 AS b, 4 AS c, 5 AS d")
            for order in ("a, b, c, d", "d, c, b, a"):
                name = "v_" + order[0]
                con.execute(f"CREATE VIEW {name} AS\\nSELECT * EXCLUDE ({order}) FROM t WHERE x < 2")
                assert con.execute(f"SELECT x FROM {name}").fetchall() == [(1,)]
    """)
    for view in ("main.v_a", "main.v_d"):
        assert {m["line"] for m in found.entry(view=view)["mutants"]} == {2}


def test_a_line_that_is_not_known_is_left_out(mutate):
    suite = """
        def test_relation(con):
            con.sql("SELECT x FROM t WHERE x > 1").create_view("made")
            con.execute("SELECT x FROM made")
    """
    found = mutate(suite)
    assert {m["line"] for m in found.entry(view="main.made")["mutants"]} == {None}
    assert "  line unknown: drop WHERE  [" in found.text
    again = mutate(suite)  # DuckDB gives the relation another name
    names = [[m["name"] for m in f.entry(view="main.made")["mutants"]] for f in (found, again)]
    assert names[0] == names[1]


# --- options ----------------------------------------------------------------------------

TWO = """
        def test_it(con):
            assert con.execute("SELECT x FROM w").fetchall() == [(2,)]
            assert con.execute("SELECT x FROM t WHERE x = 1").fetchall() == [(1,)]
"""


def judged(found):
    return {
        (e["view"] or e["sql"], m["change"])
        for e in found.json["recorded"]
        for m in e["mutants"]
        if "verdict" in m
    }


def test_only_limits_the_run(mutate):
    everything = mutate(TWO)
    assert {what for what, _ in judged(mutate(TWO, "--duckmut-only=W"))} == {"main.w"}
    of_v = {("main.v", change) for change in OF_V}
    assert judged(mutate(TWO, "--duckmut-only=V")) == of_v
    assert judged(mutate(TWO, "--duckmut-only=main.v")) == of_v
    name = everything.entry(view="main.w")["mutants"][0]["name"]
    both = judged(mutate(TWO, "--duckmut-only", name, "--duckmut-only", "from t"))
    assert {what for what, _ in both} == {"main.w", "SELECT x FROM t WHERE x = 1"}
    assert len(both) == 1 + len(everything.entry(sql="SELECT x FROM t WHERE x = 1")["mutants"])
    nothing = mutate(TWO, "--duckmut-only=nope")
    assert not judged(nothing)
    assert "no view, change or query matches 'nope'. It takes the name" in nothing.text
    assert "but not the name of a file" in nothing.text


def test_the_score_sets_the_exit_status(mutate):
    weak = "def test_it(con):\n    assert (3,) in con.execute('SELECT x FROM v').fetchall()"
    assert mutate(weak).result.ret == 0
    assert mutate(weak, "--duckmut-fail-under=25").result.ret == 0
    failed = mutate(weak, "--duckmut-fail-under=26")
    assert failed.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "FAILED: the score is under --duckmut-fail-under=26" in failed.text
    nothing = mutate(weak, "--duckmut-only=nope", "--duckmut-fail-under=0")
    assert nothing.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "FAILED: no score for --duckmut-fail-under=0: no change was judged" in nothing.text
    assert "the score is under" not in nothing.text


# A suite, options, the words that say why nothing was judged.
NOTHING = {
    "no query": ("def test_it(): pass", [], "ran no query with Python's duckdb"),
    "only on import": (
        "import duckdb\n\nROWS = duckdb.sql('SELECT 1 WHERE 2 > 1').fetchall()\n\ndef test_it(): assert ROWS",
        [],
        "all queries ran outside the tests and their fixtures, such\nas on import",
    ),
    "a fixture that loads data": (
        "def test_it(con): pass", [], "no test ran a SELECT that duckmut can.*a test or a fixture"
    ),
    "no SELECT": (
        "def test_it(con): con.execute('DELETE FROM t')", [], "no test ran a SELECT that duckmut can"
    ),
    "only in statements that write": (
        "def test_it(con): con.execute('CREATE TABLE n AS SELECT x FROM t WHERE x > 1')",
        [],
        "every SELECT that ran is in a statement that writes.*It can check the same SELECT in a view",
    ),
    "in a statement that writes, and nothing to change": (
        "def test_it(con): con.execute('CREATE TABLE n AS SELECT x FROM t; SELECT x FROM n')",
        [],
        "have nothing that duckmut.*does not check a SELECT in a statement that writes",
    ),
    "a fixture, and nothing to change": (
        "def test_it(con): con.execute('SELECT x FROM t')",
        [],
        "have nothing that duckmut.*Others were left out",
    ),
    "nothing to change": (
        "import duckdb\n\ndef test_it(): duckdb.execute('SELECT 1.5')",
        [],
        "have nothing that duckmut\nchanges, such as a join, a condition or a sum.$",
    ),
    "only": ("def test_it(con): assert con.sql('FROM v').fetchall()",
        ["--duckmut-only=nope"], "--duckmut-only leaves nothing"),
    "no test": ("def test_it(con): con.execute('SELECT x FROM v')", ["-k", "nope"], "no test ran"),
}  # fmt: skip


@pytest.mark.parametrize("workers", [[], ["-n1"]], ids=["", "xdist"])
@pytest.mark.parametrize(("suite", "options", "why"), NOTHING.values(), ids=NOTHING.keys())
def test_a_run_with_nothing_to_judge_says_why(pytester, suite, options, why, workers):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(suite)
    result = pytester.runpytest_subprocess(*JUDGE, *options, *workers)
    ran = "-k" not in options
    assert result.ret == (pytest.ExitCode.OK if ran else pytest.ExitCode.NO_TESTS_COLLECTED)
    text = result.stdout.str().partition("= duckmut =")[2]
    said = re.search(r"^Nothing was changed, because (?:.+\n)+?(?==|Not mutated)", text, re.M)[0]
    assert re.search(why, said.rstrip(), re.S), said
    assert not re.search("Score|survived|one place at a time|killed", text)


@pytest.mark.parametrize(
    ("query", "below"),
    [
        ("SELECT avg(d) FROM (SELECT DATE '2020-01-01' AS d)", "1 that DuckDB refuses"),
        ("SELECT 'a' AS a WHERE 2 >= 2 OR 1 = 1", "Not judged, and not in the score"),
    ],
)
def test_a_run_whose_changes_were_not_judged_says_so(mutate, query, below):
    skip = "import duckdb, pytest\n\ndef test_it():\n    duckdb.execute(QUERY).fetchall()"
    dropped = "refuses" in below
    skip += "" if dropped else "\n    pytest.skip('no')"
    found = mutate(
        skip.replace("QUERY", repr(query)),
        "--duckmut-fail-under=0",
        **({"passed": 1} if dropped else {"skipped": 1}),
    )
    assert found.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "no change could be judged" in found.text and below in found.text
    assert "Score: none, because no change was judged" in found.text
    assert "FAILED: no score for --duckmut-fail-under=0" in found.text
    assert not re.search("one place at a time|a test failed", found.text)


@pytest.mark.parametrize("workers", [[], ["-n2"]], ids=["", "xdist"])
def test_a_result_that_cannot_be_written_still_has_its_report(pytester, workers):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile("""
        from pathlib import Path

        def test_it(con):
            Path("out.json").mkdir(exist_ok=True)
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
    """)
    result = pytester.runpytest_subprocess(*JUDGE, "--duckmut-json=out.json", *workers)
    assert result.ret == pytest.ExitCode.TESTS_FAILED
    result.assert_outcomes(passed=1)
    result.stdout.fnmatch_lines(
        ["Score: 100.0%, 4 of 4*", "FAILED: --duckmut-json could not be written: *out.json*"]
    )
    assert "Traceback" not in result.stdout.str() + result.stderr.str()


@pytest.mark.parametrize("workers", [[], ["-n2"]], ids=["", "xdist"])
def test_a_folder_is_refused_before_any_test_runs(pytester, workers):
    pytester.makepyfile("def test_it(): open('ran', 'w').close()")
    result = pytester.runpytest_subprocess(*JUDGE, "--duckmut-json=.", *workers)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    assert "is a directory, not a file" in result.stderr.str()
    assert not (pytester.path / "ran").exists()


@pytest.mark.parametrize(
    ("options", "message"),
    [
        (["--duckmut", "--duckmut-record"], "do not go together"),
        (["--duckmut-only=v"], "--duckmut-only needs --duckmut"),
        (["--duckmut-record", "--duckmut-timeout=1"], "--duckmut-timeout needs --duckmut"),
        (["--duckmut-test-queries"], "--duckmut-test-queries needs --duckmut"),
        (["--duckmut-since="], "--duckmut-since needs --duckmut"),
        (["--duckmut-record", "--duckmut-accept"], "--duckmut-accept needs --duckmut"),
        (["--duckmut-fail-under=0"], "--duckmut-fail-under needs --duckmut"),
        (["--duckmut-with=text"], "--duckmut-with needs --duckmut or --duckmut-record"),
        (
            ["--duckmut", "--duckmut-with=ranking", "--duckmut-with=rank"],
            "no 'rank'; off by default are distinct_add, group_drop, ranking, frame_mode,"
            " null_as_value, query_order_reverse",
        ),
        (["--duckmut", "--duckmut-fail-under=101"], "invalid percentage value"),
        (["--duckmut", "--duckmut-timeout=0"], "invalid seconds value"),
    ],
)
def test_a_wrong_use_of_the_options_is_explained(pytester, options, message):
    result = pytester.runpytest_inprocess(*options)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    assert message in result.stderr.str()


OFF_CONFTEST = CONFTEST.replace(
    "    return con",
    """    con.execute("CREATE TABLE s (k INTEGER, n INTEGER, name VARCHAR)")
    con.execute("INSERT INTO s VALUES (1, 5, 'a'), (1, 5, 'b'), (2, 6, 'a')")
    con.execute(\'\'\'
        CREATE VIEW o AS SELECT k, rank() OVER (ORDER BY k) AS r,
            sum(n) OVER (ORDER BY k ROWS UNBOUNDED PRECEDING) AS total
        FROM s
        WHERE k = n - 4
          AND name = 'a'
        ORDER BY k
        LIMIT 5
    \'\'\')
    con.execute("CREATE VIEW g AS SELECT count(*) AS c FROM s GROUP BY k, n")
    return con""",
)
OFF_TEST = """
def test_o(con):
    assert con.execute("SELECT count(*) FROM o").fetchall() == [(2,)]
    assert len(con.execute("SELECT c FROM g").fetchall()) == 2
"""


def operators(found):
    return {m["operator"] for e in found.json["recorded"] for m in e["mutants"]}


@pytest.mark.parametrize("name", OFF_BY_DEFAULT)
def test_an_operator_that_is_off_can_be_turned_on(mutate, name):
    without = operators(mutate(OFF_TEST, conftest=OFF_CONFTEST))
    assert not without & {*OFF_BY_DEFAULT}
    found = mutate(OFF_TEST, f"--duckmut-with={name}", conftest=OFF_CONFTEST)
    assert operators(found) == without | {name}


def test_several_operators_can_be_turned_on(mutate):
    options = ["--duckmut-with=ranking", "--duckmut-with=null_as_value", "--duckmut-with=text"]
    found = mutate(OFF_TEST, *options, conftest=OFF_CONFTEST)
    assert operators(found) & {*OFF_BY_DEFAULT} == {"ranking", "null_as_value"}
    assert {"column_swap", "text", "order_reverse"} <= operators(found)  # on without the option
    lines = {m["change"]: m["line"] for m in found.entry(view="main.o")["mutants"]}
    assert (lines["n -> k"], lines["'a' -> 'a_duckmut'"]) == (4, 5)  # of the CREATE VIEW
    assert found.verdicts(view="main.o")["'a' -> 'a_duckmut'"] == "killed"


# --- the suite's own results ------------------------------------------------------------


def test_a_rerun_does_not_see_the_output_of_the_last_one(mutate):
    found = mutate("""
        def test_it(con, request):
            assert not request.node._report_sections
            print("something")
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
    """)
    assert found.left_out == {}
    assert_killed(found)


def test_reruns_stay_out_of_the_suites_own_results(mutate, pytester):
    found = mutate(
        """
        import unittest
        import warnings

        import duckdb
        import pytest

        @pytest.mark.filterwarnings("default")
        def test_warns(con, record_property, record_testsuite_property):
            warnings.warn("only once")
            record_testsuite_property("b", 2)
            record_property("a", 1)
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]

        class TestClass:
            def test_method(self, con):
                assert not hasattr(self, "used")
                self.used = True
                assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]

        class TestCase(unittest.TestCase):
            def setUp(self):
                self.con = duckdb.connect()

            def test_parts(self):
                rows = self.con.execute("SELECT x FROM range(3) r(x) WHERE x < 1").fetchall()
                with self.subTest("part"):
                    self.assertEqual(rows, [(0,)])
    """,
        "--junitxml=junit.xml",
        conftest=CONFTEST
        + """
def pytest_sessionfinish(session):
    print("properties:", [item.user_properties for item in session.items])
""",
        passed=3,
        warnings=2,  # the other is about record_property
    )
    assert found.json["counts"] == {"killed": 8, "survived": 1}  # range(3) as range(4)
    assert "properties: [[('a', 1)], [], []]" in found.result.stdout.str()
    assert found.left_out == {}
    pytester.runpytest_inprocess("--junitxml=plain.xml")
    with_, without = (
        [
            (case.tag, case.get("name"), case.get("tests"), case.get("failures"))
            for case in ElementTree.parse(pytester.path / name).getroot().iter()
        ]
        for name in ("junit.xml", "plain.xml")
    )
    assert with_ == without
