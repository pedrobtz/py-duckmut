"""Rows that a changed join adds or loses, and that a later part of its query always drops."""

from __future__ import annotations

from collections.abc import Iterator

from pytest_duckmut.columns import Resolver
from pytest_duckmut.tree import Path_, get, walk

# Of these any two compare without an error, whatever the values. A DECIMAL or a UHUGEINT
# can be too large for the type that both sides are cast to.
NUMBERS = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UTINYINT", "USMALLINT",
           "UINTEGER", "UBIGINT", "FLOAT", "DOUBLE")  # fmt: skip
# Of these only two of the same type: text that meets a number is cast, which can fail.
ALIKE = ("VARCHAR", "BOOLEAN", "DATE", "TIME", "UUID", "DECIMAL", "UHUGEINT")
LITERALS = {"INTEGER": "INTEGER", "STRING": "VARCHAR", "BOOLEAN": "BOOLEAN"}
NEVER_TRUE_FOR_NULL = (
    "COMPARE_EQUAL",
    "COMPARE_NOTEQUAL",
    "COMPARE_LESSTHAN",
    "COMPARE_LESSTHANOREQUALTO",
    "COMPARE_GREATERTHAN",
    "COMPARE_GREATERTHANOREQUALTO",
)


class Unmatched:
    """The rows of a join's one side without a match: all columns of `missing`, the other, are NULL.

    They are dropped if, on the way up from the join, one part of the AND in a later INNER
    JOIN's ON or in the WHERE is never true for them. This holds for any rows, because:

    - Every join on the way is an INNER JOIN, or a LEFT JOIN with these rows on its left.
      There the result of each left row depends on no other left row, so these rows change
      nothing for the others, and in what comes of them the columns are still NULL. No other
      join is looked at.
    - What a LEFT JOIN's ON says drops no row of its left side, so it proves nothing.
    - A comparison with a NULL is NULL, and so is an AND with it, or it is false.
    - No condition that these rows meet can raise an error or have an effect: each is made of
      columns, literals, and comparisons that need no cast that can fail. DuckDB may compute
      all parts of an AND, so this is asked of all of them, not only of the one that drops.
    - What is joined on the way is a table, view or CTE by its name, so it does not depend
      on these rows, as a LATERAL subquery or `unnest(t.list)` can.
    - Nothing in the query takes a sample or joins by position, which would depend on them,
      or on the order that DuckDB joins in.

    With another type of join DuckDB also applies the other conditions of the SELECT to more
    rows or to fewer. So those are made of the same parts, but they may also use the query's
    parameters, whose types only the caller knows. What is left out is an error because a
    parameter is, say, text for a number, or one inside a view, a CTE or a subquery.
    """

    def __init__(self, tree: dict, resolver: Resolver, join: Path_, missing: str) -> None:
        self.tree, self.resolver, self.join = tree, resolver, join
        self.missing = (*join, missing)

    def are_dropped(self) -> bool:
        join, path = get(self.tree, self.join), self.join
        # USING gives one column for two, which an outer join fills from either side.
        if join["ref_type"] != "REGULAR" or join["using_columns"] or self.order_matters():
            return False
        while path[-1] in ("left", "right"):
            path = path[:-1]
        if path[-1] != "from_table":
            return False
        where = (*path[:-1], "where_clause")
        conditions = [*self.conditions(path), *self.parts(where)]
        if not all(self.is_harmless(part, sure=False) for part in conditions):
            return False
        path = self.join
        while path[-1] != "from_table":
            path, side = path[:-1], path[-1]
            join = get(self.tree, path)
            if not self.passes(join, side):
                return False
            parts = list(self.parts((*path, "condition")))
            if not all(map(self.is_harmless, parts)):
                return False
            if join["join_type"] == "INNER" and any(map(self.is_never_true, parts)):
                return True
        parts = list(self.parts(where))
        return all(map(self.is_harmless, parts)) and any(map(self.is_never_true, parts))

    def order_matters(self) -> bool:
        return any(
            node.get("sample") or node.get("ref_type") == "POSITIONAL"
            for _, node in walk(self.tree)
        )

    def passes(self, join: dict, side: str) -> bool:
        """Whether a later join treats each row of this side for itself."""
        plain = join["ref_type"] in ("REGULAR", "CROSS") and not join["using_columns"]
        each = join["join_type"] == "INNER" or (join["join_type"], side) == ("LEFT", "left")
        other = join["right" if side == "left" else "left"]
        return plain and each and other["type"] == "BASE_TABLE"

    def conditions(self, path: Path_) -> Iterator[Path_]:
        """The parts of each ON in a FROM clause."""
        if get(self.tree, path)["type"] == "JOIN":
            yield from self.parts((*path, "condition"))
            for side in ("left", "right"):
                yield from self.conditions((*path, side))

    def parts(self, path: Path_) -> Iterator[Path_]:
        """The parts of an AND, or the whole condition, if there is one."""
        node = get(self.tree, path)
        if node and node["type"] == "CONJUNCTION_AND":
            for i in range(len(node["children"])):
                yield from self.parts((*path, "children", i))
        elif node:
            yield path

    def is_never_true(self, path: Path_) -> bool:
        node = get(self.tree, path)
        if node["type"] in NEVER_TRUE_FOR_NULL:
            asked = [(*path, "left"), (*path, "right")]
        elif node["type"] == "COMPARE_BETWEEN":  # `>= lower AND <= upper`
            asked = [(*path, key) for key in ("input", "lower", "upper")]
        elif node["type"] in ("COMPARE_IN", "OPERATOR_IS_NOT_NULL"):
            asked = [(*path, "children", 0)]
        else:
            asked = [path]  # perhaps a BOOLEAN column
        return any(map(self.is_missing, asked))

    def is_missing(self, path: Path_) -> bool:
        if get(self.tree, path)["class"] != "COLUMN_REF":
            return False
        source = self.resolver.resolve(path).source
        return source is not None and source[: len(self.missing)] == self.missing

    def is_harmless(self, path: Path_, sure: bool = True) -> bool:
        """Whether a condition gives true, false or NULL for any values, and does no more.

        If not `sure`, that is so if the query's parameters have types that fit.
        """
        node = get(self.tree, path)
        children = [(*path, "children", i) for i in range(len(node.get("children", [])))]
        if node["class"] == "CONJUNCTION" or node["type"] == "OPERATOR_NOT":
            return all(self.is_harmless(child, sure) for child in children)
        if node["type"] in ("OPERATOR_IS_NULL", "OPERATOR_IS_NOT_NULL"):
            return self.is_column(children[0])
        if node["class"] == "COMPARISON":
            return self.compare([(*path, "left"), (*path, "right")], sure)
        if node["type"] == "COMPARE_BETWEEN":
            return self.compare([(*path, key) for key in ("input", "lower", "upper")], sure)
        if node["type"] == "COMPARE_IN":
            return self.compare(children, sure)
        return self.kind(path) == "BOOLEAN"

    def compare(self, paths: list[Path_], sure: bool) -> bool:
        """Whether values can be compared without a cast that can fail."""
        kinds = {self.kind(path) for path in paths}
        if None in kinds:
            if sure or not all(self.kind(path) or self.is_given(path) for path in paths):
                return False
            kinds.remove(None)
        alike = len(kinds) < 2 and all(k.startswith(ALIKE) and "[" not in k for k in kinds)
        return alike or kinds <= {*NUMBERS}

    def is_given(self, path: Path_) -> bool:
        """Whether this is a parameter, or a column that is one: `SELECT unnest(?) AS k`."""
        node = get(self.tree, path)
        if node["class"] == "COLUMN_REF":
            node = self.resolver.item(path)
            if node and node.get("function_name") == "unnest" and len(node["arguments"]) == 1:
                node = node["arguments"][0]["expression"]
        return node is not None and node["class"] == "PARAMETER"

    def is_column(self, path: Path_) -> bool:
        """Whether this is a column, and not a name that the select list gives an expression."""
        node = get(self.tree, path)
        return node["class"] == "COLUMN_REF" and self.resolver.resolve(path).column != ""

    def kind(self, path: Path_) -> str | None:
        """The type of a column or a literal, if it is known."""
        node = get(self.tree, path)
        if node["class"] == "CONSTANT":
            return LITERALS.get(node["literal"]["kind"])
        return self.resolver.kind(path) if node["class"] == "COLUMN_REF" else None
