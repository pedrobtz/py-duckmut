"""The dbt adapter, on a hand-made target directory in dbt's layout."""

import json

import pytest

from layer_a import dbt_set
from layer_a.dbt_set import Project, load, main, split
from layer_a.run import run_query

pytestmark = pytest.mark.usefixtures("con")  # skips on DuckDB 1.x

# As dbt compiles a unit test: its inputs become the first CTEs of the model.
FIXTURE = """
-- Fixture for stg
select cast(1 as INTEGER) as "id", cast(5 as INTEGER) as "n", cast('a)) -- (' as VARCHAR) as "s"
union all
select cast(2 as INTEGER) as "id", cast(null as INTEGER) as "n", cast(null as VARCHAR) as "s"
"""
MODEL = "big as (select id, n from __dbt__cte__stg where n > 3)\nselect id, n, 9 as extra from big"
RUN = """create table x as (with dbt_internal_unit_test_actual as (select 1),
dbt_internal_unit_test_expected as (
  select "id", 'expected' as "actual_or_expected"
  from ( select cast({id} as INTEGER) as "id" ) _dbt_internal_unit_test_expected
) select 1)"""


def compiled(model):
    return f"-- a comment\nwith  __dbt__cte__stg as ({FIXTURE}), {model}"


def write_target(where, model=MODEL, status="pass", expected=1):
    def column_test(name, column, **config):
        return {
            "resource_type": "test", "name": f"{name}_{column}", "attached_node": "model.p.stg",
            "column_name": column, "test_metadata": {"name": name, "kwargs": {"column_name": column}},
            "config": config,
        }  # fmt: skip

    nodes = {
        "model.p.stg": {
            "resource_type": "model", "name": "stg", "schema": "staging", "alias": "stg",
            "unique_id": "model.p.stg",
        },
        "test.p.a": column_test("not_null", "id"),
        "test.p.b": column_test("not_null", "n", where="id > 1"),
    }  # fmt: skip
    unit = {
        "name": "keeps_big", "model": "m", "overrides": {"vars": {"v": 1}},
        "given": [{"input": "ref('stg')", "rows": [{"id": 1, "n": 5}, {"id": 2}]}],
    }  # fmt: skip
    manifest = {"nodes": nodes, "sources": {}, "unit_tests": {"unit_test.p.m.keeps_big": unit}}
    result = {"unique_id": "unit_test.p.m.keeps_big", "status": status}
    # dbt keeps no SQL in its results for a test that ends in an error.
    result["compiled_code"] = None if status == "error" else compiled(model)
    files = {
        "manifest.json": json.dumps(manifest),
        "run_results.json": json.dumps({"results": [result]}),
        "compiled/p/m.yml/keeps_big.sql": compiled(model),
        "run/p/m.yml/keeps_big.sql": RUN.format(id=expected),
    }
    for name, text in files.items():
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text(text, "utf-8")
    return where


@pytest.fixture
def target(tmp_path, monkeypatch):
    where = write_target(tmp_path / "good")
    monkeypatch.setattr(dbt_set, "TARGET", where)
    return where


def test_the_fixtures_are_split_from_the_model():
    assert split(compiled(MODEL)) == ({"stg": FIXTURE}, f"-- a comment\nwith {MODEL}")
    assert split(f"with __dbt__cte__stg as ({FIXTURE}) select 1")[1] == "select 1"


def test_a_model_becomes_a_query_with_dbts_tests_and_facts(target):
    (query,) = load()
    assert query.name == "m"
    assert "from staging.stg where" in query.sql
    assert query.known == {"staging.stg": {"id": "dbt not_null test", "n": "", "s": ""}}
    assert "    id INTEGER, -- dbt tests: not_null\n    n INTEGER,\n);" in query.schema
    (test,) = query.tests
    assert '{"id": 1, "n": 5}' in test.fixtures
    assert 'compiled with {"v": 1}' in test.fixtures
    assert test.expected.startswith("(id)\n(1)\n")
    found = {r["change"]: r["verdict"] for r in run_query(query)}
    assert (found["> -> ="], found["> -> >="]) == ("killed", "survived")


def test_the_comparison_agrees_with_dbt_or_says_where_it_does_not(target, tmp_path, capsys):
    assert main([]) == 0
    broken = MODEL.replace("n > 3", "n > 5")
    assert main([str(write_target(tmp_path / "broken", broken, "fail"))]) == 0
    cast = MODEL.replace("n > 3", "cast('x' as int) > n")
    assert main([str(write_target(tmp_path / "error", cast, "error"))]) == 0
    assert "DISAGREE" not in capsys.readouterr().out
    assert main([str(write_target(tmp_path / "wrong", broken, "pass"))]) == 1
    assert "DISAGREE keeps_big: dbt pass, here killed" in capsys.readouterr().out


def test_the_rows_dbt_expects_are_read_from_what_it_ran(target):
    assert Project(target).expected("keeps_big") == (
        ("id",),
        ' select cast(1 as INTEGER) as "id" ',
    )
