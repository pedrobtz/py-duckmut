"""Use the installed package as a stranger to its source would. CI runs this on the wheel.

It must be copied out of the repository first, and run with the Python that has the wheel.
"""

import json
import subprocess
import sys
import tempfile
from importlib.metadata import distribution
from pathlib import Path

import pytest_duckmut

SUITE = """
import duckdb

def test_totals():
    con = duckdb.connect()
    con.execute("CREATE TABLE t (x INTEGER)")
    con.execute("INSERT INTO t VALUES (1), (2)")
    con.execute("CREATE VIEW v AS SELECT x FROM t WHERE x > 1")
    assert con.execute("FROM v").fetchall() == [(2,)]
"""
EXPECTED = {
    "drop WHERE": "killed",
    "> -> >=": "killed",
    "> -> =": "killed",
    "1 -> 2": "killed",
}


def main() -> None:
    package = Path(pytest_duckmut.__file__).parent
    assert "site-packages" in package.parts, f"this is not an installed package: {package}"
    names = {str(file) for file in distribution("pytest-duckmut").files}
    assert "pytest_duckmut/py.typed" in names
    assert not [name for name in names if name.startswith(("tests", "layer_a"))]
    for workers in ([], ["-n2"]):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "test_it.py").write_text(SUITE, encoding="utf-8")
            options = ["--duckmut", "--duckmut-json=out.json", "--duckmut-fail-under=100"]
            command = [sys.executable, "-m", "pytest", *options, *workers]
            subprocess.run(command, cwd=folder, check=True)
            found = json.loads(Path(folder, "out.json").read_text(encoding="utf-8"))
        (view,) = [entry for entry in found["recorded"] if entry["view"] == "main.v"]
        assert {m["change"]: m["verdict"] for m in view["mutants"]} == EXPECTED


if __name__ == "__main__":
    main()
