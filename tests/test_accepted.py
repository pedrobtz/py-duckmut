"""The file of accepted survivors: `--duckmut-accept`, and what later runs do with it."""

import json
import os

import pytest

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
    assert set(entries[0]) == {"name", "operator", "change", "query", "reason"}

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


def test_a_change_of_two_views_with_the_same_text_is_added_once(suite, pytester):
    pytester.makepyfile(
        test_it="""
        def test_it(con):
            con.execute("CREATE VIEW same AS SELECT x FROM t WHERE x > 1")
            con.execute("FROM v, same")
        """
    )
    suite("--duckmut-accept", passed=1)
    names = [entry["name"] for entry in suite.read()]
    assert len(names) == len({*names}) == 4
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
        (["--duckmut-only", "main.v"], 2, False),
    ],
)
def test_out_of_date_only_if_the_run_can_know(suite, options, passed, says):
    suite.file.write_text('{"accepted": [{"name": "gone"}]}')
    found = suite(*options, passed=passed)
    assert found.json["out_of_date"] == ["gone"] * says
    assert ("Out of date in" in found.text) is says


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
