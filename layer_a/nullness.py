"""Which columns a mutant's change involves, and whether they are known NOT NULL.

A fact for whoever reads a survivor, not a filter: the rules that skip a mutant
have their own, stricter reading in pytest_duckmut/columns.py. A column is followed through
CTEs and subqueries to the table it comes from. `NOT NULL` is known only from
what the query set says of that table: its DDL, or dbt's not_null tests.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, replace

from pytest_duckmut.mutate import Mutant
from pytest_duckmut.tree import Path_, get, walk

Known = dict[str, dict[str, str]]  # table: {column: why it is NOT NULL, or ""}


@dataclass(frozen=True)
class Origin:
    table: str = ""  # empty if the column is computed, or was not found
    column: str = ""
    outer: bool = False  # read through the side of an outer join that can be missing


def changed_parts(tree: dict, mutant: Mutant) -> list[Path_]:
    """The parts of the original that the change is about."""
    path, node, operator = mutant.path, get(tree, mutant.path), mutant.operator
    number = int(n[0]) - 1 if (n := re.findall(r"(?:key|condition) (\d+)", mutant.change)) else 0
    if operator == "join_type":
        return [(*path, "condition")] if node["condition"] else []
    if operator in ("distinct_add", "distinct_drop"):
        return [(*path, "select_list")]
    if operator == "set_operation":
        return [(*path, "children", i, "select_list") for i in range(len(node["children"]))]
    if operator == "group_drop":
        return [(*path, "group_expressions", number)]
    if operator == "order_drop":
        at = next(i for i, m in enumerate(node["modifiers"]) if m["type"] == "ORDER_MODIFIER")
        return [(*path, "modifiers", at, "orders", number)]
    if operator == "filter_drop":
        clause = {"drop WHERE": "where_clause", "drop HAVING": "having", "drop FILTER": "filter"}
        if mutant.change in clause:
            return [(*path, clause[mutant.change])]
        return [(*path, "children", number)]
    return [path]


def outside_subqueries(tree: dict, path: Path_) -> Iterator[tuple[Path_, dict]]:
    skip: list[Path_] = []
    for below, node in walk(get(tree, path)):
        if any(below[: len(s)] == s for s in skip):
            continue
        if node.get("class") == "SUBQUERY":
            skip.append((*below, "subquery"))
        yield (*path, *below), node


class Columns:
    def __init__(self, tree: dict, known: Known) -> None:
        self.tree, self.known = tree, known

    def sources(self, path: Path_, outer: bool = False) -> Iterator[tuple[Path_, bool]]:
        """Every table, CTE and subquery of a FROM clause."""
        node = get(self.tree, path)
        if node["type"] == "JOIN":
            kind = node["join_type"]
            yield from self.sources((*path, "left"), outer or kind in ("RIGHT", "FULL"))
            yield from self.sources((*path, "right"), outer or kind in ("LEFT", "FULL"))
        else:
            yield path, outer

    def find(self, path: Path_, names: list[str]) -> Origin | None:
        """Where the column reference at `path` comes from."""
        for end in range(len(path) - 1, 0, -1):
            node, step = get(self.tree, path[:end]), path[end]
            if not isinstance(node, dict):
                continue
            if node.get("type") == "JOIN" and step == "condition":
                # An ON clause sees the rows before this join adds its NULLs.
                sides = [self.sources((*path[:end], side)) for side in ("left", "right")]
                found = self.among([s for side in sides for s in side], names)
            elif node.get("type") == "SELECT_NODE" and step not in ("from_table", "cte_map"):
                found = self.among(self.sources((*path[:end], "from_table")), names)
            else:
                continue
            if found:
                return found
        return None

    def among(self, sources: Iterator | list, names: list[str]) -> Origin | None:
        *qualifier, column = (n.lower() for n in names)
        for path, outer in sources:
            node = get(self.tree, path)
            name = (node["alias"] or node.get("table_name", "")).lower()
            if qualifier and qualifier[-1] != name:
                continue
            found = self.inside(path, node, column)
            if found:
                return replace(found, outer=found.outer or outer)
        return None

    def inside(self, path: Path_, node: dict, column: str) -> Origin | None:
        aliases = [a.lower() for a in node.get("column_name_alias", [])]
        if node["type"] == "SUBQUERY":
            return self.output((*path, "subquery", "node"), column, aliases)
        if node["type"] == "BASE_TABLE":
            table = ".".join(node["qualified_name"]["path"]).lower()
            cte = self.cte(path, table)
            if cte:
                own = [a.lower() for a in get(self.tree, cte)["aliases"]]
                aliases += own[len(aliases) :]  # FROM c AS t(x) renames again
                return self.output((*cte, "query_node"), column, aliases)
            return Origin(table, column) if column in self.known.get(table, {}) else None
        return Origin() if column in (*aliases, node["alias"].lower()) else None

    def cte(self, path: Path_, name: str) -> Path_ | None:
        for end in range(len(path) - 1, 0, -1):
            node = get(self.tree, path[:end])
            if not isinstance(node, dict) or "cte_map" not in node:
                continue
            ctes = node["cte_map"]["map"]
            # A CTE sees only those before it, not itself.
            seen = path[end + 2] if path[end : end + 2] == ("cte_map", "map") else len(ctes)
            for i, cte in enumerate(ctes[:seen]):
                if cte["key"].lower() == name:
                    return (*path[:end], "cte_map", "map", i, "value")
        return None

    def output(self, path: Path_, column: str, aliases: list[str]) -> Origin | None:
        """Where a query's output column comes from."""
        node = get(self.tree, path)
        if node["type"] != "SELECT_NODE":
            children = node.get("children") or []
            named = children and self.output((*path, "children", 0), column, aliases)
            return Origin() if named else None  # it has several origins
        for i, item in enumerate(node["select_list"]):
            if item["class"] == "STAR":
                names = [n for n in (item["relation_name"], column) if n]
                found = self.among(self.sources((*path, "from_table")), names)
                if found:
                    return found
                continue
            is_column = item["class"] == "COLUMN_REF"
            name = item["alias"] or (item["column_names"][-1] if is_column else "")
            name = aliases[i] if i < len(aliases) else name.lower()
            if name == column:
                here = (*path, "select_list", i)
                return (is_column and self.find(here, item["column_names"])) or Origin()
        return None


def columns_involved(tree: dict, mutant: Mutant, known: Known) -> list[str]:
    """One line per column of the changed part."""
    columns, lines = Columns(tree, known), []
    for part in changed_parts(tree, mutant):
        for path, node in outside_subqueries(tree, part):
            if node.get("class") == "STAR":
                lines.append("`*`: every column, not listed")
            elif node.get("class") == "SUBQUERY":
                lines.append("(the result of a subquery): computed, not known")
            elif node.get("class") == "COLUMN_REF":
                name = ".".join(node["column_names"])
                origin = columns.find(path, node["column_names"]) or Origin()
                lines.append(f"`{name}`: {fact(origin, known)}")
    return list(dict.fromkeys(lines))


def fact(origin: Origin, known: Known) -> str:
    if not origin.table:
        return "computed, not known"
    why = known[origin.table][origin.column]
    text = f"NOT NULL ({why})" if why else "not known to be NOT NULL"
    through = ", but read through an outer join" if why and origin.outer else ""
    return f"{text} as `{origin.table}.{origin.column}`{through}"
