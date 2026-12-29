"""Where a column comes from, and whether a declared constraint keeps it from being NULL.

"Never NULL" is only said when the declarations imply it. Whatever is not
understood, such as a view, a computed column or a table function, may be NULL.
Constraints are read from the catalog, never rows from a table.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Iterator
from typing import Any, NamedTuple

from pytest_duckmut.tree import Path_, get

Table = tuple[str, str, str]  # database, schema, name; in lower case, as all names here
Columns = dict[str, bool]  # each column, and whether it is never NULL
Ask = Callable[[str], list[tuple[Any, ...]]]  # runs a query on the catalog


class ForeignKey(NamedTuple):
    table: Table  # the one referred to
    pairs: frozenset[tuple[str, str]]  # (column, the column it refers to)


class Found(NamedTuple):
    source: Path_ | None  # the table in the FROM clause; None if USING merged several
    column: str
    never_null: bool


UNKNOWN = Found(None, "", False)

# Types whose equal values are equal in every collation; a key on text need not be unique
# for an ORDER BY that ignores case.
KEY_TYPES = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UTINYINT", "USMALLINT",
             "UINTEGER", "UBIGINT", "UHUGEINT", "DECIMAL", "DATE", "TIME", "UUID", "BOOLEAN")  # fmt: skip


class Schema:
    """The tables and views of a connection, with their declared constraints."""

    def __init__(self, ask: Ask) -> None:
        self.tables: dict[Table, Columns] = {}
        self.foreign_keys: dict[Table, list[ForeignKey]] = {}
        self.keys: dict[Table, list[frozenset[str]]] = {}  # columns with no value twice
        self.kinds: dict[Table, dict[str, str]] = {}  # each column's type
        self.spelled: dict[Table, dict[str, str]] = {}  # and its name as declared
        # `=` can give NULL for a value of these types that is not NULL itself, such as
        # the JSON 'null' or a UNION that holds a NULL.
        unsure = set()
        plain = set()  # the columns of a type in KEY_TYPES
        for *table, column, kind, name in ask(
            "SELECT lower(database_name), lower(schema_name), lower(table_name),"
            " lower(column_name), data_type, column_name FROM duckdb_columns() WHERE NOT internal"
        ):
            self.tables.setdefault(tuple(table), {})[column] = False
            self.kinds.setdefault(tuple(table), {})[column] = kind
            self.spelled.setdefault(tuple(table), {})[column] = name
            if kind.startswith(("JSON", "VARIANT", "UNION")):
                unsure.add((*table, column))
            if kind.startswith(KEY_TYPES) and "[" not in kind:
                plain.add((*table, column))
        for *table, kind, columns, target, targets in ask(
            "SELECT lower(database_name), lower(schema_name), lower(table_name), constraint_type,"
            " constraint_column_names, lower(referenced_table), referenced_column_names"
            " FROM duckdb_constraints() WHERE constraint_type IN"
            " ('NOT NULL', 'FOREIGN KEY', 'PRIMARY KEY', 'UNIQUE')"
        ):
            columns = [c.lower() for c in columns]
            if kind == "FOREIGN KEY":
                pairs = frozenset(zip(columns, (t.lower() for t in targets), strict=True))
                key = ForeignKey((table[0], table[1], target), pairs)
                self.foreign_keys.setdefault(tuple(table), []).append(key)
            elif kind != "NOT NULL":
                if all((*table, c) in plain for c in columns):
                    self.keys.setdefault(tuple(table), []).append(frozenset(columns))
            elif (*table, columns[0]) not in unsure:
                self.tables[tuple(table)][columns[0]] = True
        for table, keys in self.keys.items():  # a UNIQUE column can hold many NULLs
            keys[:] = [key for key in keys if all(self.tables[table][c] for c in key)]
        ((*here, order),) = ask(
            "SELECT lower(current_database()), lower(current_schema()),"
            " current_setting('default_order')"
        )
        self.searched = (tuple(here), ("temp", "main"))
        # What a key of an ORDER BY means that says no direction.
        self.descending = order.upper().startswith("DESC")

    def part(self, names: Collection[str], home: tuple[str, str] | None = None) -> Schema:
        """Only the tables with these names, as a view in the schema `home` sees them."""
        new = Schema.__new__(Schema)
        new.tables = {t: columns for t, columns in self.tables.items() if t[2] in names}
        new.foreign_keys = {t: keys for t, keys in self.foreign_keys.items() if t[2] in names}
        new.keys = {t: keys for t, keys in self.keys.items() if t[2] in names}
        new.kinds = {t: kinds for t, kinds in self.kinds.items() if t[2] in names}
        new.spelled = {t: found for t, found in self.spelled.items() if t[2] in names}
        new.descending = self.descending
        new.searched = (home or self.searched[0], self.searched[1])
        return new

    def find(self, path: list[str]) -> Table | None:
        """The table or view that a name in a query means, if only one can be meant."""
        *where, name = (p.lower() for p in path)
        found = [
            t
            for t in self.tables
            if t[2] == name
            and (
                t[:2] in self.searched
                if not where
                else where[0] in t[:2]
                if len(where) == 1
                else tuple(where) == t[:2]
            )
        ]
        return found[0] if len(found) == 1 else None


class Resolver:
    """Follows the columns of one query through its CTEs and subqueries."""

    def __init__(self, tree: dict, schema: Schema) -> None:
        self.tree, self.schema = tree, schema
        self.outputs: dict[Path_, list[tuple[str, bool]] | None] = {}

    def never_null(self, path: Path_) -> bool:
        node = get(self.tree, path)
        if node["class"] == "CONSTANT":
            return node["literal"]["kind"] != "NULL_LITERAL"
        return node["class"] == "COLUMN_REF" and self.resolve(path).never_null

    def kind(self, path: Path_) -> str | None:
        """The declared type of the column reference at `path`, if it is a table's or view's."""
        found = self.resolve(path)
        if found.source is None or get(self.tree, found.source)["column_name_alias"]:
            return None
        table = self.table(found.source)
        return self.schema.kinds[table].get(found.column) if table else None

    def item(self, path: Path_) -> dict | None:
        """What the CTE or subquery that the column reference at `path` reads selects for it."""
        found = self.resolve(path)
        if found.source is None:
            return None
        node, query = get(self.tree, found.source), None
        if node["type"] == "SUBQUERY":
            query = node["subquery"]["node"]
        elif node["type"] == "BASE_TABLE" and (cte := self.cte(found.source)):
            query = None if get(self.tree, cte)["aliases"] else get(self.tree, cte)["query_node"]
        if not query or query["type"] != "SELECT_NODE" or node["column_name_alias"]:
            return None
        return next((i for i in query["select_list"] if i["alias"].lower() == found.column), None)

    def resolve(self, path: Path_, names: list[str] | None = None) -> Found:
        """What the column reference at `path` means, or would mean with other `names`."""
        names = [n.lower() for n in names or get(self.tree, path)["column_names"]]
        for end in range(len(path) - 1, 0, -1):
            node, step = get(self.tree, path[:end]), path[end]
            if not isinstance(node, dict):
                continue
            if node.get("class") == "LAMBDA":
                return UNKNOWN  # perhaps its parameter
            if node.get("type") == "JOIN" and step == "condition":
                # An ON clause sees the rows before this join adds its NULLs.
                sides = [s for side in ("left", "right") for s in self.sources((*path[:end], side))]
                return self.among(sides, names) or UNKNOWN
            if "cte_map" not in node:
                continue
            # Not worked out: ORDER BY can use the select list's names, FROM can be LATERAL.
            if step in ("cte_map", "from_table", "modifiers"):
                return UNKNOWN
            if node["type"] != "SELECT_NODE":
                continue
            if len(node["group_sets"]) > 1 and step != "where_clause":
                return UNKNOWN  # ROLLUP and the like put NULL in a key
            aliases = {item["alias"].lower() for item in node["select_list"]}
            found = self.among(self.sources((*path[:end], "from_table")), names, aliases)
            if found:
                return found
        return UNKNOWN

    def sources(self, path: Path_, padded: bool = False) -> Iterator[tuple[Path_, bool]]:
        """Each table of a FROM clause, and whether a join can pad its rows with NULLs."""
        node = get(self.tree, path)
        if node["type"] != "JOIN":
            yield path, padded
            return
        kind = "FULL" if node["ref_type"] == "POSITIONAL" else node["join_type"]
        yield from self.sources(
            (*path, "left"), padded or kind not in ("INNER", "LEFT", "SEMI", "ANTI")
        )
        if kind not in ("SEMI", "ANTI"):
            yield from self.sources((*path, "right"), padded or kind not in ("INNER", "RIGHT"))

    def among(
        self, sources: Iterable[tuple[Path_, bool]], names: list[str], aliases: Iterable[str] = ()
    ) -> Found | None:
        """The column in these tables. None if it must come from a query further out."""
        *qualifier, column = names
        if len(qualifier) > 1:
            return UNKNOWN
        found, other_meanings = [], {*aliases}
        for path, padded in sources:
            node, columns = get(self.tree, path), self.columns(path)
            name = (node["alias"] or node.get("table_name", "")).lower()
            if qualifier in ([], [name]) and columns and column in columns:
                found.append(Found(path, column, columns[column] and not padded))
            # `n` in `n.c` can also be a column that is a struct, and `n` alone a whole row.
            other_meanings |= {name, *(columns if columns is not None else names)}
        if len(found) == 1:
            return found[0]
        if found:
            return Found(None, column, all(f.never_null for f in found))
        return UNKNOWN if names[0] in other_meanings else None

    def columns(self, path: Path_) -> Columns | None:
        """The columns of one table in a FROM clause, or None if they are not known."""
        node = get(self.tree, path)
        if node["type"] == "EMPTY":
            return {}
        if node["type"] == "SUBQUERY":
            columns = self.output((*path, "subquery", "node"))
        elif node["type"] == "BASE_TABLE":
            cte, table = self.cte(path), self.table(path)
            if cte:
                columns = self.output((*cte, "query_node"))
                columns = columns and rename(columns, get(self.tree, cte)["aliases"])
            else:
                columns = table and list(self.schema.tables[table].items())
        else:
            columns = None
        if not columns:
            return None
        columns = rename(columns, node["column_name_alias"])
        by_name = dict(columns)
        return by_name if len(by_name) == len(columns) else None

    def table(self, path: Path_) -> Table | None:
        """The table or view that a FROM clause names, if it is not a CTE."""
        node = get(self.tree, path)
        if node["type"] != "BASE_TABLE" or self.cte(path) is not None:
            return None
        return self.schema.find(node["qualified_name"]["path"])

    def cte(self, path: Path_) -> Path_ | None:
        """The CTE that a table's name means, or () if the name is also a table's.

        Inside a CTE, its own name and those of later ones can mean either.
        """
        name = get(self.tree, path)["qualified_name"]["path"]
        for end in range(len(path) - 1, 0, -1):
            node = get(self.tree, path[:end])
            if len(name) > 1 or not isinstance(node, dict) or "cte_map" not in node:
                continue
            ctes = node["cte_map"]["map"]
            earlier = path[end + 2] if path[end] == "cte_map" else len(ctes)
            for i, cte in enumerate(ctes):
                if cte["key"].lower() == name[0].lower():
                    return (*path[:end], "cte_map", "map", i, "value") if i < earlier else ()
        return None

    def output(self, path: Path_) -> list[tuple[str, bool]] | None:
        """A query's columns in order, or None if they are not known."""
        if path not in self.outputs:
            self.outputs[path] = None  # what a recursive CTE sees of itself
            self.outputs[path] = self.select_list(path)
        return self.outputs[path]

    def select_list(self, path: Path_) -> list[tuple[str, bool]] | None:
        node, columns = get(self.tree, path), []
        if node["type"] != "SELECT_NODE":
            return None
        for i, item in enumerate(node["select_list"]):
            here = (*path, "select_list", i)
            if item["class"] == "STAR":
                changed = ("exclude_list", "qualified_exclude_list", "replace_list", "rename_list")
                sources = list(self.sources((*path, "from_table")))
                if item["columns"] or any(item[k] for k in changed) or len(sources) != 1:
                    return None
                inner = self.columns(sources[0][0])
                if inner is None:
                    return None
                grouped = len(node["group_sets"]) > 1
                columns += [(name, known and not grouped) for name, known in inner.items()]
            elif item["alias"] or item["class"] == "COLUMN_REF":
                name = item["alias"] or item["column_names"][-1]
                columns.append((name.lower(), self.never_null(here)))
            else:
                return None  # DuckDB makes up a name
        return columns


def rename(columns: list[tuple[str, bool]], names: list[str]) -> list[tuple[str, bool]]:
    new = [n.lower() for n in names] + [name for name, _ in columns[len(names) :]]
    return [(name, known) for name, (_, known) in zip(new, columns, strict=False)]
