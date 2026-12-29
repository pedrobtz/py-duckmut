"""`pytest --duckmut` with pytest-xdist: the same as without it, but faster."""

import json
import os
import re
import signal
import subprocess
import sys
import time
from contextlib import suppress
from types import SimpleNamespace

import pytest

from pytest_duckmut.accepted import FILE as ACCEPTED
from pytest_duckmut.workers import Controller, Suite
from tests.test_mutate import CONFTEST, JUDGE, OF_V, Found

pytest_plugins = ["pytester"]

CRASHED = "the worker that ran its tests died"
LOST = "a worker died before duckmut knew what its tests read, and they might have noticed"


@pytest.fixture
def mutate(pytester):
    def run(test_file, *options, conftest=CONFTEST, mode=JUDGE, **outcomes):
        pytester.makeconftest(conftest)
        pytester.makepyfile(test_file)
        out = pytester.path / "out.json"
        out.unlink(missing_ok=True)
        # A test that hangs is stopped, so that a worker nobody answers fails the test.
        result = pytester.runpytest_subprocess(
            *mode, "--duckmut-json", str(out), *options, timeout=100
        )
        result.assert_outcomes(**(outcomes or {"passed": test_file.count("def test_")}))
        return Found(result, out)

    return run


def everything(found):
    """All that is in the JSON, without the names of the temporary folders."""
    text = json.dumps(found.json)
    slash = r"(?:/|\\\\)"  # JSON has two backslashes for one
    folder = rf"[^'\" ]*{slash}runpytest-\d+{slash}(popen-gw\d+{slash})?"
    text = re.sub(folder, "TMP/", text)
    found = json.loads(text)
    found["not_mutated"].sort(key=str)
    return found


# --- the same with any number of workers ------------------------------------------------

# A query with enough changes to be shared, views over a file and over each other, fixtures
# of each scope, and tests that fail, that fail when they run again or that are no proof.
SUITE = """
import functools
import unittest
import duckdb
import pytest

@pytest.fixture(scope="session")
def csv(tmp_path_factory):
    path = tmp_path_factory.mktemp("data") / "t.csv"
    path.write_text("x,y\\n" + "\\n".join(f"{i},{i * 7 % 5}" for i in range(20)))
    return path

@pytest.fixture
def con(tmp_path, csv):
    con = duckdb.connect(str(tmp_path / "my.duckdb"))
    con.execute("CREATE TABLE t (x INTEGER PRIMARY KEY, y INTEGER)")
    con.execute(f"INSERT INTO t FROM '{csv}'")
    con.execute(f"CREATE VIEW f AS\\nSELECT x, y\\nFROM '{csv}' WHERE x > 3")
    con.execute("CREATE VIEW g AS SELECT y, sum(x) AS s FROM f WHERE y < 4 GROUP BY y")
    return con

@pytest.fixture(scope="module")
def shared():
    con = duckdb.connect()
    con.execute("CREATE TABLE s AS SELECT range AS x FROM range(6)")
    con.execute("CREATE VIEW v AS SELECT x FROM s WHERE x > 2")
    return con

LONG = '''
    SELECT x, y FROM t WHERE x > 1 AND x < 18 AND y >= 0 AND y <= 4 AND x <> 40 AND y <> 41
    AND x > -1 AND y > -2 AND x < 50 AND y < 51 ORDER BY x LIMIT 30
'''

def test_long(con):
    assert len(con.execute(LONG).fetchall()) == 16

@pytest.mark.parametrize("y", range(4))
def test_g(con, y):
    assert con.execute("SELECT count(*) FROM g WHERE y = ?", [y]).fetchall() == [(1,)]

def test_file(con):
    assert len(con.execute("SELECT x FROM f").fetchall()) == 16

def test_text(con):
    n = con.execute("SELECT count(*) FROM t WHERE x = 7").fetchall()[0][0]
    con.execute(f"SELECT CAST(CASE WHEN {n} = 1 THEN '1' ELSE 'one' END AS INTEGER)").fetchall()

def test_shared(shared):
    assert shared.execute("SELECT x FROM v").fetchall()

# The worker of a test sets up its own `rows`, which gets `found` for the first one only.
@pytest.fixture(scope="module")
def found(shared):
    return shared.execute("SELECT x FROM s WHERE x < 4 AND x > 1").fetchall()

@pytest.fixture(scope="module")
def rows(request):
    return request.getfixturevalue("found")

@pytest.fixture(scope="module")
def later():
    return duckdb.connect().execute("SELECT x FROM range(6) r(x) WHERE x > 3").fetchall()

@pytest.fixture(scope="module")
def load(request):
    return lambda name: request.getfixturevalue(name)

def test_later_weak(load):
    assert load("later")

def test_later(load):
    assert load("later") == [(4,), (5,)]

@pytest.fixture(params=[2, 3])
def of_view(shared, request):
    return shared.execute("SELECT x FROM v WHERE x > ?", [request.param]).fetchall()

def test_rows_weak(rows):
    assert (3,) in rows

def test_rows_of_view(of_view, rows):
    assert (4,) in of_view

def test_rows(rows):
    assert len(rows) == 2

class TestSetUp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = duckdb.connect().execute("SELECT x FROM range(5) r(x) WHERE x <> 3").fetchall()

    def setUp(self):
        (self.last,) = [x for x, in self.all if x > 3]

    def test_first(self):
        assert self.all

    def test_last(self):
        assert self.last == 4

def test_shared_again(shared):
    assert shared.table("v").fetchall()[0] == (3,)

def test_fails(con):
    assert not con.execute("SELECT x FROM f WHERE x = 5").fetchall()

@functools.cache
def once():
    return []

def test_only_once(con):
    rows = con.execute("SELECT x FROM f WHERE x = 6").fetchall()
    once().append(1)
    assert len(once()) == 1

@functools.cache
def kept():
    return duckdb.connect().execute("SELECT x FROM range(3) r(x) WHERE x < 1").fetchall()

def test_kept(con):
    assert kept() == [(0,)]
    con.execute("SELECT count(*) FROM t WHERE y > 2").fetchall()

def twice(con):
    return con.execute("SELECT x FROM range(4) r(x) WHERE x < 2").fetchall()

@functools.cache
def kept_too():
    return twice(duckdb.connect())

def test_kept_beside_another():
    assert twice(duckdb.connect())
    assert kept_too() == [(0,), (1,)]
"""


def test_verdicts_are_the_same_with_no_worker_one_and_four(mutate):
    none, one, four = (
        everything(mutate(SUITE, *options, failed=1, passed=20))
        for options in ([], ["-n1"], ["-n4"])
    )
    verdicts = {m["verdict"] for e in none["recorded"] for m in e["mutants"]}
    assert verdicts == {"killed", "survived", "query error", "not judged", "equivalent"}
    assert len(none["left_out"]) == 2
    assert max(len(e["mutants"]) for e in none["recorded"]) >= 32  # four pieces of eight
    of_rows = "SELECT x FROM s WHERE x < 4 AND x > 1"
    (entry,) = [e for e in none["recorded"] if e["sql"] == of_rows]
    assert [t.rpartition("::")[2] for t in entry["tests"]] == [
        "test_rows_weak",
        "test_rows_of_view[2]",
        "test_rows_of_view[3]",
        "test_rows",
    ]
    assert "killed" in {m["verdict"] for m in entry["mutants"]}
    (later,) = [e for e in none["recorded"] if "range(6) r(x)" in e["sql"]]
    assert [t.rpartition("::")[2] for t in later["tests"]] == ["test_later_weak", "test_later"]
    assert "survived" not in {m["verdict"] for m in later["mutants"]}
    (kept,) = [e for e in none["recorded"] if "range(4) r(x)" in e["sql"]]
    assert {m["verdict"] for m in kept["mutants"]} == {"not judged"}
    lines = {m["line"] for e in none["recorded"] if e["view"] == "main.f" for m in e["mutants"]}
    assert lines == {3}
    assert one == none
    # Module fixtures run in each worker, so only their statements are counted more often.
    outside = [
        {(e["reason"], e["sql"]) for e in found.pop("not_mutated")} for found in (none, four)
    ]
    assert outside[0] == outside[1]
    assert four == none


def test_operators_that_are_off_by_default_can_be_turned_on(mutate):
    options = ["--duckmut-with=query_order_reverse", "--duckmut-with=null_as_value"]
    test = """
        def test_it(con):
            sql = "SELECT v.x FROM v JOIN t ON v.x = t.x WHERE 'a' = 'a'"
            assert (3,) in con.execute(sql).fetchall()
            assert con.execute("SELECT y FROM t WHERE x = 1 ORDER BY y").fetchall() == [(10,)]
    """
    none, two = (everything(mutate(test, *options, *workers)) for workers in ([], ["-n2"]))
    assert two == none
    made = {m["operator"]: m["verdict"] for e in none["recorded"] for m in e["mutants"]}
    assert {"query_order_reverse", "null_as_value"} <= {*made}


@pytest.mark.parametrize("dist", ["loadfile", "loadscope", "worksteal", "each"])
def test_each_way_to_spread_the_tests(mutate, dist):
    options = ["--dist=each", "--tx=2*popen"] if dist == "each" else ["-n2", "--dist", dist]
    test = """
        def test_weak(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()

        def test_strong(con):
            assert con.execute("SELECT x FROM w").fetchall() == [(2,)]
    """
    found = mutate(test, *options, passed=4 if dist == "each" else 2)
    assert everything(found)["recorded"] == everything(mutate(test))["recorded"]


def test_record_lists_the_same(mutate):
    found = [
        everything(mutate(SUITE, *options, mode=("--duckmut-record",), failed=1, passed=20))
        for options in ([], ["-n3"])
    ]
    assert found[0]["recorded"] == found[1]["recorded"]
    assert len(found[0]["recorded"]) > 8


WEAK = "def test_it(con):\n    assert (3,) in con.execute('SELECT x FROM v').fetchall()"


def test_options_and_the_exit_status(mutate):
    assert mutate(WEAK, "-n2", "--duckmut-fail-under=25").result.ret == 0
    failed = mutate(WEAK, "-n2", "--duckmut-fail-under=26")
    assert failed.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "FAILED: the score is under --duckmut-fail-under=26" in failed.text
    found = mutate(WEAK, "-n2", "--duckmut-only=main.v")
    assert found.verdicts(view="main.v")["> -> ="] == "killed"
    assert set(found.verdicts(sql="SELECT x FROM v").values()) <= {None}
    nothing = mutate(WEAK, "-n2", "--duckmut-only=nope", "--duckmut-fail-under=0")
    assert nothing.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "no view, change or query matches 'nope'" in nothing.text


def test_a_run_that_pytest_stops_is_not_judged(mutate):
    test = """
        def test_fails(con):
            assert con.execute("SELECT x FROM v").fetchall() == []
    """
    for options in ([], ["-n1"], ["-n2"]):
        found = mutate(test, "-x", *options, failed=1)
        assert "No change was judged, because the tests were not all run." in str(
            found.result.outlines
        )
        assert set(found.json) == {"recorded", "not_mutated", "lost"}
        assert set(found.verdicts(view="main.v").values()) == {None}
        assert found.result.ret != 0


@pytest.mark.parametrize(("most", "stops"), [(2, True), (3, False), (0, False)])
def test_failures_in_two_workers_add_up_to_maxfail(most, stops):
    """xdist stops too, but the workers may be heard before it has counted their failures."""
    suites = [Suite(None, {}, failed=1, broken=0, stopped=False) for _ in range(2)]
    controller = SimpleNamespace(
        nodes={i: SimpleNamespace(suite=suite) for i, suite in enumerate(suites)},
        option=SimpleNamespace(maxfail=most, continue_on_collection_errors=False),
        xdist=SimpleNamespace(shouldstop=False),
    )
    assert Controller.stopped(controller) is stops


@pytest.mark.parametrize("mode", [JUDGE, ("--duckmut-record",)])
def test_what_a_worker_recorded_is_listed_if_xdist_stops_first(mutate, mode):
    """xdist stops when it hears of the failure, which can be before the worker is done."""
    slow_to_end = """
import time

@pytest.hookimpl(wrapper=True)
def pytest_runtestloop(session):
    result = yield
    if hasattr(session.config, "workerinput"):
        time.sleep(0.5)
    return result
"""
    test = "def test_it(con):\n    assert con.execute('SELECT x FROM v').fetchall() == []"
    found = mutate(test, "-x", "-n1", mode=mode, conftest=CONFTEST + slow_to_end, failed=1)
    assert found.entry(view="main.v")["tests"]


def test_a_file_that_cannot_be_collected_stops_the_run(mutate, pytester):
    pytester.makepyfile(test_broken="import nothing_of_this_name")
    for options in ([], ["-n1"]):
        found = mutate(
            WEAK, *options, **({"errors": 1} if not options else {"errors": 1, "passed": 1})
        )
        assert "No change was judged" in str(found.result.outlines)


def test_without_xdist(mutate):
    found = mutate(WEAK, "-p", "no:xdist")
    assert found.json["counts"] == {"survived": 3, "killed": 1}


def test_without_the_option_workers_import_nothing(pytester):
    pytester.makepyfile("""
        import sys

        def test_it():
            assert "pytest_duckmut.plugin" in sys.modules
            assert not {"duckdb", "pytest_duckmut.record", "pytest_duckmut.workers"} & set(sys.modules)
    """)
    pytester.runpytest_subprocess("-n1").assert_outcomes(passed=1)


# --- what goes wrong in one worker ------------------------------------------------------


def test_what_fails_in_one_worker_is_left_out_in_all(mutate):
    found = mutate(
        """
        import os
        from pathlib import Path

        def test_weak(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()

        def test_strong(con):
            assert not (Path("ran").exists() and os.environ["PYTEST_XDIST_WORKER"] == "gw0")
            Path("ran").touch()
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
        """,
        "-n2",
    )
    # test_strong would have killed all four.
    assert "test_strong" in found.left_out
    assert found.json["counts"] == {"survived": 3, "killed": 1}


def test_the_limit_is_for_the_worker_in_which_a_test_takes_longest(mutate):
    found = mutate(
        """
        import os
        import time

        def test_it(con):
            time.sleep(os.environ["PYTEST_XDIST_WORKER"] == "gw0")
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
        """,
        "-n2",
        "--duckmut-timeout=0.9",
    )
    assert set(found.verdicts(view="main.v").values()) == {"killed"}


def test_what_a_change_leaves_behind_counts_for_every_piece(mutate):
    """One of many changes makes the test fail from then on, in the worker that tries it."""
    many = " AND ".join(f"x > {-i}" for i in range(2, 20))
    found = mutate(
        f"""
        import duckdb

        broken = []

        def test_it():
            con = duckdb.connect()
            rows = con.execute("SELECT x FROM range(9) r(x) WHERE x < 8 AND {many}").fetchall()
            assert not broken
            if len(rows) == 9 and "x < 8" not in broken:
                broken.append("x < 8")
        """,
        "-n4",
    )
    (entry,) = found.json["recorded"]
    assert len(entry["mutants"]) >= 32
    judged = {m["verdict"] for m in entry["mutants"]}
    assert judged <= {"not judged", "equivalent", "invalid"}
    assert "a change left something behind" in found.text


DIES = """
    import os

    def test_it(con):
        rows = con.execute("SELECT x FROM v").fetchall()
        if rows == [(1,)]:  # with `x = 1`
            os._exit(1)
        assert rows == [(2,), (3,)]
"""


@pytest.mark.parametrize("workers", ["-n1", "-n3"])
def test_a_worker_that_dies_leaves_its_mutant_not_judged(mutate, workers):
    found = mutate(DIES, workers)
    assert found.verdicts(view="main.v") == {
        change: "not judged" if change == "> -> =" else "killed" for change in OF_V
    }
    assert found.reasons(view="main.v") == {None, CRASHED}
    assert CRASHED in found.text


def test_a_dead_worker_that_is_not_replaced(mutate):
    found = mutate(DIES, "-n1", "--max-worker-restart=0")
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}
    assert found.json["score"] is None


def test_a_worker_that_dies_with_nothing_changed(mutate):
    found = mutate(
        """
        import os

        runs = []

        def test_it(con):
            runs.append(1)
            if len(runs) == 2:
                os._exit(1)
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]
        """,
        "-n2",
    )
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}


def test_nothing_survives_if_a_worker_dies_in_the_suites_own_run(mutate):
    """The worker may have run other tests, which would have noticed."""
    found = mutate(
        """
        import os

        def test_weak(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()

        def test_dies(con):
            con.execute("SELECT x FROM v").fetchall()
            os._exit(1)

        def test_weak_too(con):
            assert con.execute("SELECT x FROM t WHERE x > 1").fetchall()
        """,
        "-n2",
        passed=2,
        failed=1,
    )
    assert found.result.ret == pytest.ExitCode.TESTS_FAILED
    assert [test.partition("::")[2] for test in found.json["lost"]][-1:] in (
        ["test_dies"],
        ["test_weak_too"],
    )
    verdicts = {m["verdict"] for e in found.json["recorded"] for m in e["mutants"]}
    assert verdicts <= {"killed", "not judged"}
    assert LOST in {m.get("reason") for e in found.json["recorded"] for m in e["mutants"]}
    assert "what these" in found.text


def test_a_dead_worker_is_no_reason_to_have_no_score(mutate, pytester):
    """Else all that is judged is accepted, and `--duckmut-fail-under` is content."""
    test = """
        import os

        def test_weak(con):
            assert (3,) in con.execute("SELECT x FROM v").fetchall()

        def test_strong(con):
            {}
    """
    mutate(test.format("pass"), "--duckmut-accept")
    names = [e["name"] for e in json.loads((pytester.path / ACCEPTED).read_bytes())["accepted"]]
    options = [f"--duckmut-only={name}" for name in names]
    no_score = "no score for --duckmut-fail-under=50"
    assert (
        no_score not in mutate(test.format("pass"), "-n1", "--duckmut-fail-under=50", *options).text
    )
    dies = test.format("os._exit(1)")
    found = mutate(dies, "-n1", "--duckmut-fail-under=50", *options, passed=1, failed=1)
    assert found.json["lost"] and no_score in found.text


def test_nothing_is_changed_if_the_only_worker_dies(mutate):
    found = mutate("import os\n\ndef test_it(con): os._exit(1)", "-n1", failed=1)
    assert "Nothing was changed, because a worker died before it said" in found.text
    assert "Score" not in found.text


def test_an_interrupt_in_a_worker_stops_the_run(mutate):
    found = mutate(
        """
        def test_it(con):
            rows = con.execute("SELECT x FROM v").fetchall()
            if rows == [(1,)]:
                raise KeyboardInterrupt
            assert rows == [(2,), (3,)]
        """,
        "-n2",
    )
    assert found.result.ret == pytest.ExitCode.INTERRUPTED
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}


WINDOWS = sys.platform == "win32"
# A shell starts a job in the background with Ctrl-C ignored, and so may CI. On Windows this
# is undone in the process itself, and Ctrl-C comes from a process that joins its console.
HEARS = """
import ctypes, runpy
ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)
runpy.run_module("pytest", run_name="__main__", alter_sys=True)
"""
CTRL_C = """
import ctypes, sys
kernel = ctypes.windll.kernel32
kernel.FreeConsole()
assert kernel.AttachConsole(int(sys.argv[1]))
assert kernel.SetConsoleCtrlHandler(None, True)
assert kernel.GenerateConsoleCtrlEvent(0, 0)
"""


@pytest.mark.parametrize(
    "to_all",
    [
        pytest.param(
            False,
            marks=pytest.mark.skipif(
                WINDOWS, reason="Windows sends Ctrl-C to all processes of a console, never to one"
            ),
        ),
        True,
    ],
)
def test_an_interrupt_leaves_the_rest_not_judged(pytester, monkeypatch, to_all):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile("""
        import time
        from pathlib import Path

        def test_quick(con):
            assert con.execute("SELECT x FROM v").fetchall() == [(2,), (3,)]

        def test_slow(con):
            if con.execute("SELECT y FROM t WHERE x = 1").fetchall() != [(10,)]:
                Path("slow").touch()
                time.sleep(60)
    """)
    out = pytester.path / "out.json"
    start = ["-c", HEARS] if WINDOWS else ["-m", "pytest"]
    command = [sys.executable, *start, *JUDGE, "-n2", f"--duckmut-json={out}"]
    if WINDOWS:
        apart = {"creationflags": subprocess.CREATE_NEW_CONSOLE}
    else:
        apart = {
            "start_new_session": True,
            "preexec_fn": lambda: signal.signal(signal.SIGINT, signal.SIG_DFL),
        }
    monkeypatch.setenv("PYTHONUNBUFFERED", "1")
    printed = pytester.path / "output"
    with printed.open("w") as output:
        run = subprocess.Popen(command, stdout=output, stderr=output, **apart)
    try:
        end = time.monotonic() + 60
        while not (
            (pytester.path / "slow").exists() and "view main.v: 4" in printed.read_text("utf-8")
        ):
            assert run.poll() is None and time.monotonic() < end
            time.sleep(0.05)
        if WINDOWS:
            subprocess.run([sys.executable, "-c", CTRL_C, str(run.pid)], check=True)
        else:
            (os.killpg if to_all else os.kill)(run.pid, signal.SIGINT)
        assert run.wait(30) == pytest.ExitCode.INTERRUPTED
    finally:
        if WINDOWS:
            if run.poll() is None:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(run.pid)], check=False)
        else:
            with suppress(ProcessLookupError, PermissionError):  # nothing is left, as should be
                os.killpg(run.pid, signal.SIGKILL)
        run.wait()
    found = json.loads(out.read_text("utf-8"))
    verdicts = {
        e["view"] or e["sql"]: {(m["verdict"], m.get("reason")) for m in e["mutants"]}
        for e in found["recorded"]
    }
    assert verdicts == {
        "main.v": {("killed", None)},
        "SELECT x FROM v": set(),
        "SELECT y FROM t WHERE x = 1": {("not judged", "the run was stopped")},
    }


@pytest.mark.parametrize("workers", [[], ["-n1"]])
def test_a_database_that_another_process_has_open_is_not_a_verdict(mutate, workers):
    found = mutate(
        """
        import subprocess
        import sys

        import duckdb

        HOLD = "import duckdb; con = duckdb.connect('one.db'); print('open', flush=True); input()"

        def test_it(con):
            rows = con.execute("SELECT x FROM v").fetchall()
            pipes = dict(stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            other = subprocess.Popen([sys.executable, "-c", HOLD], **pipes)
            other.stdout.readline()
            if rows == [(2,), (3,)]:
                other.communicate(b"\\n")
            try:
                duckdb.connect("one.db").close()
            finally:
                other.communicate(b"\\n") if other.poll() is None else None
        """,
        *workers,
    )
    assert set(found.verdicts(view="main.v").values()) == {"not judged"}
    assert found.reasons(view="main.v") == {"another process had its database file open"}


def test_reruns_leave_no_files_in_any_workers_folder(mutate, pytester):
    base = pytester.path / "base"
    found = mutate(SUITE, "-n3", f"--basetemp={base}", failed=1, passed=20)
    assert sum(found.json["counts"].values()) > 60
    # One for each test of the suite's own run that asks for it.
    assert len(list(base.rglob("my.duckdb"))) == 10
