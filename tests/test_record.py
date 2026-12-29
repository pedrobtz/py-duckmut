"""Record mode, on small suites that pytest runs with the plugin."""

import importlib
import json
import subprocess
import sys
from pathlib import PurePosixPath, PureWindowsPath

import duckdb
import pytest

from pytest_duckmut.mutate import mutants
from pytest_duckmut.record import Passing, Recorded, Recorder, why_not

pytest_plugins = ["pytester"]

CONFTEST = """
import duckdb
import pytest

@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("CREATE TABLE t (x INTEGER, y INTEGER)")
    con.execute("INSERT INTO t VALUES (1, 10), (2, 20), (3, 30)")
    con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
    con.execute("CREATE VIEW w AS SELECT x FROM v WHERE x < 3")
    return con
"""
OUTSIDE = "run outside a test and its fixtures, such as on import or in a teardown"
IN_WRITE = (
    "a SELECT in a statement that writes, such as CREATE TABLE ... AS: this SQL was not checked"
)
METHODS = ("execute", "executemany", "sql", "query", "from_query", "table", "view", "read_csv")


def methods():
    found = [vars(duckdb.DuckDBPyConnection)[name] for name in METHODS]
    found += [vars(duckdb.DuckDBPyRelation)[name] for name in ("query", "filter", "project")]
    return [*found, *(vars(duckdb)[name] for name in (*METHODS, "filter"))]


class Report:
    def __init__(self, result, path):
        self.result = result
        found = json.loads(path.read_text("utf-8"))
        self.entries = found["recorded"]
        self.not_mutated = {(n["reason"], n["sql"]): n["count"] for n in found["not_mutated"]}

    def tests_of(self, **what):
        """The tests of the one entry with this `sql` or `view`."""
        ((key, value),) = what.items()
        (entry,) = [e for e in self.entries if e[key] == value]
        return [test.split("::", 1)[1] for test in entry["tests"]]

    @property
    def queries(self):
        return [e["sql"] for e in self.entries if e["view"] is None]

    @property
    def views(self):
        return {e["view"]: self.tests_of(view=e["view"]) for e in self.entries if e["view"]}


@pytest.fixture
def record(pytester):
    """Run a suite without the plugin's option and with it; both must pass alike."""

    def run(test_file, *options, conftest=CONFTEST, **outcomes):
        pytester.makeconftest(conftest)
        pytester.makepyfile(test_file)
        outcomes = outcomes or {"passed": test_file.count("def test_")}
        pytester.runpytest_inprocess(*options).assert_outcomes(**outcomes)
        before = methods()
        out = pytester.path / "out.json"
        result = pytester.runpytest_inprocess(
            "--duckmut-record", "--duckmut-json", str(out), *options
        )
        result.assert_outcomes(**outcomes)
        assert methods() == before
        return Report(result, out)

    return run


# --- off means off ----------------------------------------------------------------------


def test_without_the_option_nothing_is_imported_or_replaced(pytester):
    pytester.makepyfile("""
        import sys

        def test_nothing_is_imported():
            assert "pytest_duckmut.plugin" in sys.modules
            assert not {"duckdb", "pytest_duckmut.record"} & set(sys.modules)

        def test_the_methods_are_duckdbs_own():
            import duckdb
            assert "duckmut" not in repr(duckdb.DuckDBPyConnection.execute.__class__)
            assert not hasattr(duckdb.execute, "__wrapped__")
            assert not hasattr(duckdb.sql, "__wrapped__")
    """)
    pytester.runpytest_subprocess().assert_outcomes(passed=2)


@pytest.mark.parametrize(
    ("body", "outcome"),
    [
        ("pass", pytest.ExitCode.OK),
        ("con.execute('SELECT nope')", pytest.ExitCode.TESTS_FAILED),
        ("raise KeyboardInterrupt", pytest.ExitCode.INTERRUPTED),
        ("pytest.exit('stop', 3)", 3),
    ],
)
def test_the_originals_are_back_after_the_run(pytester, body, outcome):
    before = methods()
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(f"""
        import duckdb
        import pytest

        def test_it(con):
            assert duckdb.execute.__wrapped__ and duckdb.DuckDBPyConnection.sql.__wrapped__
            {body}
    """)
    result = pytester.runpytest_inprocess("--duckmut-record", no_reraise_ctrlc=True)
    assert result.ret == outcome
    result.stdout.no_fnmatch_line("*AssertionError*")
    assert all(a is b for a, b in zip(methods(), before, strict=True))


def test_the_originals_are_back_after_a_broken_conftest(pytester):
    before = methods()
    pytester.makeconftest("import duckdb\nassert not duckdb.execute.__wrapped__, 'replaced'")
    result = pytester.runpytest_inprocess("--duckmut-record")
    assert "AssertionError: replaced" in result.stderr.str()
    assert all(a is b for a, b in zip(methods(), before, strict=True))


def test_what_something_else_has_wrapped_since_stays():
    before, own = methods(), duckdb.sql
    recorder = Recorder(Passing(lambda: None))
    recorder.start()
    try:
        duckdb.sql = other = lambda query: None
        recorder.stop()
        assert duckdb.sql is other
    finally:
        duckdb.sql = own
    assert all(a is b for a, b in zip(methods(), before, strict=True))


# --- the option -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("options", "message"),
    [
        (["--duckmut-json", "x.json"], "--duckmut-json needs --duckmut or --duckmut-record"),
        (["--duckmut-record", "--duckmut-json", "no/x.json"], "no directory"),
        (["--duckmut-record", "--duckmut-json", "."], "is a directory, not a file"),
    ],
)
def test_a_wrong_use_of_the_options_is_explained(pytester, options, message):
    result = pytester.runpytest_inprocess(*options)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    assert message in result.stderr.str()


@pytest.mark.parametrize("version", ["1.5.6", "2.0.0"])
def test_an_older_duckdb_is_refused_by_name(pytester, monkeypatch, version):
    monkeypatch.setattr(duckdb, "__version__", version)
    pytester.makepyfile("def test_it(): pass")
    result = pytester.runpytest_inprocess("--duckmut-record")
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    result.stderr.fnmatch_lines(
        [f"*--duckmut-record needs DuckDB 2.0.1 or newer, this is {version}"]
    )
    pytester.runpytest_inprocess().assert_outcomes(passed=1)


# --- each way to run a query ------------------------------------------------------------


def test_each_way_to_run_a_query_is_recorded_once(record):
    found = record("""
        import duckdb
        import pytest
        from duckdb import connect, sql

        Q = "SELECT x FROM t WHERE x > 1 AND "

        @pytest.fixture(autouse=True)
        def default():
            duckdb.execute("CREATE OR REPLACE TABLE t AS SELECT unnest([1, 2, 3]) AS x")

        @pytest.mark.parametrize("name", ["execute", "sql", "query", "from_query"])
        def test_method(con, name):
            query = Q + f"'m' <> '{name}'"
            assert getattr(con, name)(query).fetchall() == [(2,), (3,)]

        @pytest.mark.parametrize("name", ["execute", "sql", "query", "from_query"])
        def test_function(con, name):
            query = Q + f"'f' <> '{name}'"
            assert getattr(duckdb, name)(query).fetchall() == [(2,), (3,)]
            query = Q + f"'c' <> '{name}'"
            assert getattr(duckdb, name)(query, connection=con).fetchall() == [(2,), (3,)]

        def test_by_keyword(con):
            assert con.execute(query=Q + "'k' <> ''").fetchall() == [(2,), (3,)]
            assert duckdb.sql(connection=con, query=Q + "'l' <> ''").fetchall() == [(2,), (3,)]

        def test_cursor(con):
            assert isinstance(con.cursor(), duckdb.DuckDBPyConnection)
            assert con.cursor().execute(Q + "'cursor' <> ''").fetchone() == (2,)

        def test_connect():
            with connect() as con:
                con.execute("CREATE TABLE t AS SELECT 5 AS x")
                assert con.execute(Q + "'connect' <> ''").fetchall() == [(5,)]

        def test_imported_name():
            assert sql(Q + "'imported' <> ''").fetchall() == [(2,), (3,)]

        def test_executemany(con):
            con.executemany("INSERT INTO t VALUES (?, 0)", [[7], [8]])
            con.executemany(Q + "x <> ?", [[2], [3]])
            assert con.fetchall() == [(2,), (7,), (8,)]
    """, passed=13)  # fmt: skip
    ways = [f"'{w}' <> '{n}'" for n in ("execute", "sql", "query", "from_query") for w in "mfc"]
    ways += ["'k' <> ''", "'l' <> ''", "'cursor' <> ''", "'connect' <> ''", "'imported' <> ''"]
    ways += ["x <> ?"]
    assert sorted(q.partition(" AND ")[2] for q in found.queries) == sorted(ways)
    assert all(len(e["tests"]) == 1 for e in found.entries)
    assert found.not_mutated["not a SELECT", "INSERT INTO t VALUES (?, 0)"] == 1
    assert found.not_mutated[IN_WRITE, "CREATE TABLE t AS SELECT 5 AS x"] == 1


def test_a_function_that_a_conftest_imports_is_seen(record):
    conftest = """
from duckdb import sql

def pytest_configure(config):
    config.ask = lambda: sql("SELECT 1 AS a WHERE 2 > 1").fetchall()
"""
    found = record(
        "def test_it(pytestconfig): assert pytestconfig.ask() == [(1,)]", conftest=conftest
    )
    assert found.queries == ["SELECT 1 AS a WHERE 2 > 1"]


def test_a_function_imported_before_the_run_still_works_but_is_not_seen(pytester):
    pytester.makepyfile(early="from duckdb import sql")
    pytester.syspathinsert()
    pytester.makepyfile("""
        from early import sql

        def test_it():
            assert sql("SELECT 1 AS a WHERE 2 > 1").fetchall() == [(1,)]
    """)
    result = pytester.runpytest_inprocess("-p", "early", "--duckmut-record")
    result.assert_outcomes(passed=1)
    result.stdout.fnmatch_lines(["0 queries and 0 views, read by 0 tests: 0 changes"])


def test_parameters_and_statement_objects(record):
    found = record("""
        def test_parameters(con):
            assert con.execute("SELECT x FROM t WHERE x > ?", [2]).fetchall() == [(3,)]
            assert con.sql("SELECT x FROM t WHERE x < $n", params={"n": 2}).fetchall() == [(1,)]

        def test_statement(con):
            (statement,) = con.extract_statements("SELECT x FROM v WHERE x = 2")
            assert con.execute(statement).fetchall() == [(2,)]

        def test_prepared(con):
            con.execute("PREPARE p AS SELECT x FROM t WHERE x > $1")
            assert con.execute("EXECUTE p(2)").fetchall() == [(3,)]
    """)
    assert found.tests_of(sql="SELECT x FROM t WHERE x > ?") == ["test_parameters"]
    assert found.tests_of(sql="SELECT x FROM t WHERE x < $n") == ["test_parameters"]
    assert found.tests_of(sql="SELECT x FROM v WHERE x = 2") == ["test_statement"]
    assert found.views == {"main.v": ["test_statement"]}
    assert found.not_mutated["not a SELECT", "PREPARE p AS SELECT x FROM t WHERE x > $1"] == 1
    assert found.not_mutated["not a SELECT", "EXECUTE p(2)"] == 1


def test_of_several_statements_the_last_is_recorded(record):
    found = record("""
        def test_rows_only(con):
            con.execute("INSERT INTO t VALUES (9, 9); SELECT 7; SELECT x FROM v WHERE x > 3")
            assert con.fetchall() == [(9,)]

        def test_a_view_made_on_the_way(con):
            con.execute(
                "CREATE OR REPLACE VIEW v AS SELECT 5 AS x; SELECT v.x FROM v, t WHERE t.x = 1"
            )
            assert con.fetchall() == [(5,)]
    """)
    assert found.tests_of(sql=" SELECT x FROM v WHERE x > 3") == ["test_rows_only"]
    assert found.tests_of(sql=" SELECT v.x FROM v, t WHERE t.x = 1") == [
        "test_a_view_made_on_the_way"
    ]
    assert found.views == {"main.v": ["test_rows_only"]}
    changed = "a view that the same string may have changed before reading it"
    assert [k for k in found.not_mutated if k[0] == changed] == [(changed, "v")]
    several = "a SELECT that is not the last statement of its string"
    assert found.not_mutated[several, " SELECT 7;"] == 1


# --- the caller's variables -------------------------------------------------------------

NUMPY = """
import duckdb
import pytest

@pytest.fixture
def con():
    return duckdb.connect()

@pytest.fixture
def rows(con):
    return lambda n: con.sql(f"SELECT {n} AS x")
"""


def test_a_query_reads_the_callers_variables_as_before(record):
    found = record("""
        import duckdb
        import pytest

        everywhere = None

        def test_local_global_and_enclosing(con, rows):
            global everywhere
            here, everywhere, outer = rows(1), rows(2), rows(3)
            assert con.execute("SELECT * FROM here, everywhere").fetchall() == [(1, 2)]
            assert con.sql("FROM here").fetchall() == [(1,)]
            assert duckdb.sql("FROM here", connection=con).fetchall() == [(1,)]

            def closure():
                assert outer
                return con.execute("FROM outer_").fetchall() if False else con.sql(
                    'FROM "outer"').fetchall()

            def not_mine():
                return con.execute("FROM here")

            assert closure() == [(3,)]
            with pytest.raises(duckdb.CatalogException):
                not_mine()

        def test_every_frame(con, rows):
            con.execute("SET python_scan_all_frames = true")
            # Names that the plugin's own code could well have.
            args = kwargs = original = caller = seen = result = name = re = rows(4)
            look = json = Counter = duckdb_ = self = item = rows(4)

            def deeper(query):
                return con.execute(query).fetchall()

            for table in ("args", "kwargs", "original", "caller", "seen", "result", "re",
                          "look", "json", "Counter"):
                assert deeper(f"FROM {table}") == [(4,)], table

        def test_no_setting_changes(con):
            con.execute("SELECT 1 AS a").fetchall()
            setting = "SELECT current_setting('python_scan_all_frames')"
            assert con.execute(setting).fetchone() == (False,)
    """, conftest=NUMPY)  # fmt: skip
    assert "SELECT * FROM here, everywhere" in found.queries
    assert found.not_mutated["raised an error", "FROM here"] == 1


# --- the test's connection --------------------------------------------------------------


def test_a_result_that_is_being_read_stays(record):
    found = record("""
        import duckdb
        import pytest

        def test_it(con):
            con.execute("SELECT x FROM t ORDER BY x")
            assert con.fetchone() == (1,)
            relation = con.sql("SELECT x + 1 FROM v")
            assert con.fetchone() == (2,)
            with pytest.raises(duckdb.ParserException):
                con.execute("SELEC 1")
            assert con.fetchone() == (3,)
            assert con.fetchone() is None
            assert relation.fetchall() == [(3,), (4,)]

        def test_one_after_the_other(con):
            con.execute("CREATE TEMP VIEW mine AS SELECT x FROM t WHERE x = 3")
            assert con.execute("SELECT x FROM t ORDER BY x").fetchone() == (1,)
            assert con.execute("SELECT x FROM mine").fetchone() == (3,)
            assert [c[0] for c in con.description] == ["x"]
    """)
    assert found.tests_of(sql="SELECT x FROM t ORDER BY x") == [
        "test_it",
        "test_one_after_the_other",
    ]
    assert found.views == {"temp.mine": ["test_one_after_the_other"]}
    (reason,) = [r for r, sql in found.not_mutated if sql == "SELECT x + 1 FROM v"]
    assert reason.startswith("could not be recorded: ResourceInUseException")


def test_transactions_are_left_alone(record):
    found = record("""
        import duckdb
        import pytest

        def test_uncommitted(con):
            con.begin()
            con.execute("CREATE VIEW fresh AS SELECT x FROM t WHERE x = 1")
            assert con.execute("SELECT x FROM fresh").fetchall() == [(1,)]
            con.rollback()
            with pytest.raises(duckdb.CatalogException):
                con.execute("SELECT x FROM fresh")

        def test_aborted(con):
            con.begin()
            with pytest.raises(duckdb.Error, match="oh no"):
                con.execute("SELECT error('oh no')").fetchall()
            with pytest.raises(duckdb.TransactionException, match="aborted"):
                con.execute("SELECT x FROM v")
            con.rollback()
            assert con.execute("SELECT x FROM v WHERE x = 3").fetchall() == [(3,)]

        def test_a_refused_statement_does_not_abort(con):
            con.begin()
            con.execute("INSERT INTO t VALUES (?, ?)", [4, 40])
            con.execute("UPDATE t SET y = (SELECT max(x) FROM v) WHERE x = ?", [4])
            assert con.execute("SELECT y FROM t WHERE x = 4").fetchall() == [(4,)]
            con.commit()

        def test_what_a_transaction_sees_is_not_fixed_too_early(con):
            con.begin()
            con.execute("SELECT 1 AS one").fetchall()
            con.cursor().execute("INSERT INTO t VALUES (5, 50)")
            assert con.execute("SELECT count(*) FROM t").fetchone() == (4,)
            con.rollback()
    """)
    assert found.views["main.fresh"] == ["test_uncommitted"]
    assert found.views["main.v"] == ["test_aborted"]
    assert found.not_mutated["raised an error", "SELECT x FROM v"] == 1


def test_a_read_only_database(record):
    found = record("""
        import duckdb

        def test_it(tmp_path):
            file = str(tmp_path / "a.db")
            with duckdb.connect(file) as con:
                con.execute("CREATE VIEW kept AS SELECT 1 AS x WHERE 2 > 1")
            with duckdb.connect(file, read_only=True) as con:
                assert con.execute("SELECT x FROM kept").fetchall() == [(1,)]
                assert con.cursor().execute("SELECT x + 1 FROM kept").fetchall() == [(2,)]
    """)
    assert found.views == {"main.kept": ["test_it"]}


def test_an_error_that_is_kept_does_not_keep_the_connection(record):
    record("""
        import duckdb
        import pytest

        def fail(file):
            duckdb.connect(file).execute("SELECT nope")

        def test_it(tmp_path):
            file = str(tmp_path / "a.db")
            with pytest.raises(duckdb.BinderException) as error:
                fail(file)
            assert [e.name for e in error.traceback][:2] == ["test_it", "fail"]
            # Refused while the first connection, with another configuration, is open.
            duckdb.connect(file, read_only=True).close()
    """)


# --- fixtures and views -----------------------------------------------------------------


def test_a_view_is_recorded_for_exactly_the_tests_that_read_it(record):
    found = record("""
        import duckdb
        import pytest

        @pytest.fixture
        def late(con):
            return con.execute("SELECT 'late' AS a FROM v").fetchall()

        def test_v(con):
            assert duckdb.sql("SELECT count(*) FROM v", connection=con).fetchall() == [(2,)]

        def test_through_w(con):
            assert con.execute("SELECT x FROM main.w").fetchall() == [(2,)]

        def test_neither(con):
            assert con.execute("WITH v AS (SELECT 5 AS x) SELECT x FROM v").fetchone() == (5,)
            con.execute("CREATE OR REPLACE TEMP VIEW unread AS SELECT x FROM w")

        def test_cte_over_the_view(con):
            assert con.execute("WITH w AS (SELECT * FROM w) SELECT x + 1 FROM w").fetchone() == (3,)

        def test_kept_in_a_table(con):
            con.execute("CREATE TABLE new AS SELECT x FROM v")

        def test_from_the_body(request, con):
            assert request.getfixturevalue("late")
            assert con.execute("SELECT x FROM t WHERE x = 1").fetchall() == [(1,)]
    """)
    assert found.views == {
        "main.v": [
            "test_v",
            "test_through_w",
            "test_cte_over_the_view",
            "test_kept_in_a_table",
            "test_from_the_body",  # in a fixture that it asks for
        ],
        "main.w": ["test_through_w", "test_cte_over_the_view"],
    }
    assert found.tests_of(sql="SELECT 'late' AS a FROM v") == ["test_from_the_body"]
    insert = "INSERT INTO t VALUES (1, 10), (2, 20), (3, 30)"
    assert found.not_mutated["not a SELECT", insert] == 6


def test_the_parts_of_a_unittest_test_but_not_its_tear_down(record):
    found = record("""
        import unittest
        import duckdb

        class Test(unittest.TestCase):
            def setUp(self):
                self.con = duckdb.connect()
                self.con.execute("SELECT 'up' AS a")
                self.addCleanup(self.con.execute, "SELECT 'clean' AS a")

            def tearDown(self):
                self.con.execute("SELECT 'down' AS a")

            def test_it(self):
                assert self.con.execute("SELECT 'body' AS a").fetchone() == ("body",)

        class TestAsync(unittest.IsolatedAsyncioTestCase):
            async def asyncSetUp(self):
                self.con = duckdb.connect()
                self.con.execute("SELECT 'async up' AS a")

            async def asyncTearDown(self):
                self.con.execute("SELECT 'async down' AS a")

            async def test_async(self):
                assert self.con.execute("SELECT 'async body' AS a").fetchone() == ("wrong",)
    """, passed=1, failed=1)  # fmt: skip
    tests = {"up": "Test::test_it", "body": "Test::test_it", "clean": None, "down": None}
    tests |= {f"async {where}": "TestAsync::test_async" for where in ("up", "body")}
    tests |= {"async down": None}
    for where, test in tests.items():
        sql = f"SELECT '{where}' AS a"
        if test:
            assert found.tests_of(sql=sql) == [test]
        else:
            assert found.not_mutated.pop((OUTSIDE, sql)) == 1
    assert len(found.queries) == 4 and not found.not_mutated


def test_a_name_means_the_view_that_duckdb_reads(record):
    found = record("""
        def rows(con, name):
            return con.execute(f"SELECT x FROM {name}").fetchall()

        def test_temporary(con):
            con.execute("CREATE TEMP VIEW v AS SELECT 'temp' AS x")
            assert rows(con, "v") == rows(con, "main.v") == [("temp",)]

        def test_schema(con):
            con.execute("CREATE SCHEMA s")
            con.execute("CREATE VIEW s.v AS SELECT 's' AS x")
            con.execute("CREATE VIEW s.over AS SELECT x FROM v")
            assert rows(con, "s.over") == [("s",)]
            con.execute("USE s")
            assert rows(con, "V") == [("s",)]

        def test_search_path(con):
            con.execute("CREATE SCHEMA p")
            con.execute("CREATE VIEW p.v AS SELECT 'p' AS x")
            con.execute("SET search_path = 'p,main'")
            assert rows(con, "v") == [("p",)]
            con.execute("CREATE VIEW p.single AS SELECT 'single' AS x")
            con.execute("SET search_path = 'main,p'")
            assert rows(con, "single") == [("single",)]

        def test_schema_of_another_database(con):
            con.execute("ATTACH ':memory:' AS far")
            con.execute("CREATE SCHEMA far.r")
            con.execute("USE far.r")
            con.execute("CREATE VIEW v AS SELECT 'far' AS x")
            assert rows(con, "far.v") == [("far",)]

        def test_other_database(con):
            con.execute("ATTACH ':memory:' AS other")
            con.execute("CREATE SCHEMA other.q")
            con.execute("CREATE VIEW other.q.v AS SELECT 'q' AS x")
            con.execute("CREATE VIEW other.q.u AS SELECT x FROM v")
            assert rows(con, "other.q.u") == [("q",)]

        def test_odd_names(con):
            con.execute('CREATE VIEW "a AS (b" ("c d", x) AS SELECT 1, 2 WHERE 3 > 2')
            assert rows(con, '"a AS (b"') == [(2,)]
    """)
    assert found.views == {
        "temp.v": ["test_temporary"],
        "s.v": ["test_schema"],
        "s.over": ["test_schema"],
        "p.v": ["test_search_path"],
        "p.single": ["test_search_path"],
        "r.v": ["test_schema_of_another_database"],
        "q.v": ["test_other_database"],
        "q.u": ["test_other_database"],
        "main.a AS (b": ["test_odd_names"],
    }
    (odd,) = [e for e in found.entries if e["view"] == "main.a AS (b"]
    assert odd["sql"] == "SELECT 1, 2 WHERE (3 > 2)"
    assert odd["mutants"]


# --- what is not mutated ----------------------------------------------------------------


def reason(sql):
    (statement,) = duckdb.extract_statements(sql)
    return why_not(statement.type.name, statement.query)


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE n AS SELECT 1",
        "CREATE OR REPLACE TEMP TABLE n AS (WITH a AS (SELECT 1) SELECT * FROM a)",
        "CREATE TABLE IF NOT EXISTS n AS -- VALUES (1)\nFROM t",
        "CREATE TABLE n AS TABLE t",
        "INSERT INTO t SELECT * FROM u",
        "INSERT INTO t BY NAME FROM u RETURNING x",
        "INSERT INTO t (x) TABLE u",
        "INSERT INTO t VALUES (1, (SELECT max(x) FROM u))",
        "WITH c AS (SELECT 1) INSERT INTO t SELECT * FROM c",
        "COPY (SELECT 1) TO 'f.csv'",
        "COPY (/* all */ FROM t) TO 'f.csv'",
        "UPDATE t SET x = (SELECT max(x) FROM u)",
        "DELETE FROM t WHERE x IN (SELECT x FROM u)",
        "MERGE INTO t USING (SELECT * FROM u) s ON t.x = s.x WHEN MATCHED THEN DELETE",
    ],
)
def test_a_select_in_a_statement_that_writes(sql):
    assert reason(sql) == IN_WRITE


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE n (x INTEGER, y VARCHAR DEFAULT 'AS SELECT')",
        'CREATE TABLE "select" ("from" TIMESTAMP WITH TIME ZONE, y INTEGER AS (1 + 1))',
        "CREATE TABLE n AS VALUES (1)",
        "CREATE VIEW n AS SELECT 1",
        "CREATE MACRO n() AS (SELECT 1)",
        "INSERT INTO t VALUES ('SELECT', 1) -- SELECT x FROM t",
        "INSERT INTO t /* SELECT */ (x) (VALUES (1))",
        "INSERT INTO t VALUES (substring('abc' FROM 2), extract(year FROM DATE '2024-01-01'))",
        "INSERT INTO t DEFAULT VALUES",
        "COPY t TO 'f.csv'",
        "COPY t FROM 'f.csv' WITH (HEADER)",
        "UPDATE t SET x = u.x FROM u WHERE u.y = t.y",
        "DELETE FROM t USING u WHERE t.x = u.x",
        "MERGE INTO t USING u ON t.x = u.x WHEN MATCHED THEN DELETE",
        "EXPLAIN SELECT 1",
        "DROP TABLE t",
    ],
)
def test_other_statements_are_not_a_select(sql):
    assert reason(sql) == "not a SELECT"


def test_a_select_in_a_statement_that_writes_has_its_own_line(record):
    found = record("""
        def test_it(con):
            con.execute("CREATE TABLE n AS SELECT x FROM t; INSERT INTO n SELECT x + 1 FROM t")
            con.execute("INSERT INTO n VALUES (5)")
    """)
    assert [sql for why, sql in found.not_mutated if why == IN_WRITE] == [
        "CREATE TABLE n AS SELECT x FROM t;",
        " INSERT INTO n SELECT x + 1 FROM t",
    ]
    lines = found.result.stdout.str().splitlines()
    assert f"     2  {IN_WRITE}" in lines
    assert "     5  not a SELECT" in lines


def test_each_reason_is_in_the_report(record):
    found = record("""
        import duckdb
        import pytest

        duckdb.sql("SELECT 'import' AS a")

        def test_it(con, tmp_path):
            con.execute("CREATE TABLE other (i INTEGER)")
            assert con.execute("PIVOT t ON x USING sum(y)").fetchall() == [(10, 20, 30)]
            assert con.table("t").filter("x > 2").fetchall() == [(3, 30)]
            assert con.view("w").fetchall() == [(2,)]
            assert duckdb.values(1).fetchall() == [(1,)]
            with pytest.raises(duckdb.BinderException):
                con.execute("SELECT nope FROM t")
            with pytest.raises(duckdb.InvalidInputException):
                con.execute(5)
    """)
    assert found.queries == []
    assert found.views == {"main.w": ["test_it"], "main.v": ["test_it"]}
    fixture = [k for k in found.not_mutated if k[0] == "not a SELECT" and "other" not in k[1]]
    assert [found.not_mutated.pop(k) for k in fixture] == [1] * 4
    assert found.not_mutated == {
        (OUTSIDE, "SELECT 'import' AS a"): 1,
        ("not a SELECT", "CREATE TABLE other (i INTEGER)"): 1,
        (
            "a SELECT that DuckDB does not serialise, such as a PIVOT without IN",
            "PIVOT t ON x USING sum(y)",
        ): 1,
        ("built with relation methods", "table('t')"): 1,
        ("built with relation methods", "view('w')"): 1,
        ("built with relation methods", "values(...)"): 1,
        ("raised an error", "SELECT nope FROM t"): 1,
        ("raised an error", "<class 'int'>"): 1,
    }
    found.result.stdout.fnmatch_lines(
        [
            "0 queries and 2 views, read by 1 tests: * changes",
            "  view main.w * changes * 1 tests",
            "Not mutated, by reason:",
            "*5  not a SELECT",
            "*3  built with relation methods",
            "*1  run outside a test and its fixtures, such as on import or in a teardown",
            "*1  a SELECT that DuckDB does not serialise, such as a PIVOT without IN",
        ]
    )


FROM_V = "SELECT * FROM v"


@pytest.mark.parametrize(
    ("sql", "names", "known"),
    [
        (FROM_V, {"v"}, True),
        (f"INSERT INTO n {FROM_V}", {"v"}, True),
        (f"INSERT INTO n (a) ({FROM_V})", {"v"}, True),
        (f'/* from */ CREATE TABLE "with" AS (({FROM_V}))', {"v"}, True),
        (f"INSERT INTO n ({FROM_V}) UNION ALL FROM u", {"u", "v"}, True),
        (f"WITH s AS ({FROM_V}) INSERT INTO n SELECT * FROM s, u", {"u", "v"}, True),
        (f"WITH s AS ({FROM_V}) DELETE FROM u WHERE a IN (FROM s)", {"u", "v"}, True),
        ("COPY u FROM 'from v.csv'", {"from v.csv"}, True),
        ("INSERT INTO n VALUES (' from v', $$ from v $$, E'\\' from v')", set(), False),
        (f"WITH s AS ({FROM_V}) INSERT INTO n WITH r AS (FROM s) FROM r", set(), False),
        (f"UPDATE n SET a = ({FROM_V}) FROM u", {"u"}, False),
        ("UPDATE n SET a = (TABLE v) FROM u", {"u"}, False),
        ("WITH s AS (PIVOT v ON a) SELECT * FROM u", {"u"}, False),
        ("MERGE INTO n USING v ON n.a = v.a WHEN MATCHED THEN DELETE", set(), False),
        ("CREATE VIEW w AS FROM v", set(), True),
    ],
)
def test_what_a_statement_reads_is_known_or_said_not_to_be(sql, names, known):
    recorder = Recorder(Passing(lambda: None))
    recorder.connection.extract_statements(sql)  # or it would be no statement at all
    found = recorder.reads(sql)
    assert ({name for (name,) in found.names}, found.known) == (names, known)


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO n VALUES " + ", ".join(["(1, 'a gift from Ana with love')"] * 300),
        "INSERT INTO n VALUES " + ", ".join(["((SELECT 1), 'a')"] * 300),
        "INSERT INTO n " + " UNION ALL ".join(["SELECT 1"] * 300) + " RETURNING *",
    ],
    ids=["text", "subqueries", "union"],
)
def test_a_long_statement_is_parsed_a_few_times_only(sql):
    recorder = Recorder(Passing(lambda: None))
    execute, calls = recorder.own.execute, []
    recorder.own.execute = lambda *given: calls.append(given) or execute(*given)
    assert not recorder.reads(sql).known
    assert len(calls) <= 11


def test_a_pivot_with_its_values_is_changed(record):
    query = "PIVOT t ON x IN (1, 2) USING sum(y)"
    found = record(
        f"""
        def test_it(con):
            assert con.execute("{query}").fetchall() == [(10, 20)]
    """
    )
    assert found.queries == [query]
    assert "sum() -> avg()" in {m["change"] for m in found.entries[0]["mutants"]}


def test_a_failure_to_record_does_not_reach_the_test(pytester, monkeypatch):
    # pytester drops modules after a run, so this one is not to be had by `from ... import`.
    record = importlib.import_module("pytest_duckmut.record")

    def broken(*args, **kwargs):
        raise RuntimeError("a bug")

    def without_a_word(*args):
        raise RuntimeError

    monkeypatch.setattr(record, "Catalog", without_a_word)
    monkeypatch.setattr(record, "mutants", broken)
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile("""
        def test_it(con):
            assert con.execute("SELECT x FROM w").fetchall() == [(2,)]
            assert con.execute("SELECT 5 AS a").fetchall() == [(5,)]
    """)
    result = pytester.runpytest_inprocess("--duckmut-record")
    result.assert_outcomes(passed=1)
    lines = [f"*1  could not be recorded: RuntimeError: {why}" for why in ("", "a bug")]
    result.stdout.fnmatch_lines(lines)


# --- the mutants ------------------------------------------------------------------------


def test_the_mutants_are_those_of_the_query_and_its_schema(record):
    declared = CONFTEST.replace("x INTEGER", "x INTEGER PRIMARY KEY")
    query = "SELECT sum(y) OVER (PARTITION BY x, y) AS s FROM t ORDER BY s"
    suite = f"""
        def test_it(con):
            assert con.execute("{query}").fetchall() == [(10,), (20,), (30,)]
    """
    names = []
    for conftest in (CONFTEST, declared):
        (entry,) = record(suite, conftest=conftest).entries
        names.append([m["name"] for m in entry["mutants"]])
        with duckdb.connect() as con:
            con.execute(conftest.split('execute("')[1].split('")')[0])
            assert names[-1] == [m.name for m in mutants(con, query)]
    assert len(names[0]) == len(names[1]) + 1  # the key rules one out


def test_one_query_in_two_layouts_is_one_entry(record):
    found = record("""
        def test_one(con):
            con.execute("SELECT x FROM t WHERE x > 1")

        def test_two(con):
            con.execute("select x\\nfrom t where x > 1 -- the same")
    """)
    assert found.tests_of(sql="SELECT x FROM t WHERE x > 1") == ["test_one", "test_two"]


def test_a_title_has_no_comments():
    sql = "-- Totals.\n/* of\nall */ SELECT '--a', \"/*b*/\", $$--c$$ -- end\nFROM t --"
    assert Recorded(None, sql, sql).title == "SELECT '--a', \"/*b*/\", $$--c$$ FROM t"


def test_names_are_the_same_in_two_processes(pytester):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile("""
        def test_it(con):
            con.execute("CREATE VIEW e AS SELECT * EXCLUDE (y, x), x + 1 AS z FROM t WHERE y > 1")
            assert con.execute("SELECT z FROM e, w WHERE z >= 3").fetchall() == [(3,), (4,)]
    """)
    runs = []
    for seed in ("1", "2"):
        out = pytester.path / f"{seed}.json"
        command = [sys.executable, "-m", "pytest", "--duckmut-record", "--duckmut-json", str(out)]
        pytester._monkeypatch.setenv("PYTHONHASHSEED", seed)
        subprocess.run(command, cwd=pytester.path, check=True, capture_output=True)
        runs.append(json.loads(out.read_text("utf-8")))
    assert runs[0] == runs[1]
    assert {e["view"] for e in runs[0]["recorded"]} == {None, "main.e", "main.v", "main.w"}
    assert sum(len(e["mutants"]) for e in runs[0]["recorded"]) > 8


@pytest.mark.parametrize("folder", ["C:\\Temp\\pytest-1", "/tmp/pytest-1"])
def test_a_temporary_folder_is_found_however_it_is_written(folder):
    path = (PureWindowsPath if ":" in folder else PurePosixPath)(folder)
    passing = Passing(lambda: path)
    for written in {str(path), path.as_posix(), repr(str(path))[1:-1]}:
        for slash in {"/", "\\", "\\\\"} if ":" in folder else {"/"}:
            sql = f"FROM '{written}{slash}test_it0{slash}a.csv'"
            assert passing.without(sql) == f"FROM '<0>{slash}a.csv'"
