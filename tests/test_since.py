"""`--duckmut-since REF`, in small projects with a git repository of their own."""

import os
import shutil
import subprocess
import threading
from types import SimpleNamespace

import duckdb
import pytest

from pytest_duckmut.since import Origins, Since
from tests.test_mutate import CONFTEST, JUDGE, Found

pytest_plugins = ["pytester"]

FILES = {
    "conftest.py": CONFTEST,
    "pytest.ini": "[pytest]",
    ".gitignore": "__pycache__\n.pytest_cache\nout.json\nstdout\nstderr\nrunpytest-*\n",
    "README.md": "A project",
    "sql/one.sql": "SELECT x FROM t WHERE x > 1\n",
    "sql/view.sql": "CREATE VIEW z AS\nSELECT y FROM t WHERE x < 3\n",
    "app.py": 'def ran(con):\n    return con.execute("SELECT y FROM t WHERE x = 2").fetchall()\n',
    "texts.py": 'TEXT = """\n    SELECT x, y\n    FROM t WHERE x < 2\n"""\n',
    "helper.py": """
import pytest

@pytest.fixture
def unused(): pass

@pytest.fixture
def z(con, request):
    con.execute(open_text("sql/view.sql"))

def open_text(name):
    from pathlib import Path
    return Path(name).read_text()
""",
    "tests/test_sql.py": """
from helper import open_text

def test_sql(con):
    con.execute(open_text("sql/one.sql"))
""",
    "tests/test_app.py": "import app\n\ndef test_app(con):\n    app.ran(con)\n",
    "tests/test_texts.py": "import texts\n\ndef test_text(con):\n    con.execute(texts.TEXT)\n",
    "tests/test_view.py": """
from helper import z

def test_view(con, z):
    con.execute("FROM z")
""",
    "runner.py": "def run(con, sql):\n    return con.execute(sql).fetchall()\n",
    "data.py": """
import pytest

@pytest.fixture
def more(con):
    con.execute("INSERT INTO t VALUES (4, 40)")
""",
    "tests/deep/conftest.py": "from data import more\n",
    "tests/deep/test_deep.py": """
from runner import run

def test_deep(con, more):
    run(con, "SELECT x + 1 FROM t")
""",
}
ONE, APP, TEXT = "SELECT x FROM t WHERE x > 1", "SELECT y FROM t WHERE x = 2", "SELECT x, y FROM t"
VIEW, DEEP = "main.z", "SELECT x + 1 FROM t"
ALL = {ONE, APP, TEXT, VIEW, DEEP}


def git(folder, *arguments):
    own = ("-c", "user.name=me", "-c", "user.email=me@example.invalid", "-c", "gc.auto=0")
    subprocess.run(["git", "-C", folder, *own, *arguments], check=True, capture_output=True)


class Project:
    def __init__(self, pytester, folder):
        self.pytester, self.folder, self.passed = pytester, folder, 5
        git(pytester.path, "init", "-b", "main")
        for name, text in FILES.items():
            self.write(name, text)
        self.commit()

    def write(self, name, text):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())

    def touch(self, name):
        path = self.folder / name
        comment = "\n-- more\n" if name.lower().endswith(".sql") else "\n# more\n"
        self.write(name, (path.read_text("utf-8") if path.exists() else "") + comment)

    def commit(self):
        git(self.folder, "add", ".")
        git(self.folder, "commit", "-m", "x")

    def run(self, *options, ref="main", judge=JUDGE):
        out = self.folder / "out.json"
        workers = any(option.startswith("-n") for option in options)
        run = self.pytester.runpytest_subprocess if workers else self.pytester.runpytest_inprocess
        given = [f"--duckmut-since={ref}", "-ppytester", *options]
        os.chdir(self.folder)
        result = run(*judge, "--duckmut-json", str(out), f"--rootdir={self.folder}", *given)
        result.assert_outcomes(passed=self.passed)
        return Found(result, out)

    def judged(self, *options, **ref):
        return judged(self.run(*options, **ref))


def judged(found):
    """The queries and views that got a verdict."""
    entries = [e for e in found.json["recorded"] if any("verdict" in m for m in e["mutants"])]
    names = [entry["view"] or " ".join(entry["sql"].split()) for entry in entries]
    return {next((known for known in ALL if name.startswith(known)), name) for name in names}


@pytest.fixture
def project(pytester, monkeypatch):
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    pytester.syspathinsert()
    return Project(pytester, pytester.path)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("sql/one.sql", {ONE}),
        ("sql/view.sql", {VIEW}),
        ("app.py", {APP}),  # it has a query and runs it
        ("runner.py", {DEEP}),  # its code runs a query of the test
        ("data.py", {DEEP}),  # it only has a fixture of the test
        ("texts.py", {TEXT}),  # it only has the text of one
        ("helper.py", {VIEW}),  # it has the fixture that creates the view
        ("tests/test_view.py", {VIEW}),
        ("tests/test_app.py", {APP}),
        ("tests/deep/conftest.py", {DEEP}),
        ("tests/conftest.py", ALL),  # new, and git does not know it
        ("conftest.py", ALL),
        ("README.md", set()),
        ("other.py", set()),
    ],
)
def test_only_what_changed_is_judged(project, name, expected):
    project.touch(name)
    assert project.judged() == expected


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_commits_and_uncommitted_changes_count(project, workers):
    """But not what main has got since."""
    git(project.folder, "checkout", "-b", "mine")
    project.touch("sql/one.sql")
    project.commit()
    git(project.folder, "checkout", "main")
    project.touch("sql/view.sql")
    project.commit()
    git(project.folder, "checkout", "mine")
    project.touch("tests/test_app.py")
    project.touch("tests/deep/test_deep.py")
    git(project.folder, "add", "tests/deep")
    found = project.run(*workers)
    assert judged(found) == {ONE, APP, DEEP}
    assert "Only what changed since main was judged: 3 of 5 queries and views" in found.text
    assert "in 3 of 5 queries and views" in found.result.stdout.str()
    assert "same as before" not in found.text
    assert found.json["out_of_date"] == []


def test_a_change_is_judged_by_every_test_that_reads_the_query(project):
    same = FILES["tests/test_sql.py"].replace("test_sql", "test_same")
    project.write("tests/test_same.py", same)
    project.commit()
    project.touch("tests/test_sql.py")
    project.passed = 6
    found = project.run()
    assert judged(found) == {ONE}
    (entry,) = [e for e in found.json["recorded"] if e["file"] == "sql/one.sql"]
    assert len(entry["tests"]) == 2
    assert "tests/test_same.py::test_same" in found.text


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_nothing_changed(project, workers):
    found = project.run("--duckmut-fail-under=100", *workers, ref="HEAD")
    assert judged(found) == set() and found.result.ret == 0
    assert "Nothing was judged, because git shows no change since HEAD." in found.text
    project.touch("README.md")
    found = project.run("--duckmut-fail-under=100", *workers)
    assert judged(found) == set() and found.result.ret == 0
    assert "no query or view that the tests read has changed since\nmain." in found.text


def test_it_still_fails_if_it_should(project):
    project.touch("sql/one.sql")
    assert project.run("--duckmut-fail-under=100").result.ret == 1
    found = project.run("--duckmut-fail-under=0", "--duckmut-only=nope")
    assert found.result.ret == 1
    assert "no change was judged" in found.text


SHELF = """
import duckdb
import pytest

@pytest.fixture(scope="session")
def books():
    return duckdb.connect().execute("SELECT x FROM range(5) r(x) WHERE x > 1").fetchall()
"""
READER = """
import pytest
from shelf import books

@pytest.fixture(scope="module")
def reader(request):
    return request.getfixturevalue("books")

def test_reader(reader):
    assert (4,) in reader

def test_kept(reader):
    assert len(reader) == 3
"""


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_a_query_in_a_fixture_whose_file_alone_changed(project, workers):
    project.write("shelf.py", SHELF)
    project.write("tests/test_reader.py", READER)
    project.commit()
    project.passed = 7
    query = "SELECT x FROM range(5) r(x) WHERE x > 1"
    assert project.judged(*workers) == set()
    project.touch("app.py")
    assert project.judged(*workers) == {APP}
    project.commit()
    project.touch("shelf.py")
    found = project.run(*workers, ref="HEAD")
    assert judged(found) == {query}
    entry = found.entry(sql=query)
    assert [test.partition("::")[2] for test in entry["tests"]] == ["test_reader", "test_kept"]
    assert {m["verdict"] for m in entry["mutants"]} == {"killed"}


BUILT = """
from texts import built

def test_built(con):
    con.execute(built("x", "> 2"))
"""


def test_a_query_whose_text_is_nowhere_is_judged_in_doubt(project):
    build = '\ndef built(a, b):\n    return f"SELECT {a} FROM t WHERE {a} {b}"\n'
    project.write("texts.py", FILES["texts.py"] + build)
    project.write("tests/test_built.py", BUILT)
    project.commit()
    project.passed = 6
    query = "SELECT x FROM t WHERE x > 2"
    assert project.judged() == set()
    project.touch("README.md")
    assert project.judged() == set()
    project.write("texts.py", FILES["texts.py"] + "\n" + build)
    assert project.judged() == {TEXT, query}
    project.touch("other.py")
    found = project.run()
    assert "1 of these may be the same as before" in found.text


@pytest.mark.parametrize("which", ["thread", "view", "ignored"])
def test_what_is_not_known_is_judged_in_doubt(project, which):
    """No code of the project in the stack, nothing that created the view, a file that git
    ignores."""
    query = "SELECT 7 FROM t"
    code = f'con.execute("{query}")'
    if which == "thread":
        code = f'Thread(target=con.execute, args=("{query}",)).start()'
        code = code.replace("Thread(", "thread = Thread(").replace(".start()", "; thread.start()")
        code += "; thread.join()"
    elif which == "view":
        code = 'con.sql("SELECT 7 FROM t").create_view("made"); con.execute("FROM made")'
        query = "main.made"
    else:
        project.write("made/q.sql", query)
        project.write(".gitignore", FILES[".gitignore"] + "made\n")
        code = "con.execute(__import__('pathlib').Path('made/q.sql').read_text())"
    test = f"from threading import Thread\n\ndef test_it(con):\n    {code}\n"
    project.write("tests/test_it.py", test)
    project.commit()
    project.passed = 6
    assert query not in project.judged()
    project.touch("other.py")
    assert query in project.judged()


def test_the_project_can_be_a_folder_of_the_repository(pytester, project):
    folder = pytester.path / "Größe a"
    inner = Project(pytester, folder)
    (pytester.path / "pytest.ini").unlink()
    inner.touch("app.py")
    assert judged(inner.run("-c", str(folder / "pytest.ini"))) == {APP}
    inner.commit()
    project.touch("app.py")  # which has the same name in the folder above
    assert inner.judged("-c", str(folder / "pytest.ini")) <= {APP}


def test_line_ends_alone_are_no_change(project):
    """As on Windows, where git writes other ones than it keeps."""
    git(project.folder, "config", "core.autocrlf", "true")
    for name in ("sql/one.sql", "sql/view.sql", "app.py", "texts.py"):
        project.write(name, FILES[name].replace("\n", "\r\n"))
    assert project.judged() == set()
    project.write("sql/one.sql", "SELECT x FROM t WHERE x > 1 -- more\r\n")
    assert project.judged() == {ONE}


def test_a_moved_file_and_one_in_another_case(project):
    git(project.folder, "mv", "sql/one.sql", "sql/Two.SQL")
    test = FILES["tests/test_sql.py"].replace("one.sql", "Two.SQL")
    project.write("tests/test_sql.py", test)
    git(project.folder, "commit", "-am", "x")
    git(project.folder, "tag", "moved")
    assert project.judged(ref="HEAD~1") == {ONE}
    project.touch("sql/Two.SQL")
    assert project.judged(ref="moved") == {ONE}


# The query is run by the test, and not by runner.py, which is code of the project.
OWN = FILES["tests/deep/test_deep.py"].replace("run(con, ", "con.execute(")


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_queries_written_in_tests_are_left_out_first(project, workers):
    project.write("tests/deep/test_deep.py", OWN)
    options = ("--duckmut-fail-under=80", *workers)
    found = project.run(*options, judge=["--duckmut"])
    assert judged(found) == set() and found.result.ret == 0
    assert "no query or view that the tests read has changed since\nmain." in found.text
    assert "Queries left out because they are written in the tests: 1 (" in found.text
    project.touch("app.py")
    found = project.run(*options, judge=["--duckmut"])
    assert judged(found) == {APP}
    assert "Only what changed since main was judged: 1 of 4 queries and views" in found.text


def test_a_change_of_queries_in_tests_alone_is_no_pass(project):
    for name in ("test_sql.py", "test_app.py", "test_texts.py", "test_view.py"):
        project.write(f"tests/{name}", "def test_nothing(): pass\n")
    project.write("tests/deep/test_deep.py", OWN)
    found = project.run("--duckmut-fail-under=80", judge=["--duckmut"])
    assert "each query that duckmut can change here is written in the\ntests." in found.text
    assert found.result.ret == pytest.ExitCode.TESTS_FAILED


def test_an_installed_copy_of_the_project_is_in_doubt(project, monkeypatch):
    """The code that ran the query is not in the repository, but it is of the project."""
    code = 'def ran(con):\n    return con.execute("SELECT y FROM t WHERE x = 2").fetchall()\n'
    text = 'Q = "SELECT y FROM t WHERE x = 2"\n'
    for folder in ("src", "lib/site-packages"):
        project.write(f"{folder}/pkg/__init__.py", "")
        project.write(f"{folder}/pkg/sql.py", text)
        project.write(
            f"{folder}/pkg/api.py", "from pkg.sql import Q\n" + code.replace(text[4:-1], "Q")
        )
    project.write("app.py", "")
    project.write(
        "tests/test_app.py", "from pkg import api\n\ndef test_app(con):\n    api.ran(con)\n"
    )
    project.write(".gitignore", FILES[".gitignore"] + "lib\n")
    project.commit()
    monkeypatch.syspath_prepend(project.folder / "lib/site-packages")
    git(project.folder, "tag", "installed")
    assert project.judged(ref="installed") == set()
    project.touch("src/pkg/api.py")
    found = project.run(ref="installed")
    assert judged(found) == {APP} and "may be the same" not in found.text
    git(project.folder, "checkout", ".")
    project.touch("other.py")  # it can be another version that is installed
    found = project.run(ref="installed")
    assert judged(found) == {APP}
    assert "1 of these may be the same as before: duckmut does not know where" in found.text


@pytest.mark.parametrize("name", ["tests/test_app.py", "tests/deep/check_more.py"])
def test_a_deleted_test_file_puts_all_in_doubt(project, name):
    """It may have been the only one that noticed a change."""
    project.write("pytest.ini", "[pytest]\npython_files = test_*.py check_*.py")
    project.write("tests/deep/check_more.py", "def test_more(con):\n    con.execute('FROM t')\n")
    project.commit()
    git(project.folder, "tag", "before")
    project.passed = 6
    assert project.judged(ref="before") == set()
    git(project.folder, "mv", name, name.replace(".py", "_2.py"))
    left = {APP} if name == "tests/test_app.py" else set()
    assert project.judged(ref="before") == left  # it has another name, and is not gone
    git(project.folder, "reset", "--hard")
    git(project.folder, "rm", name)
    project.passed = 5
    found = project.run(ref="before")
    assert judged(found) == ALL - left
    assert "may be the same as before: a test file was deleted, and duckmut does" in found.text


def test_other_deleted_files_put_nothing_in_doubt(project):
    git(project.folder, "rm", "README.md")
    project.write("other.py", "")
    project.commit()
    git(project.folder, "tag", "before")
    git(project.folder, "rm", "other.py")
    assert project.judged(ref="before") == set()


# --- errors -----------------------------------------------------------------------------


def refused(project, ref, *options):
    result = project.pytester.runpytest_subprocess("--duckmut", f"--duckmut-since={ref}", *options)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    assert "passed" not in result.stdout.str()
    return result.stderr.str()


@pytest.mark.parametrize("workers", [(), ("-n2",)])
def test_a_wrong_ref(project, workers):
    assert "ERROR: --duckmut-since: git knows no commit 'nope'\n" in refused(
        project, "nope", *workers
    )


@pytest.mark.parametrize("ref", ["", "--all", "--output=made", "-h"])
def test_a_ref_is_never_an_option(project, ref):
    assert f"{ref!r} is not the name of a commit" in refused(project, ref)
    assert not (project.folder / "made").exists()


def test_no_repository_and_no_git(project, monkeypatch):
    (project.folder / ".git").rename(project.folder / "gone")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(project.folder.parent))
    error = refused(project, "main")
    assert "--duckmut-since needs a git repository" in error and "not a git repository" in error
    monkeypatch.setenv("PATH", "")
    assert "--duckmut-since needs git, which could not be run" in refused(project, "main")


def test_no_commit_in_common(project):
    git(project.folder, "checkout", "--orphan", "alone")
    project.touch("app.py")  # or it would be the same commit as that of main
    project.commit()
    error = refused(project, "main")
    assert "'main' and HEAD have no commit in common\n" in error
    assert "fetch-depth" not in error


def test_a_shallow_clone_says_what_to_do(project):
    git(project.folder, "checkout", "-b", "mine")
    project.touch("app.py")
    project.commit()
    git(project.folder, "checkout", "main")
    project.touch("texts.py")
    project.commit()
    clone = project.folder.parent / "clone"
    shutil.rmtree(clone, ignore_errors=True)
    address = project.folder.as_uri()
    git(project.folder, "clone", "--depth=1", "--branch=mine", address, str(clone))
    try:
        os.chdir(clone)
        error = refused(project, "origin/main")
        assert "git knows no commit 'origin/main'" in error and "`fetch-depth: 0`" in error
        git(clone, "fetch", "--depth=1", "origin", "main:refs/remotes/origin/main")
        error = refused(project, "origin/main")
        assert "have no commit in common" in error and "`fetch-depth: 0`" in error
        git(clone, "fetch", "--unshallow", "origin")
        found = project.pytester.runpytest_subprocess("--duckmut", "--duckmut-since=origin/main")
        found.assert_outcomes(passed=5)
    finally:
        os.chdir(project.folder)


# --- the parts --------------------------------------------------------------------------


def test_the_stack_is_only_noted_when_asked_for(pytester, monkeypatch):
    noted = []
    monkeypatch.setattr(Origins, "note", lambda self, texts: noted.append(texts))
    pytester.makepyfile('import duckdb\n\ndef test_it():\n    duckdb.sql("SELECT 1")')
    pytester.runpytest_inprocess(*JUDGE).assert_outcomes(passed=1)
    assert not noted


def test_what_is_installed_is_not_the_project(tmp_path, monkeypatch):
    git(tmp_path, "init")
    git(tmp_path, "commit", "--allow-empty", "-m", "x")
    monkeypatch.setattr("sys.prefix", str(tmp_path / "env"))
    since = Since("HEAD", tmp_path, [], [])
    assert since.within(tmp_path / "Src" / "a.py") == "src/a.py"
    assert since.within("a.py") == "a.py"  # as Python has it, if the path to a module is relative
    installed = ["env/bin/pytest", "venv/lib/python3/site-packages/a.py", "<string>", "../a.py"]
    assert [since.within(tmp_path / path) for path in installed if path[0] != "<"] == [None] * 3
    assert since.within("<string>") is None and since.within(threading.__file__) is None


def test_the_project_can_be_below_the_prefix(tmp_path, monkeypatch):
    """As in a container, with the project in /usr/src and Python in /usr."""
    git(tmp_path, "init")
    git(tmp_path, "commit", "--allow-empty", "-m", "x")
    monkeypatch.setattr("sys.prefix", str(tmp_path.parent))
    assert Since("HEAD", tmp_path, [], []).within(tmp_path / "a.py") == "a.py"


def test_which_deleted_files_had_tests(tmp_path):
    project = tmp_path / "test_top" / "one"
    project.mkdir(parents=True)
    git(tmp_path, "init")
    git(tmp_path, "commit", "--allow-empty", "-m", "x")
    since = Since("HEAD", project, [], [])
    patterns = ["Check_*.py", "unit/*.py"]
    for name in ("check_a.py", "deep/check_a.py", "conftest.py", "a/unit/b.py"):
        assert since.is_test(f"test_top/one/{name}", patterns), name
    for name in ("one/other.py", "one/check_a.sql", "two/check_a.py", "conftest.py"):
        assert not since.is_test(f"test_top/{name}", patterns), name


def test_a_submodule_is_one_change():
    since = SimpleNamespace(changed={"lib/sub"})
    assert Since.did_change(since, "lib/sub/a.py")
    assert not Since.did_change(since, "lib/subs/a.py")
    assert not Since.did_change(since, "lib/a.py")


def test_results_are_the_same_with_the_stack_noted(pytester):
    """Also a query that reads a Python variable, whose name DuckDB looks up in the stack."""
    test = """
    import duckdb

    def test_it():
        rel = duckdb.sql("SELECT 5 AS x")
        assert duckdb.sql("SELECT x FROM rel WHERE x > 4").fetchall() == [(5,)]
    """
    pytester.makeini("[pytest]")
    pytester.makepyfile(test)
    git(pytester.path, "init")
    git(pytester.path, "commit", "--allow-empty", "-m", "x")
    result = pytester.runpytest_inprocess(*JUDGE, "--duckmut-since=HEAD")
    result.assert_outcomes(passed=1)
    assert duckdb.sql("SELECT 1").fetchall() == [(1,)]
