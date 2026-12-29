"""The file of accepted survivors: `--duckmut-accept`, and what later runs do with it."""

import json
import os
from types import SimpleNamespace

import pytest

from pytest_duckmut.accepted import Accepted, write
from pytest_duckmut.record import Recorded
from tests.test_mutate import CONFTEST, JUDGE, Found

pytest_plugins = ["pytester"]

WEAK = """
def test_weak(con):
    assert (3,) in con.execute("SELECT x FROM v").fetchall()

def test_query(con):
    assert con.execute("SELECT y FROM t WHERE x >= 3").fetchall() == [(30,)]
"""
SURVIVE = {"drop WHERE", "> -> >=", "1 -> 2"}  # in the view
QUERY = "SELECT y FROM t WHERE x >= 3"


@pytest.fixture
def suite(pytester):
    pytester.makeini("[pytest]")
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(test_it=WEAK)

    def run(*options, passed=2):
        out = pytester.path / "out.json"
        workers = any(option.startswith("-n") for option in options)
        run = pytester.runpytest_subprocess if workers else pytester.runpytest_inprocess
        result = run(*JUDGE, "--duckmut-json", str(out), *options)
        result.assert_outcomes(passed=passed)
        return Found(result, out)

    run.file = pytester.path / "duckmut-accepted.json"
    run.read = lambda: json.loads(run.file.read_bytes())["accepted"]
    return run


def name(found, change, **what):
    return next(m["name"] for m in found.entry(**what)["mutants"] if m["change"] == change)


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_a_second_run_shows_only_what_is_new(suite, workers, pytester):
    first = suite("--duckmut-accept", *workers)
    assert first.json["counts"] == {"survived": 4, "killed": 4}  # those of this run still count
    assert "Added to duckmut-accepted.json: 4." in first.text
    entries = suite.read()
    assert {e["change"] for e in entries if e["query"] == "view main.v"} == SURVIVE
    assert [e["change"] for e in entries if e["query"] == QUERY] == [">= -> ="]
    assert set(entries[0]) == {"name", "operator", "change", "view", "query", "reason"}

    second = suite(*workers)
    assert second.json["counts"] == {"accepted": 4, "killed": 4}
    assert second.json["score"] == 100
    assert second.verdicts(view="main.v") == dict.fromkeys(SURVIVE, "accepted") | {
        "> -> =": "killed"
    }
    assert "Accepted in duckmut-accepted.json, so not run and not in the score: 4" in second.text
    assert " survived\n" not in second.text
    assert second.json["out_of_date"] == [] and "Out of date" not in second.text


def test_an_accepted_change_is_not_run(suite, pytester):
    log = '\n    with open("log.txt", "a") as log:\n        log.write("ran ")'
    pytester.makepyfile(test_it=WEAK.replace("(con):", f"(con):{log}"))

    def runs():
        path = pytester.path / "log.txt"
        path.unlink(missing_ok=True)
        suite()
        return path.read_text().split().count("ran")

    before = runs()
    suite("--duckmut-accept")
    assert runs() == before - 4


def test_only_one_change_can_be_accepted(suite):
    first = suite()
    one = name(first, "> -> >=", view="main.v")
    suite("--duckmut-accept", "--duckmut-only", one)
    assert [entry["name"] for entry in suite.read()] == [one]
    killed = name(first, "> -> =", view="main.v")
    found = suite("--duckmut-accept", "--duckmut-only", killed)
    assert [entry["name"] for entry in suite.read()] == [one]
    assert "No change was added to duckmut-accepted.json" in found.text


def test_what_is_not_judged_is_not_accepted(suite, pytester):
    pytester.makepyfile(
        test_it="""
        kept = []

        def test_it(con):
            kept.append(kept[0] if kept else con.execute("SELECT x FROM v").fetchall())
        """
    )
    assert set(suite("--duckmut-accept", passed=1).json["counts"]) == {"not judged"}
    assert not suite.file.exists()


def test_a_change_of_two_views_with_the_same_text_is_added_for_each(suite, pytester):
    pytester.makepyfile(
        test_it="""
        def test_it(con):
            con.execute("CREATE VIEW same AS SELECT x FROM t WHERE x > 1")
            con.execute("FROM v, same")
        """
    )
    suite("--duckmut-accept", passed=1)
    entries = [(entry["name"], entry["view"]) for entry in suite.read()]
    assert len(entries) == len({*entries}) == 8 and len({name for name, _ in entries}) == 4
    assert suite(passed=1).json["counts"] == {"accepted": 8}


def test_what_people_write_stays_and_the_order_is_fixed(suite):
    suite("--duckmut-accept")
    whole = suite.file.read_bytes()
    assert b"\r" not in whole and whole.endswith(b"}\n")
    entries = suite.read()
    entries[2] |= {"reason": "Größe egal", "by": "me"}
    old = {"name": "0" * 12, "change": "x", "query": "zzz"}
    kept = [*entries[1:], old]
    suite.file.write_text(json.dumps({"about": "ours", "accepted": kept[::-1]}), "utf-8-sig")
    suite("--duckmut-accept")
    assert suite.read() == [*entries, old]
    text = suite.file.read_text("utf-8")
    assert "Größe egal" in text and json.loads(text)["about"] == "ours"
    # Nothing new, so the file stays as it is, however it is written.
    suite.file.write_text(json.dumps(json.loads(text)), "utf-8")
    before = suite.file.read_bytes()
    suite("--duckmut-accept")
    assert suite.file.read_bytes() == before


def test_what_is_written_while_the_tests_run_stays(suite, pytester):
    entry = '{"accepted": [{"name": "abc", "reason": "new"}]}'
    write = f"__import__('pathlib').Path('duckmut-accepted.json').write_text({entry!r})"
    pytester.makepyfile(test_it=f"{WEAK}    {write}\n")
    suite("--duckmut-accept")
    assert {"name": "abc", "reason": "new"} in suite.read() and len(suite.read()) == 5
    pytester.makepyfile(test_it=f"{WEAK}    {write.replace(']', '')}\n")
    broken = suite("--duckmut-accept")
    assert broken.result.ret == 1
    assert "FAILED: --duckmut-accept added nothing: " in broken.text


def test_the_file_has_no_path_of_a_temporary_folder(suite, pytester):
    pytester.makepyfile(
        test_it="""
        def test_it(con, tmp_path):
            con.execute(f"COPY t TO '{tmp_path}/t.csv'")
            con.execute(f"SELECT 1 FROM '{tmp_path}/t.csv' WHERE filename != '{tmp_path}'")
        """
    )
    suite("--duckmut-accept", passed=1)
    text = suite.file.read_text("utf-8")
    assert "SELECT 1 FROM '<0>/t.csv'" in text and "pytest-" not in text
    assert set(suite(passed=1).json["counts"]) == {"accepted"}


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_an_entry_whose_query_changed_is_out_of_date(suite, pytester, workers):
    suite("--duckmut-accept")
    (old,) = [entry["name"] for entry in suite.read() if entry["query"] == QUERY]
    before = suite.file.read_bytes()
    pytester.makepyfile(test_it=WEAK.replace("x >= 3", "x >= 3 AND y > 0"))
    found = suite(*workers)
    assert found.json["out_of_date"] == [old]
    assert found.verdicts(sql=f"{QUERY} AND y > 0")[">= -> ="] == "survived"  # judged again
    assert f"[{old}] >= -> = in {QUERY}\n" in found.text
    assert "Delete these entries from the file." in found.text
    assert "skipped or failed" not in found.text
    assert suite.file.read_bytes() == before
    assert found.result.ret == 0


@pytest.mark.parametrize(
    ("options", "passed", "says"),
    [
        (["."], 2, True),
        (["test_it.py"], 2, False),
        (["test_it.py::test_weak"], 1, False),
        (["-k", "weak"], 1, False),
        (["-k", "weak", "-n2"], 1, False),
        (["--deselect", "test_it.py::test_query"], 1, False),
        (["--ignore", "other"], 2, False),
        (["--ignore-glob", "other*"], 2, False),
        (["--lf"], 2, False),
        (["--duckmut-only", "main.v"], 2, False),
    ],
)
def test_out_of_date_only_if_the_run_can_know(suite, options, passed, says):
    suite.file.write_text('{"accepted": [{"name": "gone"}]}')
    found = suite(*options, passed=passed)
    assert found.json["out_of_date"] == ["gone"] * says
    assert ("Out of date in" in found.text) is says


def broken_file(pytester):
    pytester.makepyfile(test_broken="import nothing_like_it")
    return ["--continue-on-collection-errors"], {"passed": 2, "errors": 1}


def dead_worker(pytester):
    pytester.makepyfile(test_z="import os\n\ndef test_z():\n    os._exit(1)")
    return ["-n1"], {"passed": 2, "failed": 1}


@pytest.mark.parametrize("workers", [(), ("-n2",)])
@pytest.mark.parametrize("what", [broken_file, dead_worker])
def test_out_of_date_is_not_known_if_not_all_ran(suite, pytester, what, workers):
    suite.file.write_text('{"accepted": [{"name": "gone"}]}')
    options, outcomes = what(pytester)
    out = pytester.path / "out.json"
    result = pytester.runpytest_subprocess(*JUDGE, "--duckmut-json", str(out), *options, *workers)
    result.assert_outcomes(**outcomes)
    assert "Out of date in" not in result.stdout.str()
    assert Found(result, out).json["out_of_date"] == []


def test_an_interrupted_run_accepts_nothing(suite, pytester):
    """The changes that it judged survive, but the tests that come later may notice them."""
    test = """
import pytest

def test_weak(con):
    assert (3,) in con.execute("SELECT x FROM v").fetchall()

def test_stops(con):
    if con.execute("SELECT y FROM t WHERE x >= 3").fetchall() != [(30,)]:
        pytest.exit("enough")
"""
    pytester.makepyfile(test_it=test)
    found = suite("--duckmut-accept")
    assert found.result.ret == pytest.ExitCode.INTERRUPTED
    assert found.json["counts"]["survived"] and not suite.file.exists()


def test_a_kind_that_is_off_is_not_out_of_date(suite):
    entries = [{"name": "one", "operator": "ranking"}, {"name": "two", "operator": "join_type"}]
    suite.file.write_text(json.dumps({"accepted": entries}))
    assert suite().json["out_of_date"] == ["two"]


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_a_kind_that_is_turned_on_can_be_out_of_date(suite, pytester, workers):
    """An entry of another kind is only known to be if a run makes that kind."""
    test = """
def test_it(con):
    assert con.execute("SELECT x FROM t WHERE y > 15 ORDER BY x").fetchall()
"""
    pytester.makepyfile(test_it=test)
    on = "--duckmut-with=query_order_reverse"
    suite("--duckmut-accept", on, *workers, passed=1)
    swaps = [e["name"] for e in suite.read() if e["operator"] == "query_order_reverse"]
    others = [e["name"] for e in suite.read() if e["operator"] != "query_order_reverse"]
    assert len(swaps) == 1
    assert suite(*workers, passed=1).json["out_of_date"] == []
    assert suite(on, *workers, passed=1).json["counts"]["accepted"] == len(swaps + others)
    pytester.makepyfile(test_it=test.replace("15", "16"))
    assert sorted(suite(*workers, passed=1).json["out_of_date"]) == sorted(others)
    assert sorted(suite(on, *workers, passed=1).json["out_of_date"]) == sorted(swaps + others)


def test_out_of_date_with_testpaths(suite, pytester):
    suite.file.write_text('{"accepted": [{"name": "gone"}]}')
    pytester.makeini("[pytest]\ntestpaths = test_*.py")
    assert suite().json["out_of_date"] == ["gone"]
    assert suite(".").json["out_of_date"] == ["gone"]
    assert suite("test_it.py").json["out_of_date"] == ["gone"]
    pytester.makepyfile(test_two="def test_two(): pass")
    assert suite("test_it.py").json["out_of_date"] == []


def test_a_skipped_test_may_have_the_entry(suite, pytester):
    suite.file.write_text('{"accepted": [{"name": "gone"}]}')
    pytester.makepyfile(test_other="import pytest\n\ndef test_other(): pytest.skip()")
    result = pytester.runpytest_inprocess(*JUDGE)
    result.stdout.fnmatch_lines(["*But 1 tests were skipped or failed. Keep an entry*"])


def test_nothing_is_left_to_judge(suite):
    suite("--duckmut-accept")
    text = suite.file.read_text("utf-8")
    one = next(entry["name"] for entry in suite.read())
    found = suite("--duckmut-only", one, "--duckmut-fail-under=100")
    assert "every change that could be is accepted in duckmut-accepted.json" in found.text
    assert found.json["score"] is None and found.result.ret == 0
    typo = suite("--duckmut-only", one, "--duckmut-only=nope", "--duckmut-fail-under=100")
    assert typo.result.ret == 1
    assert suite.file.read_text("utf-8") == text


@pytest.mark.parametrize(
    ("content", "error"),
    [
        (b'{"accepted": [\n<<<<<<< HEAD\n]}', "is not valid JSON: *line 2*"),
        (b"[]", 'should be an object with a list "accepted"'),
        (b'{"accepted": {}}', 'should be an object with a list "accepted"'),
        (b'{"accepted": [{"name": "a"}, {}]}', 'entry 2 of "accepted" needs a "name"*'),
        (b'{"accepted": ["a"]}', 'entry 1 of "accepted" needs a "name"*'),
        (b'{"accepted": [{"name": "a", "reason": 1}]}', 'entry 1 of "accepted" needs a "reason"*'),
        (b"\xff", "cannot be read: *"),
        (None, "cannot be read: *"),
    ],
)
def test_a_broken_file_is_an_error_before_the_tests(pytester, suite, content, error):
    suite.file.write_bytes(content) if content else suite.file.mkdir()
    workers = ["-n2"] if content == b"[]" else []
    result = pytester.runpytest_subprocess(*JUDGE, *workers)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    result.stderr.fnmatch_lines([f"ERROR: *duckmut-accepted.json*{error.replace('[', '[[]')}*"])
    assert "passed" not in result.stdout.str()
    assert pytester.runpytest_subprocess().ret == 0  # without --duckmut nobody reads it


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="the mode of a file is no bar")
def test_a_file_that_cannot_be_written(suite):
    suite.file.write_text('{"accepted": []}')
    suite.file.chmod(0o400)
    found = suite("--duckmut-accept")
    assert found.result.ret == 1
    assert "FAILED: --duckmut-accept added nothing: " in found.text


# --- the same change in two views -------------------------------------------------------

TWINS = CONFTEST.replace(
    "    return con\n",
    '    con.execute("CREATE VIEW twin AS SELECT x FROM t WHERE x > 1")\n    return con\n',
)
BOTH = """
def test_v(con):
    assert (3,) in con.execute("SELECT x FROM v").fetchall()

def test_twin(con):
    assert (3,) in con.execute("SELECT x FROM twin").fetchall()

def test_text(con):
    assert con.execute("SELECT x FROM t WHERE x > 1").fetchall()
"""


@pytest.fixture
def twins(suite, pytester):
    pytester.makeconftest(TWINS)
    pytester.makepyfile(test_it=BOTH)
    return suite


def test_a_change_is_accepted_in_one_view_only(twins):
    first = twins("--duckmut-only=v", "--duckmut-accept", passed=3)
    names = {name(first, change, view="main.v") for change in SURVIVE}
    assert names == {name(first, change, view="main.twin") for change in SURVIVE}
    assert {entry["view"] for entry in twins.read()} == {"main.v"}
    second = twins(passed=3)
    assert set(second.verdicts(view="main.v").values()) == {"accepted", "killed"}
    for other in ({"view": "main.twin"}, {"sql": "SELECT x FROM t WHERE x > 1"}):
        assert "accepted" not in second.verdicts(**other).values()
        assert "survived" in second.verdicts(**other).values()
    assert second.json["out_of_date"] == []
    twins("--duckmut-accept", passed=3)
    assert {entry["view"] for entry in twins.read()} == {"main.v", "main.twin", None}
    assert set(twins(passed=3).json["counts"]) == {"accepted", "killed"}
    twins("--duckmut-accept", passed=3)
    pairs = [(entry["name"], entry["view"]) for entry in twins.read()]
    assert len(pairs) == len(set(pairs))


def test_an_entry_of_a_view_that_is_gone_is_out_of_date(twins):
    first = twins(passed=3)
    one = name(first, "> -> >=", view="main.v")
    twins.file.write_text(json.dumps({"accepted": [{"name": one, "view": "main.gone"}]}), "utf-8")
    found = twins(passed=3)
    assert "accepted" not in found.json["counts"] and found.json["out_of_date"] == [one]


def test_an_entry_without_a_view_is_for_all(twins):
    first = twins(passed=3)
    one = name(first, "> -> >=", view="main.v")
    twins.file.write_text(json.dumps({"accepted": [{"name": one, "reason": "old"}]}), "utf-8")
    found = twins("--duckmut-accept", passed=3)
    assert found.json["counts"]["accepted"] == 3 and found.json["out_of_date"] == []
    assert [entry for entry in twins.read() if entry["name"] == one] == [
        {"name": one, "reason": "old"}
    ]


# --- the file is never lost -------------------------------------------------------------

OLD = '{"accepted": [{"name": "old", "reason": "a long story"}]}'


def test_a_text_that_cannot_be_written_leaves_the_file_as_it_was(tmp_path):
    file = tmp_path / "duckmut-accepted.json"
    file.write_text(OLD.replace("story", "st\\ud800ry"), "utf-8")  # valid JSON, but no valid text
    before = file.read_bytes()
    mutant = SimpleNamespace(operator="comparison", change="> -> >=")
    recorded = Recorded("main.v", "SELECT 1", "SELECT 1", mutants={"new": mutant})
    recorder = SimpleNamespace(passing=SimpleNamespace(without=str))
    with pytest.raises(pytest.UsageError, match="cannot have this text"):
        Accepted(tmp_path).add(recorder, [(recorded, "new")])
    assert file.read_bytes() == before and [*tmp_path.iterdir()] == [file]


@pytest.mark.parametrize("step", ["fsync", "replace"])
def test_a_disk_that_is_full_leaves_the_file_as_it_was(tmp_path, monkeypatch, step):
    file = tmp_path / "duckmut-accepted.json"
    file.write_text(OLD, "utf-8")

    def full(*given):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(f"os.{step}", full)
    with pytest.raises(OSError, match="No space"):
        write(file, b"new")
    assert file.read_text("utf-8") == OLD and [*tmp_path.iterdir()] == [file]


def test_what_cannot_be_added_fails_the_run_and_says_so(suite):
    suite.file.write_text(OLD.replace("story", "st\\ud800ry"), "utf-8")
    before = suite.file.read_bytes()
    found = suite("--duckmut-accept")
    assert found.result.ret == pytest.ExitCode.TESTS_FAILED
    assert "FAILED: --duckmut-accept added nothing: " in found.text
    assert "Traceback" not in found.result.stdout.str()
    assert suite.file.read_bytes() == before


@pytest.mark.skipif(os.name == "nt", reason="Windows has other permissions, and links need a right")
def test_permissions_and_a_link_stay(tmp_path):
    (tmp_path / "shared").mkdir()
    target, link = tmp_path / "shared/file.json", tmp_path / "link.json"
    target.write_text(OLD, "utf-8")
    target.chmod(0o640)
    link.symlink_to(target)
    write(link, b"new")
    assert link.is_symlink() and target.read_bytes() == b"new"
    assert target.stat().st_mode & 0o777 == 0o640
    assert [*target.parent.iterdir()] == [target]
    target.chmod(0o440)
    if not os.access(target, os.W_OK):  # as root it is
        with pytest.raises(PermissionError):
            write(link, b"newer")
        assert target.read_bytes() == b"new"
