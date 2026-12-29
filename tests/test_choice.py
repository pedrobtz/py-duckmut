"""Which queries a run leaves out because they are written only in the tests."""

import json
import re
import sys
import time
import unittest
from types import SimpleNamespace

import pytest

from pytest_duckmut.texts import Pattern, find_those_of_tests, is_value, one_space
from pytest_duckmut.writers import Writers
from tests.test_mutate import JUDGE, OF_V, Found

pytest_plugins = ["pytester"]

WORKERS = pytest.mark.parametrize("workers", [(), ("-n2",)], ids=["", "xdist"])

# --- in a run ---------------------------------------------------------------------------

LITERAL = "SELECT x FROM v WHERE x = 2"
F_STRING = "SELECT x, y FROM t WHERE y = 20 AND x = 2"
HELPED = "SELECT y FROM t WHERE x < 2"
IN_CONFTEST = "SELECT y FROM t WHERE x = 3"
FIXTURE = "SELECT y, x FROM t WHERE y = 10"
CONFTEST_FIXTURE = "SELECT y, x FROM t WHERE y >= 30"
OF_TESTS = {LITERAL, F_STRING, HELPED, FIXTURE, CONFTEST_FIXTURE}
IN_APP = "SELECT x FROM t WHERE x > 2"
IN_FILE = "SELECT y FROM t WHERE y > 20"
BUILT = "SELECT x FROM t WHERE x <= 1"
APP_FIXTURE = "SELECT x FROM t WHERE x BETWEEN 2 AND 3"
FILE_FIXTURE = "SELECT y FROM t WHERE x IN (1, 2)"
# The text that a fixture gives to a test is not followed, so in doubt it is judged.
OF_PROJECT = {IN_APP, IN_FILE, BUILT, APP_FIXTURE, FILE_FIXTURE, IN_CONFTEST}

FILES = {
    "conftest.py": f"""
import duckdb
import pytest

@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("CREATE TABLE t (x INTEGER, y SMALLINT)")
    con.execute("INSERT INTO t VALUES (1, 10), (2, 20), (3, 30)")
    con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
    return con

@pytest.fixture
def last():
    return "{IN_CONFTEST}"

@pytest.fixture(scope="module")
def shared():
    con = duckdb.connect()
    con.execute("CREATE TABLE t AS SELECT 3 AS x, 30 AS y")
    return con.execute("{CONFTEST_FIXTURE}").fetchall()
""",
    "app.py": f"""
QUERY = "{IN_APP}"

def built(con, *conditions):
    return con.execute("SELECT x FROM t WHERE " + " AND ".join(conditions)).fetchall()

def ran(con):
    return con.execute("{APP_FIXTURE}").fetchall()
""",
    "sql/fixture.sql": FILE_FIXTURE,
    "sql/file.sql": f"-- What the project reads\n{IN_FILE};\n",
}
CHECKS = f"""
import pytest

def rows(con, sql):
    return con.execute(sql).fetchall()

def test_literal(con):
    assert rows(con, "{LITERAL}") == [(2,)]

def test_f_string(con):
    day = 20
    assert con.execute(f"SELECT x, y FROM t WHERE y = {{day}} AND x = 2").fetchall() == [(2, 20)]

def test_helper(con):
    assert rows(con, '''
        SELECT y
        FROM t WHERE x < 2
    ''') == [(10,)]

@pytest.fixture
def ready(con):
    return con.execute("{FIXTURE}").fetchall()

def test_fixtures(ready, shared):
    assert ready == [(10, 1)] and shared == [(30, 3)]

def test_conftest(con, last):
    assert rows(con, last) == [(30,)]
"""
PROJECT = f"""
from pathlib import Path
import app
import pytest

@pytest.fixture
def made(con):
    return app.ran(con), con.execute(Path("sql/fixture.sql").read_text()).fetchall()

def test_made(made):
    assert made == ([(2,), (3,)], [(10,), (20,)])

def test_app(con):
    assert con.execute(app.QUERY).fetchall() == [(3,)]
    assert con.execute("{IN_APP}").fetchall() == [(3,)]

def test_file(con):
    assert con.execute(Path("sql/file.sql").read_text()).fetchall() == [(30,)]
    assert con.execute("{IN_FILE}").fetchall() == [(30,)]

def test_built(con):
    assert app.built(con, "x <= 1") == [(1,)]
"""


@pytest.fixture
def suite(pytester, monkeypatch):
    pytester.makeini("[pytest]")
    pytester.syspathinsert()

    def write(name, text):
        path = pytester.path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    for name, text in FILES.items():
        write(name, text)

    def run(tests, *options, judge=("--duckmut",)):
        for name, text in tests.items():
            write(name, text)
        out = pytester.path / "out.json"
        workers = any(option.startswith("-n") for option in options)
        run = pytester.runpytest_subprocess if workers else pytester.runpytest_inprocess
        result = run(*judge, f"--duckmut-json={out}", *options)
        found = Found(result, out)
        found.passed = result.parseoutcomes().get("passed")
        return found

    run.write = write
    return run


BOTH = {"test_checks.py": CHECKS, "test_project.py": PROJECT}


def judged(found):
    entries = [e for e in found.json["recorded"] if any("verdict" in m for m in e["mutants"])]
    return {entry["view"] or statement(entry["sql"]) for entry in entries}


def statement(sql):
    return one_space(re.sub("--.*", "", sql))


@WORKERS
def test_queries_written_in_tests_are_left_out_and_counted(suite, workers):
    found = suite(BOTH, *workers)
    assert found.passed == 9
    assert judged(found) == OF_PROJECT | {"main.v"}
    marked = {statement(e["sql"]) for e in found.json["recorded"] if e["in_tests"]}
    assert marked == OF_TESTS
    line = "Queries left out because they are written in the tests: 5 (--duckmut-test-queries"
    assert found.text.count(line) == 1

    everything = suite(BOTH, "--duckmut-test-queries", *workers)
    assert judged(everything) == OF_PROJECT | OF_TESTS | {"main.v"}
    assert "Queries left out" not in everything.text
    for one, other in zip(found.json["recorded"], everything.json["recorded"], strict=True):
        if not one["in_tests"]:
            assert one == other  # the same verdicts


@WORKERS
def test_a_suite_with_nothing_else_says_why_nothing_was_judged(suite, workers):
    checks = {
        "test_checks.py": CHECKS.replace(LITERAL, "SELECT 2 FROM t WHERE x = 2").replace(
            "rows(con, last)", "[(30,)]"
        )
    }
    found = suite(checks, "--duckmut-fail-under=0", *workers)
    assert "Nothing was judged, because each query that duckmut can change here is" in found.text
    assert "Queries left out because they are written in the tests: 5 (--duckm" in found.text
    assert "--duckmut-only" not in found.text and "Score" not in found.text
    assert found.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "FAILED: no score for --duckmut-fail-under=0: no change was judged" in found.text
    assert suite(checks, *workers).result.ret == pytest.ExitCode.OK


def test_what_is_asked_for_by_name_is_judged(suite):
    listed = suite(BOTH, "--duckmut-only=nope").json["recorded"]
    names = {statement(e["sql"]): e["mutants"][0]["name"] for e in listed}
    one = suite(BOTH, f"--duckmut-only={names[LITERAL]}")
    assert judged(one) == {LITERAL} and sum(one.json["counts"].values()) == 1
    assert "Queries left out" not in one.text
    assert judged(suite(BOTH, "--duckmut-only=y = 20 and")) == {F_STRING}


def test_a_view_is_judged_also_if_a_test_creates_it(suite):
    test = """
def test_view(con):
    con.execute("CREATE VIEW made AS SELECT y FROM t WHERE x > 1")
    assert con.execute("SELECT y FROM made WHERE y < 30").fetchall() == [(20,)]
"""
    found = suite({"test_view.py": test})
    assert judged(found) == {"main.made"}
    assert found.verdicts(view="main.made").keys() == OF_V.keys()


def test_recording_says_which_are_left_out(suite):
    found = suite(BOTH, judge=("--duckmut-record",))
    marked = {statement(e["sql"]) for e in found.json["recorded"] if e["in_tests"]}
    assert marked == OF_TESTS
    assert "--duckmut leaves out 5 of these queries, because" in found.result.stdout.str()


@WORKERS
def test_accepted_changes_of_such_a_query(suite, workers):
    """They are not run, not counted twice, and not out of date."""
    weak = {**BOTH, "test_checks.py": CHECKS.replace("== [(2,)]", "is not None")}
    suite(weak, "--duckmut-accept", *workers, judge=JUDGE)
    found = suite(weak, *workers)
    left_out = [m for e in found.json["recorded"] if e["in_tests"] for m in e["mutants"]]
    assert len(left_out) > 8 and not any("verdict" in m for m in left_out)
    assert found.json["counts"]["accepted"] and found.json["out_of_date"] == []
    everything = suite(weak, *workers, judge=JUDGE)
    assert everything.json["counts"]["accepted"] > found.json["counts"]["accepted"]


def test_a_doctest_does_not_make_a_file_of_the_project_a_test_file(suite):
    suite.write("app.py", '"""\n>>> 1 + 1\n2\n"""\n' + FILES["app.py"])
    found = suite(BOTH, "--doctest-modules")
    assert found.passed == 10
    assert IN_APP in judged(found)


# --- where a text is written ------------------------------------------------------------

Q = "SELECT n FROM mart WHERE day = '2026-01-02' ORDER BY n"


class App:
    """The project, which makes the query from pieces."""

    WHERE = "day = '2026-01-02'"

    def build(self):
        return " ".join(["SELECT n FROM mart", f"WHERE {self.WHERE}", "ORDER BY n"])


class Rows(list):
    fetchall = list.copy


@pytest.fixture
def written(tmp_path):
    """Whether a query is left out that this test file runs, with these other files."""

    def find(test, others=(), text=Q):
        source = test if isinstance(test, bytes) else test.encode()
        for name, content in {"test_it.py": source, **dict(others)}.items():
            path = tmp_path / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        file, ran = str(tmp_path / "test_it.py"), []
        writers = Writers({file})

        def run(sql):
            ran.append(sql)
            texts = [each for each in sql.split(";") if one_space(each) == text]
            writers.note(sql, "run", texts, sys._getframe(1))
            return Rows([1])

        known = {"DAY": "2026-01-02", "D": "2026-01-02", "c": "n", "none": "", "app": App()}
        exec(compile(source, file, "exec"), {"run": run, "unittest": unittest, **known})
        texts = [each for sql in ran for each in sql.split(";") if one_space(each) == text]
        assert texts  # or this tests nothing
        entry = SimpleNamespace(view=None, file=None, mutants=[1], texts=texts, in_tests=False)
        recorder = SimpleNamespace(recorded={1: entry}, test_files={file}, writers=writers)
        find_those_of_tests(recorder, tmp_path)
        return entry.in_tests

    return find


LITERAL_Q = f'run("{Q}")'
HELPER = "def rows(con, sql):\n    return run(sql)\n"
LEFT_OUT = {
    "a literal": LITERAL_Q,
    "another layout": 'run("""\n  SELECT n\n  FROM mart\n  WHERE day = \'2026-01-02\' ORDER BY n;\n""")',
    "in two parts": 'run("SELECT n FROM mart "\n"WHERE day = \'2026-01-02\' ORDER BY n")',
    "with + of texts": 'run("SELECT n FROM mart " + "WHERE day = \'2026-01-02\' ORDER BY n")',
    "one of several statements": f'run("CREATE TABLE a (b INT); {Q}; SELECT 1")',
    "an f-string": "run(f\"SELECT n FROM mart WHERE day = '{DAY}' ORDER BY n\")",
    "a gap for a name": "run(f\"SELECT {c} FROM mart WHERE day = '2026-01-02' ORDER BY {c}\")",
    "an empty gap": f'run(f"SELECT {{none}} {Q[7:]} {{none}}")',
    "a condition of the test": "W = \"day = '2026-01-02'\"\nrun(f'SELECT n FROM mart WHERE {W} ORDER BY n')",
    "an f-string in an f-string": "W = f\"day = '{D}'\"\nrun(f'SELECT n FROM mart WHERE {W} ORDER BY n')",
    "in latin-1": f'# -*- coding: latin-1 -*-\n# caf\xe9\nrun("{Q}")'.encode("latin-1"),
    "the result has a name": f'rows = run("{Q}").fetchall()\nassert rows == [1]',
    "the result is compared": f'assert run("{Q}") == [1]',
    "a name": f'def test():\n    sql = "{Q}"\n    run(sql)\ntest()',
    "a name of the file": f'SQL = "{Q}"\ndef test():\n    run(SQL)\ntest()',
    "one of two": f'def test(a):\n    sql = "{Q}" if a else "SELECT 1"\n    run(sql)\ntest(1)',
    "each of a list": f'for sql in ["SELECT 1", "{Q}"]:\n    run(sql)',
    "in a comprehension": f'def test():\n    return [run(q) for q in ("{Q}",)]\ntest()',
    "through a helper": f'{HELPER}rows(1, "{Q}")',
    "through a helper, by name": f'{HELPER}rows(sql="{Q}", con=1)',
    "through a helper that loops": f'def rows(sql):\n    return [run(sql) for _ in range(2)]\nrows("{Q}")',
    "through two helpers": f'{HELPER}def one(sql):\n    return rows(1, sql)[0]\none("{Q}")',
    "through a method": f'class T:\n    def rows(self, sql): return run(sql)\n    def test(self): self.rows("{Q}")\nT().test()',
    "a helper's f-string": "def rows(what):\n    run(f\"SELECT {what} FROM mart WHERE day = '2026-01-02' ORDER BY n\")\nrows('n')",
    "with dedent": f'from textwrap import dedent\nrun(dedent("""\n    {Q}\n""").strip())',
    "parametrize": f'import pytest\n@pytest.mark.parametrize("a, sql", [(1, "SELECT 1"), pytest.param(2, "{Q}")])\n'
    f'def test(a, sql):\n    run(sql)\ntest(2, "".join("{Q}"))',
}
BUILDS = "run(app.build())"
JUDGED = {
    "unknown": BUILDS,
    "a part of it": f'order = "ORDER BY n"\nrun("{Q[:-10]}" + order)',
    "with +": 'run("SELECT n FROM mart WHERE day = \'" + DAY + "\' ORDER BY n")',
    "with %": "run(\"SELECT n FROM mart WHERE day = '%s' ORDER BY n\" % DAY)",
    "with format": "run(\"SELECT n FROM mart WHERE day = '{}' ORDER BY n\".format(DAY))",
    "with join": 'run(" ".join(["SELECT n FROM mart WHERE", app.WHERE, "ORDER BY n"]))',
    "only a gap": 'run(f"{app.build()}")',
    "only SELECT": "x = app.build()[7:]\nrun(f'SELECT {x}')",
    "a condition of the project": 'run(f"SELECT n FROM mart WHERE {app.WHERE} ORDER BY n")',
    "what the project should build": f'assert app.build() == "{Q}"\n{BUILDS}',
    "the same with a name": f'wanted = "{Q}"\nassert app.build() == wanted\n{BUILDS}',
    "assertEqual": f'unittest.TestCase().assertEqual(app.build(), "{Q}")\n{BUILDS}',
    "assertEqual, then run": f'sql = app.build()\nunittest.TestCase().assertEqual(sql, "{Q}")\nrun(sql)',
    "a mock": f'from unittest.mock import Mock\nm = Mock()\nm(app.build())\nm.assert_called_once_with("{Q}")\n{BUILDS}',
    "parametrize": f'import pytest\n@pytest.mark.parametrize("wanted", ["{Q}"])\ndef test(wanted):\n'
    f'    sql = app.build()\n    assert sql == wanted\n    run(sql)\ntest("{Q}")',
    "parametrize with the project's": f'import pytest\n@pytest.mark.parametrize("sql", ["{Q}", app.build()])\n'
    "def test(sql):\n    run(sql)\ntest(app.build())",
    "a helper that compares": f'def check(sql, wanted):\n    assert sql == wanted\n    run(sql)\ncheck(app.build(), "{Q}")',
    "on one line": f'assert run(app.build()) == run("{Q}")\n{BUILDS}',
    "a name with two values": f'sql = "{Q}"\nassert app.build() == sql\nsql = app.build()\nrun(sql)',
    "a name that a function sets": f'SQL = "{Q}"\ndef set():\n    global SQL\n    SQL = app.build()\ndef test():\n    run(SQL)\nset()\ntest()',
    "an argument that is replaced": f'def rows(sql):\n    sql = app.build()\n    run(sql)\nrows("{Q}")',
    "all arguments at once": f'{HELPER}rows(*(1, "{Q}"))',
    "all arguments at once, and one more": f'def rows(con, sql, wanted):\n    run(sql)\nrows(*(1, app.build()), "{Q}")',
    "a generator that another call runs": f'def rows(con, sql):\n    yield run(sql)\ngot = rows(1, app.build())\nnext(got, "{Q}")',
    "both": f'run("{Q}")\n{BUILDS}',
}


@pytest.mark.parametrize("test", LEFT_OUT.values(), ids=LEFT_OUT.keys())
def test_what_a_test_file_has_is_left_out(written, test):
    assert written(test)
    assert not written(test, {"app.py": LITERAL_Q})


@pytest.mark.parametrize("test", JUDGED.values(), ids=JUDGED.keys())
def test_what_is_not_known_to_be_of_the_tests_is_judged(written, test):
    assert not written(test)


def test_code_of_the_project_that_runs_a_text_of_the_tests(written, tmp_path):
    """Then it is not known whose the query is."""
    db, code = {}, "def ran(run, sql):\n    return run(sql)"
    (tmp_path / "db.py").write_text(code)
    exec(compile(code, str(tmp_path / "db.py"), "exec"), db)
    App.ran = staticmethod(db["ran"])
    try:
        assert not written(f'app.ran(run, "{Q}")')
    finally:
        del App.ran


OTHERS = {
    "app.py": LITERAL_Q,
    "test_not_collected.py": LITERAL_Q,
    "pkg/deep/SQL.PY": LITERAL_Q,
    "f_string.py": "run(f\"SELECT n FROM mart WHERE day = '{day}' ORDER BY n\")",
    "weak.py": 'run(f"SELECT {columns} FROM {table}")',
    "plus.py": 'run("SELECT n FROM mart WHERE " + where)',
    "percent.py": "SQL = \"SELECT n FROM mart WHERE day = '%(day)s' ORDER BY n\"",
    "format.py": "SQL = \"SELECT {} FROM mart WHERE day = '{}' ORDER BY n\"",
    "broken.py": "def (:\n    'SELECT n FROM mart '\n    \"\\nWHERE day = '2026-01-02' ORDER BY n\"",
    "null.py": LITERAL_Q + "\0",
    "latin.py": f'# -*- coding: latin-1 -*-\n# caf\xe9\nrun("{Q}")'.encode("latin-1"),
    "q.sql": Q,
    "Q.SQL": f"\ufeff{Q};\n",
    "several.sql": f"SELECT 1;\n{Q}\n;SELECT 2",
    "comments.sql": f"-- it's one\n{Q.replace('FROM', '/* ; */ FROM')} -- end",
    "utf16.sql": Q.encode("utf-16"),
    "latin.sql": f"-- caf\xe9\n{Q}".encode("latin-1"),
    "template.sql": "SELECT n FROM {{ ref('mart') }} WHERE day = '{{ day }}' ORDER BY n",
}


@pytest.mark.parametrize("name", OTHERS)
def test_what_another_file_has_too_is_judged(written, name):
    assert not written(LITERAL_Q, {name: OTHERS[name]})


def test_files_that_have_nothing_to_do_with_it(written):
    others = {
        "app.py": f'print(f"{{x}} {{y}}")\nrun("{Q} LIMIT 1")\nrun(f"SELECT m FROM {{x}} WHERE 1")',
        "log.py": 'log(f"Could not select {x} from {y}")\nlog(f"{count} rows from {path}")',
        "conftest.py": LITERAL_Q,
        "broken.py": "def (: SELECT",
        "q.sql": f"CREATE VIEW v AS {Q}",
        "venv/lib/app.py": LITERAL_Q,
        ".hidden/app.py": LITERAL_Q,
        "data.sql": b"\xff\xfe\x00",
        "env/pyvenv.cfg": "",
        "env/app.py": LITERAL_Q,
    }
    assert written(LITERAL_Q, others)


def test_a_condition_that_the_project_has_too_is_judged(written):
    test = LEFT_OUT["a condition of the test"]
    assert written(test, {"app.py": "W = 'day'"})
    assert not written(test, {"app.py": "W = \"day = '2026-01-02'\""})


def test_all_texts_of_a_query_must_be_of_the_tests(tmp_path):
    writers = Writers(set())
    writers.made_of = {Q: {Q}, Q.lower(): None}
    entry = SimpleNamespace(view=None, file=None, mutants=[1], texts=[Q, Q.lower()], in_tests=False)
    recorder = SimpleNamespace(recorded={1: entry}, test_files=set(), writers=writers)
    find_those_of_tests(recorder, tmp_path)
    assert not entry.in_tests


def test_what_workers_saw_is_joined():
    writers = Writers(set())
    writers.add({"a": {"a"}, "b": {"b"}})
    writers.add({"a": {"a", "gap"}, "b": None})
    writers.add({"b": {"b"}})
    assert writers.made_of == {"a": {"a", "gap"}, "b": None}


@pytest.mark.parametrize(
    ("parts", "text", "gaps"),
    [
        (("a ", None, " b"), "a x y b", ["x y"]),
        (("a ", None, " b"), "a b", [""]),
        (("a", None, "a"), "a", None),  # not the same letter twice
        (("a ", None, " b ", None), "a b", ["", ""]),
        ((None, " b"), "a b", ["a"]),
        ((None, "b", None), "abcb", ["a", "cb"]),
        (("a ", None, " b"), "ab", None),
        (("a ", None, " b"), "xa b", None),
    ],
)
def test_the_gaps_of_a_pattern(parts, text, gaps):
    assert Pattern(parts).gaps(text) == gaps


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", True), ("a, b", True), ("'a' , 'it''s where'", True), ("(1, 2)", True), ("*", True),
        ("-1.5", True), ('main."a b".c', True), ("NULL, true", True), ("('a', 1), ('b', 2)", True),
        ("price - discount", False), ("a-1", False), ("2026-01-02", False), ("a / b", False),
        ("count(x)", False), ("a > 1", False), (">=", False), ("a where b", False), ("DESC", False), ("a DESC", False),
        ("x + 1", False), ("(select a)", False), ("a::INT", False), ("days[1]", False), ("a b", False),
    ],
)  # fmt: skip
def test_what_is_a_plain_value(text, expected):
    assert is_value(text) == expected


def test_it_takes_no_long_time(written):
    """Texts that make a regular expression with a gap for each `.*` try for ever."""
    many = "a " * 3000
    hard = f'run(f"SELECT {{x}} {"{x} a " * 40} b {{x}} c")'
    others = {
        "hard.sql": f"SELECT {'/* ' * 50_000} {'{' * 50_000} {'$a' * 50_000}",
        "quotes.sql": f"{'-- it is' * 50_000}\n{chr(39) * 99_999}",
        "deep.py": "x = 'select'" + " + 'a'" * 900,
        "large.sql": "INSERT INTO t VALUES (1, 'select');\n" * 100_000,
        "many.py": "\n".join(hard.replace("SELECT", f"SELECT {i}") for i in range(200)),
    }
    start = time.monotonic()
    assert written(f'run("SELECT {many}c")', others, text=f"SELECT {many}c")
    assert (
        Pattern(("SELECT ", *([None, " a "] * 40), "b ", None, " c")).gaps(f"SELECT {many}c")
        is None
    )
    assert time.monotonic() - start < 20  # it takes about one


def test_a_very_large_python_file_is_not_parsed(written, monkeypatch):
    assert written(LITERAL_Q, {"app.py": f"# {Q}"})  # which is no text of the code
    monkeypatch.setattr("pytest_duckmut.texts.MOST", 100)
    large = "#" * 100 + "\n"
    assert not written(LITERAL_Q, {"app.py": large + LITERAL_Q})
    assert not written(LITERAL_Q, {"app.py": f"{large}# {Q}"})  # it may be one, unless parsed
    assert written(LITERAL_Q, {"app.py": large + "SELECT"})


def test_the_json_is_the_same_with_workers(suite):
    alone, shared = (suite(BOTH, *workers).json for workers in ((), ("-n2",)))
    for each in (alone, shared):
        each["not_mutated"].sort(key=json.dumps)
    assert alone == shared
