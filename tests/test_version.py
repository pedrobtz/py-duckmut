import tomllib
from pathlib import Path

import duckdb
import pytest

from pytest_duckmut.mutate import mutants
from pytest_duckmut.tree import LOWEST, too_old


@pytest.mark.parametrize("version", ["1.5.6", "2.0.0"])
def test_an_older_duckdb_is_refused_by_name(monkeypatch, version):
    monkeypatch.setattr(duckdb, "__version__", version)
    message = f"needs DuckDB 2.0.1 or newer, this is {version}"
    with duckdb.connect() as con, pytest.raises(RuntimeError, match=message):
        mutants(con, "SELECT 1")


@pytest.mark.parametrize("version", ["2.0.1", "2.0.10", "2.1.0.dev5", "2.1.0rc1", "3.0"])
def test_the_lowest_duckdb_and_newer_ones_are_accepted(monkeypatch, version):
    monkeypatch.setattr(duckdb, "__version__", version)
    assert too_old() is None


def test_the_bound_is_the_one_that_pip_reads():
    project = tomllib.loads(Path(__file__).parents[1].joinpath("pyproject.toml").read_text("utf-8"))
    assert f"duckdb>={LOWEST}" in project["project"]["dependencies"]
