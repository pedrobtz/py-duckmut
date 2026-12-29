"""The rules against what Stage 0 found, which was judged before there were rules."""

import json
import re
from collections import Counter
from functools import cache

import duckdb
import pytest

from layer_a.queries import LATER, every_mutant
from layer_a.run import RESULTS
from layer_a.wowperf import FOLDER, changes, differs
from pytest_duckmut.mutate import OFF_BY_DEFAULT, mutants

pytestmark = pytest.mark.skipif(duckdb.__version__ < "2", reason="Layer A needs DuckDB 2.x")

# Survivors: all, refused by a rule, off by default, still there.
SURVIVORS = {
    "dbt": (330, 31, 97, 202),
    "public": (436, 56, 58, 322),
    "tpch": (274, 97, 8, 169),
}
# Those labelled equivalent that are still there. No constraint or query text rules
# them out: two rest on another model or a dbt test, one on two joins together.
STILL_THERE = {"3d65dd0db956", "ce80829cfd26", "9b89850c840f"}


@cache
def judged(set_):
    """Each row of a set's results, with what now becomes of its mutant."""
    lines = (RESULTS / f"{set_}.jsonl").read_text("utf-8").splitlines()
    results = [json.loads(line) for line in lines]
    queries = json.loads((RESULTS / f"{set_}.queries.json").read_text("utf-8"))
    remade = []
    for name, query in queries.items():
        with duckdb.connect() as con:
            # Tables only: the views need an extension, and declare nothing.
            for table in re.findall(r"^CREATE TABLE .*?;$", query["schema"], re.M | re.S):
                schema = re.match(r"CREATE TABLE (\w+)\.", table)
                if schema:
                    con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema[1]}")
                con.execute(table)
            by_rules = {m.name for m in mutants(con, query["sql"], off=LATER)}
            now = {m.name for m in mutants(con, query["sql"], off=(*OFF_BY_DEFAULT, *LATER))}
            for m in every_mutant(con, query["sql"]):
                off = "off" if m.name in by_rules else "refused"
                remade.append((name, m, "kept" if m.name in now else off))
            assert now <= {m.name for _, m, _ in remade}
    return results, remade


@pytest.mark.parametrize("set_", SURVIVORS)
def test_stage_0s_mutants_can_still_be_made(set_):
    results, remade = judged(set_)
    keys = ("query", "mutant", "family", "operator", "change", "line")
    assert [tuple(r[k] for k in keys) for r in results] == [
        (query, m.name, m.family, m.operator, m.change, m.line) for query, m, _ in remade
    ]
    for row, (_, mutant, _) in zip(results, remade, strict=True):
        assert row.get("mutant_sql", mutant.sql) == mutant.sql


@pytest.mark.parametrize("set_", SURVIVORS)
def test_no_mutant_that_a_test_noticed_is_refused(set_):
    results, remade = judged(set_)
    refused = [r for r, (_, _, now) in zip(results, remade, strict=True) if now == "refused"]
    assert refused
    assert {r["verdict"] for r in refused} <= {"survived", "equivalent", "invalid"}


@pytest.mark.parametrize("set_", SURVIVORS)
def test_the_survivors_that_are_left(set_):
    results, remade = judged(set_)
    now = Counter(
        now for r, (_, _, now) in zip(results, remade, strict=True) if r["verdict"] == "survived"
    )
    assert (now.total(), now["refused"], now["off"], now["kept"]) == SURVIVORS[set_]


def test_no_label_but_equivalent_is_refused():
    labels = json.loads((RESULTS / "labels.json").read_text("utf-8"))
    now = {m.name: now for set_ in SURVIVORS for _, m, now in judged(set_)[1]}
    counts = Counter((label["maintainer"], now[label["id"]]) for label in labels)
    assert counts["hole", "refused"] == counts["neither", "refused"] == 0
    assert (counts["equivalent", "refused"], counts["equivalent", "off"]) == (6, 2)
    left = {x["id"] for x in labels if x["maintainer"] == "equivalent" and now[x["id"]] == "kept"}
    assert left == STILL_THERE


def test_stage_4s_sample():
    """Its example data shows each change that is not equivalent, and its gate holds."""
    labels = json.loads((FOLDER / "labels.json").read_text("utf-8"))
    assert Counter(x["maintainer"] for x in labels) == {"hole": 35, "equivalent": 13, "neither": 2}
    assert [
        x["id"] for x in labels if bool(x["witness"]) == (x["maintainer"] == "equivalent")
    ] == []
    assert [x["id"] for x in labels if x["witness"] and not differs(x)] == []
    left = Counter(x["maintainer"] for x in labels if x["operator"] not in OFF_BY_DEFAULT)
    assert left == {"hole": 35, "equivalent": 8, "neither": 1}
    assert left["equivalent"] / left.total() < 1 / 4


@cache
def wowperf():
    """The verdict of each judged mutant of the sample's queries, and those a rule refuses.

    The other judged queries were not stored: 168 of the 240 mutants can be made again.
    """
    lines = (FOLDER / "verdicts.jsonl").read_text("utf-8").splitlines()
    verdicts = {row["mutant"]: row["verdict"] for row in map(json.loads, lines)}
    found, kept = {}, set()
    with duckdb.connect() as con:
        con.execute((FOLDER / "schema.sql").read_text("utf-8"))
        for sql in {change["original"] for change in changes().values()}:
            found |= {m.name: m for m in mutants(con, sql, off=(), rules=False)}
            kept |= {m.name for m in mutants(con, sql, off=())}
    return {name: verdicts[name] for name in found if name in verdicts}, {*found} - kept


def test_the_rules_on_stage_4s_sample():
    verdicts, refused = wowperf()
    assert Counter(verdicts.values()) == {"survived": 117, "killed": 50, "invalid": 1}
    assert {verdicts[name] for name in refused if name in verdicts} == {"survived"}
    labels = json.loads((FOLDER / "labels.json").read_text("utf-8"))
    assert {x["id"] for x in labels} <= {*verdicts}
    now = {x["number"]: x["maintainer"] for x in labels if x["id"] in refused}
    # Of the other joins that are equivalent, 1 and 9 compare values whose types only the
    # caller knows, 13 is dropped by another SELECT, and 41 by the project's own code.
    assert now == {7: "equivalent", 18: "equivalent"}
