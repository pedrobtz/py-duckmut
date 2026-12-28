"""The `dbt` query set: a public dbt project's models, with its own unit tests.

https://github.com/Ddscully/dlt-dbt-duckdb-evidence (MIT), at commit
fc34d3bd4fed44fc1ec3491ef6c086847bc18471. dbt runs once, not per mutant: this
reads the SQL dbt compiled for each unit test, with its fixtures and its expected
rows. To make those files, in a directory W, with the project cloned to W/src:

    uv venv --python 3.13 W/venv
    uv pip install --python W/venv dbt-core==1.12.4 dbt-duckdb==1.11.1 duckdb==2.0.1
    # load layer_a/dbt_raw.sql into W/lakehouse.duckdb, and write W/profiles.yml:
    # profile modern_data_stack, type duckdb, path W/warehouse.duckdb, and
    # W/lakehouse.duckdb attached as `lakehouse`
    dbt deps
    dbt seed --full-refresh
    dbt run --empty --full-refresh
    dbt test --select test_type:unit

each with --project-dir W/src/dbt --profiles-dir W, and the last three with
--target-path W/target. Then set DUCKMUT_DBT_TARGET to W/target.

    uv run python -m layer_a.dbt_set [TARGET]   # compare this harness with dbt
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

import duckdb

from layer_a.nullness import Known
from layer_a.queries import CONFIG, Query, RowTest, outcome, row_query

TARGET = Path(os.environ.get("DUCKMUT_DBT_TARGET", "work/dbt/target"))
INPUT = re.compile(r"\s*,?\s*__dbt__cte__(\w+) as \(")
TOKEN = re.compile(r"'(?:[^']|'')*'|\"[^\"]*\"|--[^\n]*|/\*.*?\*/|[()]", re.S)


@dataclass(frozen=True)
class UnitTest:
    model: str
    sql: str  # the model as compiled for this test, reading real table names
    test: RowTest


def closing(sql: str, start: int) -> int:
    """Where the parenthesis opened just before `start` closes."""
    depth = 1
    for token in TOKEN.finditer(sql, start):
        depth += {"(": 1, ")": -1}.get(token[0], 0)
        if depth == 0:
            return token.start()
    raise ValueError("unbalanced parentheses")


def split(code: str) -> tuple[dict[str, str], str]:
    """A compiled unit test's inputs, and the model without them."""
    start = re.search(r"\bwith(?=\s+__dbt__cte__)", code)
    if not start:
        raise ValueError("no fixtures in this unit test")
    inputs, at = {}, start.end()
    while found := INPUT.match(code, at):
        end = closing(code, found.end())
        inputs[found[1]] = code[found.end() : end]
        at = end + 1
    rest = code[at:].lstrip()
    rest = f"with {rest[1:].lstrip()}" if rest.startswith(",") else rest
    return inputs, code[: start.start()] + rest


class Project:
    def __init__(self, target: Path) -> None:
        self.target = target
        self.manifest = json.loads((target / "manifest.json").read_text("utf-8"))
        results = json.loads((target / "run_results.json").read_text("utf-8"))["results"]
        self.results = {r["unique_id"]: r for r in results}
        # What dbt calls each input of a unit test, and the table it stands for.
        self.nodes = {}
        for node in self.manifest["nodes"].values():
            if node["resource_type"] in ("model", "seed", "snapshot"):
                self.nodes[node["name"]] = node
        for node in self.manifest["sources"].values():
            self.nodes[f"{node['source_name']}__{node['name']}"] = node

    def table(self, name: str) -> str:
        node = self.nodes[name]
        return f"{node['schema']}.{node.get('alias') or node['identifier']}"

    def column_tests(self, name: str) -> dict[str, list[str]]:
        """The dbt tests on each column that hold for every row."""
        found: dict[str, list[str]] = {}
        for test in self.manifest["nodes"].values():
            about = test.get("attached_node") == self.nodes[name]["unique_id"]
            if test["resource_type"] != "test" or not about or not test["column_name"]:
                continue
            meta, where = test["test_metadata"], test["config"].get("where")
            if meta and not where:
                given = {
                    k: v for k, v in meta["kwargs"].items() if k not in ("column_name", "model")
                }
                text = meta["name"] + (f" {json.dumps(given)}" if given else "")
                found.setdefault(test["column_name"].lower(), []).append(text)
        return {column: sorted(tests) for column, tests in found.items()}

    def expected(self, name: str) -> tuple[tuple[str, ...], str]:
        """The columns a unit test checks, and dbt's SQL for the rows it expects."""
        (path,) = self.target.glob(f"run/**/{name}.sql")
        sql = path.read_text("utf-8").partition("dbt_internal_unit_test_expected as (")[2]
        columns, _, rest = sql.partition(", 'expected' as")
        rows = rest.partition("from (")[2].rpartition(") _dbt_internal_unit_test_expected")[0]
        return tuple(re.findall(r'"([^"]+)"', columns)), rows

    def model_sql(self, code: str) -> tuple[dict[str, str], str]:
        """A compiled unit test's inputs, and the model reading tables in their place."""
        inputs, sql = split(code)
        for name in inputs:
            sql = re.sub(rf"\b__dbt__cte__{name}\b", self.table(name), sql)
        return inputs, sql

    def unit_tests(self) -> list[UnitTest]:
        found = []
        with duckdb.connect(config=CONFIG) as con:
            for key, unit in self.manifest["unit_tests"].items():
                result = self.results[key]
                inputs, sql = self.model_sql(result["compiled_code"])
                setup = ""
                for name, rows in inputs.items():
                    table = self.table(name)
                    setup += f"CREATE SCHEMA IF NOT EXISTS {table.partition('.')[0]};\n"
                    setup += f"CREATE TABLE {table} AS {rows};\n"
                columns, rows = self.expected(unit["name"])
                expected = con.execute(rows).fetchall()
                shown = "\n".join(
                    "\n".join([f"-- {g['input']}", *map(json.dumps, g["rows"] or ["(no rows)"])])
                    for g in unit["given"]
                )
                shown += "\n-- a column that a row leaves out is NULL"
                variables = (unit.get("overrides") or {}).get("vars")
                if variables:
                    shown += f"\n-- the query is compiled with {json.dumps(variables)}"
                test = RowTest(unit["name"], setup, expected, columns=columns, shown=shown)
                found.append(UnitTest(unit["model"], sql, test))
        return found

    def tables(self, unit: UnitTest) -> tuple[str, Known]:
        """The query's tables, for a reader and for nullness.py."""
        text, known = "", {}
        words = set(re.findall(r"\w+", unit.sql.lower()))
        with duckdb.connect() as con:
            con.execute(unit.test.fixtures)
            for name in split(self.results_of(unit)["compiled_code"])[0]:
                table, tests = self.table(name), self.column_tests(name)
                lines = []
                known[table.lower()] = {}
                for column, kind, *_ in con.execute(f"DESCRIBE {table}").fetchall():
                    mine = tests.get(column.lower(), [])
                    known[table.lower()][column.lower()] = (
                        "dbt not_null test" if "not_null" in mine else ""
                    )
                    if column.lower() in words:
                        note = f" -- dbt tests: {', '.join(mine)}" if mine else ""
                        lines.append(f"    {column} {kind},{note}\n")
                text += f"CREATE TABLE {table} (\n{''.join(lines)});\n"
        return text + "-- columns the query does not name are left out\n", known

    def results_of(self, unit: UnitTest) -> dict:
        return next(r for k, r in self.results.items() if k.endswith(f".{unit.test.name}"))


def load() -> list[Query]:
    project = Project(TARGET)
    models: dict[str, list[UnitTest]] = {}
    for unit in project.unit_tests():
        models.setdefault(unit.model, []).append(unit)
    queries = []
    for model, units in sorted(models.items()):
        # Tests that override a dbt variable compile to other SQL. Show the most common.
        sql = Counter(u.sql for u in units).most_common(1)[0][0]
        tests = [u.test if u.sql == sql else replace(u.test, own_sql=u.sql) for u in units]
        schema, known = project.tables(units[0])
        queries.append(row_query("dbt", model, sql, schema, tests, known=known))
    return queries


def main(argv: list[str]) -> int:
    """Compare each unit test's outcome here with dbt's, for TARGET or for a changed copy.

    A changed copy is judged by TARGET's fixtures and expected rows, so that only
    the models may differ.
    """
    ours = {"pass": "passed", "fail": "killed", "error": "error"}
    good = Project(TARGET)
    other = Project(Path(argv[0])) if argv else good
    counts, disagree = Counter(), 0
    for unit in good.unit_tests():
        # dbt's results leave out the SQL of a test that ends in an error.
        (path,) = other.target.glob(f"compiled/**/{unit.test.name}.sql")
        _, sql = good.model_sql(path.read_text("utf-8"))
        status = other.results_of(unit)["status"]
        with duckdb.connect(config=CONFIG) as con:
            con.execute(unit.test.fixtures)
            got = outcome(partial(unit.test.check, con, sql))
        counts[f"dbt {status}, here {got}"] += 1
        if ours[status] != got:
            disagree += 1
            print(f"DISAGREE {unit.test.name}: dbt {status}, here {got}")
    print(dict(counts))
    return int(disagree > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
