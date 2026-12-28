"""The plugin that judges views by their project's own tests, on a hand-made project."""

import json
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from layer_a import public_set, report
from layer_a.public_set import main

pytestmark = pytest.mark.skipif(duckdb.__version__ < "2", reason="Layer A needs DuckDB 2.x")

REPOSITORY = Path(__file__).parents[1]
PROJECT = {
    "analysis/__init__.py": "",
    "analysis/marts.sql": """\
-- a comment
create or replace macro twice(n) as
    n * 2;

create or replace view big as
select id, n from numbers where n > 3;

create or replace view names as
select id from big where id <> 9;

create or replace view texts as
select id::varchar as t from numbers where n = 5;

create or replace view reader as
select t || 'x' as t from texts, times;
""",
    "tests/__init__.py": "",
    "tests/analysis/__init__.py": "",
    # DuckDB's spatial extension, which the real project needs, is a download.
    "tests/analysis/conftest.py": """\
import layer_a.public_set as plugin
plugin.AS_BEFORE_2 = "SET VARIABLE set_by_harness = 7"
plugin.ALSO_LOADED = "SET TimeZone = 'Asia/Tokyo'"
""",
    "tests/analysis/world.py": """\
def build_inputs(*, con):
    con.execute("create view calendar_exclusion_seed as select 1 as x")
    con.execute("create table times as select timestamptz '2026-01-01 12:00+00' as at")
    con.execute("create table numbers (id integer, n integer)")
    con.executemany("insert into numbers values (?, ?)", [(1, 2), (2, 5)])
""",
    "tests/analysis/test_marts_sql.py": """\
from pathlib import Path
import duckdb
import pytest
from tests.analysis.world import build_inputs

MARTS = Path(__file__).parents[2] / "analysis" / "marts.sql"

@pytest.fixture(name="con", scope="module")
def _con():
    con = duckdb.connect()
    build_inputs(con=con)
    con.execute(MARTS.read_text(encoding="utf-8"))
    return con

def test_setting(con):
    assert con.execute("select getvariable('set_by_harness')").fetchone() == (7,)

def test_names(con):
    rows = con.execute("select id from names").fetchall()
    assert {row[0]: True for row in rows}[2]
    assert len(rows) == 1

def ask(con, columns):
    return con.execute(f"select {columns} from reader").fetchall()

def test_reader(con):
    assert ask(con, "t") == [("2x",)]
""",
}


def run_pytest(project, *options):
    command = [sys.executable, "-m", "pytest", "-q", "-p", "layer_a.public_set", *options]
    command += ["--rootdir", str(project), "--confcutdir", str(project / "tests/analysis")]
    command += ["-p", "no:cacheprovider", "-c", os.devnull, str(project / "tests/analysis")]
    return subprocess.run(command, cwd=REPOSITORY, capture_output=True, text=True, check=False)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    where = tmp_path_factory.mktemp("project")
    for name, text in PROJECT.items():
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text(text, "utf-8")
    return where


@pytest.fixture(scope="module")
def results(project, tmp_path_factory):
    parts, out = tmp_path_factory.mktemp("parts"), tmp_path_factory.mktemp("out")
    ran = run_pytest(project, "--judge", str(parts))
    assert (project / "analysis/marts.sql").read_text("utf-8") == PROJECT["analysis/marts.sql"]
    assert "Error" not in ran.stdout + ran.stderr, ran.stdout
    assert main([str(parts), "--out", str(out)]) == 0
    return parts, out


def rows_of(out):
    lines = (out / "public.jsonl").read_text("utf-8").splitlines()
    return {(r["query"], r["change"]): r for r in map(json.loads, lines)}


def test_without_the_option_the_tests_just_run(project):
    assert "3 passed" in run_pytest(project).stdout


def test_a_view_is_judged_by_the_tests_that_reach_it(results):
    rows = rows_of(results[1])
    assert rows["big", "> -> ="]["tests"] == ["test_names"]
    assert rows["texts", "drop WHERE"]["tests"] == ["test_reader"]


def test_verdicts_come_from_the_projects_own_asserts(results):
    rows = rows_of(results[1])
    assert rows["big", "> -> >="]["verdict"] == "survived"
    assert rows["big", "drop WHERE"]["verdict"] == "killed"
    # No row at all: the test's own code raises a KeyError, not DuckDB.
    assert rows["big", "> -> ="]["verdict"] == "killed"


def test_a_reader_gets_the_tables_the_views_and_the_test(results):
    shared = json.loads((results[1] / "public.queries.json").read_text("utf-8"))
    assert list(shared) == ["big", "names", "texts", "reader"]
    schema = shared["names"]["schema"]
    assert "CREATE TABLE numbers (id INTEGER, n INTEGER);\n-- 1, 2\n-- 2, 5\n" in schema
    assert "view big as" in schema
    assert "view texts" not in schema
    (test,) = shared["names"]["tests"]
    assert "assert len(rows) == 1" in test["expected"]
    assert "It asks" not in test["expected"]
    assert "-- '2026-01-01 12:00:00+00:00'" in shared["reader"]["schema"]
    (test,) = shared["reader"]["tests"]
    assert test["expected"].endswith("# It asks:\n# select t from reader")


def test_the_sample_shows_such_a_test_as_code(results):
    assert report.main(["--seed", "1", "--results", str(results[1])]) == 0
    sample = (results[1] / "sample-public.md").read_text("utf-8")
    assert "Test `test_names`:\n\n```python\ndef test_names(con):" in sample
    assert "fixtures:" not in sample


def test_a_second_run_is_compared_and_a_view_already_taken_is_left_alone(
    results, project, tmp_path, capsys
):
    parts, out = results
    assert main([str(parts), "--out", str(out), "--check"]) == 0
    first = parts / "00.json"
    text = first.read_text("utf-8")
    (tmp_path / "00.json").write_text(text.replace("survived", "killed"), "utf-8")
    run_pytest(project, "--judge", str(tmp_path))
    assert (tmp_path / "00.json").read_text("utf-8") == text.replace("survived", "killed")
    assert (tmp_path / "03.json").read_text("utf-8") == (parts / "03.json").read_text("utf-8")
    assert main([str(tmp_path), "--out", str(out), "--check"]) == 1
    assert "DIFFERS" in capsys.readouterr().out
    (tmp_path / "03.json").unlink()
    with pytest.raises(ValueError, match="3 of 4 views"):
        main([str(tmp_path), "--out", str(out)])


def test_a_suite_that_fails_unmutated_is_not_judged(project, tmp_path):
    broken = tmp_path / "project"
    for name, text in PROJECT.items():
        (broken / name).parent.mkdir(parents=True, exist_ok=True)
        (broken / name).write_text(text.replace("n > 3", "n > 5"), "utf-8")
    ran = run_pytest(broken, "--judge", str(tmp_path))
    assert "fails unmutated" in ran.stdout + ran.stderr
    assert not list(tmp_path.glob("*.json"))


def test_each_statement_of_a_test_has_the_time_limit(monkeypatch):
    monkeypatch.setattr(public_set, "AS_BEFORE_2", "SELECT 1")
    monkeypatch.setattr(public_set, "TIME_LIMIT", 0.2)
    con = public_set.Connection()
    with pytest.raises(duckdb.InterruptException):
        con.execute("SELECT count(*) FROM range(1000000) a(x), range(1000000) b(y) WHERE x + y = 7")
    assert con.execute("SELECT current_setting('threads')").fetchone() == (1,)
