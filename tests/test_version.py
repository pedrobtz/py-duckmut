import duckdb
import pytest

from layer_a.mutate import mutants


def test_an_older_duckdb_is_refused_by_name(monkeypatch):
    monkeypatch.setattr(duckdb, "__version__", "1.5.6")
    with duckdb.connect() as con, pytest.raises(RuntimeError, match=r"needs DuckDB 2\.0.*1\.5\.6"):
        mutants(con, "SELECT 1")
