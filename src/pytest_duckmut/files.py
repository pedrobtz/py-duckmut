"""The plans of queries that read CSV or Parquet files, which DuckDB cannot write out.

Each file is read from an empty table with its columns instead, on a second connection to
the test's database. That one has the same tables, macros and extensions, and only it
sees what is created on it. If two queries get one plan there, they give the same rows
whatever is in the files. Whatever may mean something else there is an error, and then no
mutant is called equivalent.
"""

from __future__ import annotations

import json
import re
from pathlib import PurePath
from types import SimpleNamespace
from typing import Any

import duckdb

from pytest_duckmut.columns import Table
from pytest_duckmut.record import Catalog, Recorder, View, write_out
from pytest_duckmut.tree import ROOT, bare, get, means_cte, parse, replaced, unparse, walk

READERS = ("read_csv", "read_csv_auto", "read_parquet", "parquet_scan")
FILE = re.compile(r"\.(?:csv|tsv|parquet)(?:\.\w+)?$", re.I)
# Columns that a file has although `*` does not show them, and one that only a table has.
HIDDEN = {"filename", "file_row_number", "file_index", "rowid"}

SETTINGS = "SELECT name, value FROM duckdb_settings() ORDER BY name"
VARIABLES = "SELECT name FROM duckdb_variables()"
FUNCTIONS = (
    "SELECT database_name, schema_name, function_name, parameters, macro_definition"
    " FROM duckdb_functions() WHERE NOT internal ORDER BY ALL"
)


class Files:
    """A connection on which each file that a query reads is an empty table."""

    def __init__(self, recorder: Recorder, original: duckdb.DuckDBPyConnection) -> None:
        self.recorder = recorder
        self.connection = recorder.cursor(original)
        self.con = SimpleNamespace(execute=self.execute)
        self.stand_ins: dict[str, tuple[str, set[str]]] = {}  # name and columns, by what reads it
        self.bodies: dict[Table, tuple[dict, View] | None] = {}

    def execute(self, sql: str, values: Any = None) -> duckdb.DuckDBPyConnection:
        return self.recorder.execute(self.connection, sql, values)

    def match(self, test: Any, catalog: Catalog) -> None:
        """Make names and settings mean what they do on the test's connection."""
        self.catalog = catalog
        theirs, ours = (dict(con.execute(SETTINGS).fetchall()) for con in (test, self.con))
        for name, value in theirs.items():
            if ours[name] != value:
                quoted = str(value).replace("'", "''")
                self.execute(f"SET {name} = '{quoted}'")
        if (
            dict(self.execute(SETTINGS).fetchall()) != theirs
            or self.execute(FUNCTIONS).fetchall() != test.execute(FUNCTIONS).fetchall()
            or test.execute(VARIABLES).fetchall()
            or self.recorder.catalog(self.connection, True) is not catalog
        ):
            raise ValueError("the test's connection has something of its own")

    def text(self, sql: str) -> str:
        """The query on empty tables in place of files, also where views read them."""
        tree = parse(self.recorder.own, sql)
        if not self.put(tree):
            raise ValueError("it is not a file that keeps DuckDB from giving the plan")
        used = set()
        for _, node in walk(tree):
            for name in (*node.get("column_names", ()), *node.get("using_columns", ())):
                used.add(name.lower())
        for _, columns in self.stand_ins.values():
            if used & HIDDEN - columns:
                raise ValueError("it reads a hidden column")
        return unparse(self.recorder.own, tree)

    def put(self, tree: dict, home: tuple[str, str] | None = None) -> bool:
        """Put the empty tables in a query, or in a view of the schema `home`."""
        found = False
        for path, node in list(walk(tree)):
            alias = ""
            if node.get("type") == "TABLE_FUNCTION":
                name = node["function"]["function_name"]
                alias = name if name in READERS else ""
            elif node.get("type") == "BASE_TABLE":
                name = node["qualified_name"]["path"]
                if len(name) == 1 and means_cte(tree, path, name[0]):
                    continue
                if self.catalog.find(tuple(name), home) is None:
                    if len(name) > 1 or not FILE.search(name[0]):
                        raise ValueError(f"no table {name}")
                    glob = any(c in name[0] for c in "*?[")
                    alias = name[0] if glob else PurePath(name[0]).name.partition(".")[0]
            if alias:
                get(tree, path[:-1])[path[-1]] = self.stand_in(node, alias)
                found = True
        return write_out(self.recorder.own, tree, self.catalog, home, self.body) or found

    def body(self, key: Table) -> tuple[dict, View] | None:
        """A view's SELECT if it reads a file."""
        if key not in self.bodies:
            view = self.catalog.views[key]
            tree = parse(self.recorder.own, view.sql)
            self.bodies[key] = (get(tree, ROOT), view) if self.put(tree, key[:2]) else None
        return self.bodies[key]

    def stand_in(self, node: dict, alias: str) -> dict:
        """The empty table in place of what reads a file, the same for the same call."""
        alone = {**node, "alias": "", "sample": None, "column_name_alias": []}
        key = json.dumps(bare(alone))
        own = self.recorder.own
        if key not in self.stand_ins:
            name = f"_duckmut_{len(self.stand_ins) + 1}"
            query = parse(own, f'SELECT "{alias}".* FROM t')  # an error if that is not its alias
            query = unparse(own, replaced(query, (*ROOT, "from_table"), alone))
            self.execute(f"CREATE TEMP TABLE {name} AS {query} LIMIT 0")
            columns, made = (
                [row[:2] for row in self.execute(f"DESCRIBE {q}").fetchall()]
                for q in (query, f"FROM temp.main.{name}")
            )
            if columns != made:
                raise ValueError("a table cannot have the columns of the file")
            self.stand_ins[key] = name, {column.lower() for column, _ in columns}
        name, _ = self.stand_ins[key]
        new = get(parse(own, f"FROM temp.main.{name}"), (*ROOT, "from_table"))
        kept = {key: node[key] for key in ("sample", "column_name_alias")}
        return {**new, **kept, "alias": node["alias"] or alias}

    def close(self) -> None:
        self.connection.close()
