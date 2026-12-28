"""Mutants that no data can tell from the original, by the query and declared constraints.

A rule refuses a mutant only if that is certain. In doubt the mutant is kept.
"""

from __future__ import annotations

from collections.abc import Iterator

import duckdb

from pytest_duckmut.columns import UNKNOWN, Found, Resolver, Schema
from pytest_duckmut.tree import Path_, get, ignores_duplicates, only_truth_matters


class Rules:
    def __init__(self, con: duckdb.DuckDBPyConnection, tree: dict) -> None:
        self.tree, self.schema = tree, Schema(con)
        self.resolver = Resolver(tree, self.schema)

    def refuse(self, path: Path_, operator: str, new: dict) -> bool:
        """Whether putting `new` at `path` cannot change the query's rows."""
        old = get(self.tree, path)
        if operator == "null_as_value":
            return self.nulls_cannot_show(path, old)
        if operator == "set_operation":
            return self.duplicates_cannot_show(path, old, new)
        if operator == "join_type" and (old["join_type"], new["join_type"]) == ("LEFT", "INNER"):
            return self.always_matches(path, old)
        return False

    def nulls_cannot_show(self, path: Path_, old: dict) -> bool:
        """`=` against IS NOT DISTINCT FROM, or `<>` against IS DISTINCT FROM.

        They differ only on a NULL. If just one side is NULL, `=` turns from NULL to
        false, which a filter cannot tell apart, but `<>` turns from NULL to true.
        """
        known = [self.resolver.never_null((*path, side)) for side in ("left", "right")]
        one_is_enough = old["type"] == "COMPARE_EQUAL" and only_truth_matters(self.tree, path)
        return any(known) if one_is_enough else all(known)

    def duplicates_cannot_show(self, path: Path_, old: dict, new: dict) -> bool:
        """UNION against UNION ALL, where something removes or ignores duplicates."""
        kind = (old["setop_type"], old["setop_all"])
        # In a chain, all but the last change sit inside a union that stays.
        inside = (new["setop_type"], new["setop_all"]) == kind
        changed = new["children"][0] if inside else new
        if not old["setop_type"] == changed["setop_type"] == "UNION":
            return False
        return (inside and not old["setop_all"]) or ignores_duplicates(self.tree, path)

    def always_matches(self, path: Path_, join: dict) -> bool:
        """Whether a foreign key gives each row on the left a match on the right."""
        here, right = (*path, "right"), join["right"]
        target = self.resolver.table(here)
        some_rows = right["sample"] or right.get("at_clause") or right.get("column_name_alias")
        if not target or some_rows or join["ref_type"] != "REGULAR":
            return False
        sources, pairs = set(), set()
        for one, other in self.joined_on(path, join):
            if one.source == here:
                one, other = other, one
            if other.source != here or one.source in (here, None) or not one.never_null:
                return False
            sources.add(one.source)
            pairs.add((one.column, other.column))
        if len(sources) != 1:
            return False
        table = self.resolver.table(sources.pop())
        return bool(table) and (target, pairs) in self.schema.foreign_keys.get(table, [])

    def joined_on(self, path: Path_, join: dict) -> Iterator[tuple[Found, Found]]:
        """The columns that a join compares, with UNKNOWN for a condition not of that kind."""
        for name in join["using_columns"]:
            left = self.resolver.among(self.resolver.sources((*path, "left")), [name.lower()])
            yield left or UNKNOWN, Found((*path, "right"), name.lower(), True)
        condition = join["condition"]
        if not condition:
            return
        at = [(*path, "condition")]
        if condition["type"] == "CONJUNCTION_AND":
            at = [(*at[0], "children", i) for i in range(len(condition["children"]))]
        for each in at:
            node = get(self.tree, each)
            columns = node["type"] == "COMPARE_EQUAL" and all(
                node[side]["class"] == "COLUMN_REF" for side in ("left", "right")
            )
            if columns:
                left, right = (self.resolver.resolve((*each, side)) for side in ("left", "right"))
                yield left, right
            else:
                yield UNKNOWN, UNKNOWN
