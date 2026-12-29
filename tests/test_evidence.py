"""The rules against what Stage 0 found, which was judged before there were rules."""

import json
import re
from collections import Counter
from functools import cache

import duckdb
import pytest

from layer_a import stage11
from layer_a.queries import LATER, every_mutant
from layer_a.run import RESULTS
from layer_a.wowperf import FOLDER, changes, differs
from pytest_duckmut.mutate import OFF_BY_DEFAULT, mutants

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


def test_stage_11s_sample():
    """Its example data shows each change that is not equivalent, and the gate holds for what is on."""
    labels = json.loads((stage11.FOLDER / "labels.json").read_text("utf-8"))
    assert [
        x["id"] for x in labels if bool(x["witness"]) == (x["maintainer"] == "equivalent")
    ] == []
    assert [x["id"] for x in labels if x["witness"] and not stage11.differs(x)] == []
    counts = Counter((x["operator"], x["maintainer"]) for x in labels)
    assert counts == {
        ("column_swap", "hole"): 22,
        ("column_swap", "neither"): 2,
        ("column_swap", "equivalent"): 1,
        ("text", "hole"): 23,
        ("text", "equivalent"): 2,
        ("order_reverse", "hole"): 6,
        ("order_reverse", "neither"): 19,
    }


def test_stage_11s_sample_with_the_operators_of_now():
    """`order_reverse` was split after the labels: the ORDER BY of a query has its own name now."""
    labels = json.loads((stage11.FOLDER / "labels.json").read_text("utf-8"))
    made = {}
    for label in labels:
        change = stage11.changes()[label["id"]]
        con = stage11.database(change["project"])
        if change["original"] not in made:
            found = mutants(con, change["original"], off=())
            made[change["original"]] = {m.sql: m for m in found}
        label["now"] = made[change["original"]][change["mutant"]]
    moved = [x for x in labels if x["now"].operator != x["operator"]]
    assert {(x["operator"], x["now"].operator) for x in moved} == {
        ("order_reverse", "query_order_reverse")
    }
    assert Counter(x["maintainer"] for x in moved) == {"hole": 1, "neither": 16}
    assert {x["now"].name == x["id"] for x in labels if x not in moved} == {True}
    for operator, holes, equivalent, read in (
        ("column_swap", 22, 1, 25),
        ("text", 23, 2, 25),
        ("order_reverse", 5, 0, 8),
    ):
        of = Counter(x["maintainer"] for x in labels if x["now"].operator == operator)
        assert (of["hole"], of["equivalent"], of.total()) == (holes, equivalent, read)
        assert operator not in OFF_BY_DEFAULT
        assert equivalent / read < 1 / 4 and holes / read >= 1 / 3
    assert "query_order_reverse" in OFF_BY_DEFAULT


def test_the_verdicts_of_stage_11():
    lines = (stage11.FOLDER / "verdicts.jsonl").read_text("utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    survived = Counter((r["operator"], r["project"]) for r in rows if r["verdict"] == "survived")
    assert survived == {
        ("column_swap", "sydney-bus-reliability"): 99,
        ("column_swap", "wowperf"): 42,
        ("text", "sydney-bus-reliability"): 22,
        ("text", "wowperf"): 21,
        ("order_reverse", "sydney-bus-reliability"): 8,
        ("order_reverse", "wowperf"): 91,
    }
    assert len(rows) == 369 + 240 + 106 + 108 + 31 + 148
    assert {*stage11.changes()} <= {r["mutant"] for r in rows if r["verdict"] == "survived"}
