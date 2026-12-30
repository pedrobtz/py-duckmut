"""Two operators on what a query refers to: another column, and another text.

A column is only exchanged for one of the same type in the same table, view, CTE or
subquery, so the types must be known: declared, or plain from the query.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from difflib import SequenceMatcher
from typing import Any, NamedTuple

from pytest_duckmut.columns import Found, Resolver, Schema
from pytest_duckmut.tree import NO_LOCATION, Path_, bare, get, integer, is_conjunct, is_value, walk

MOST_IN_JOIN = 2  # other columns for one side of an `=` in a join's ON
MARKER = "_duckmut"
# Words that say what kind of value a column has, not what it is about.
GENERIC = {"id", "ids", "key", "code", "name", "type", "kind", "number", "no", "nr"}

# What some functions return, whatever they are given; and those that return what they get.
RETURNS = {
    **dict.fromkeys(("count", "count_star", "row_number", "rank", "dense_rank"), "BIGINT"),
    **dict.fromkeys(("||", "concat", "concat_ws", "lower", "upper", "trim", "replace", "substr",
                     "substring", "split_part", "strftime", "string_agg", "->>"), "VARCHAR"),
    "avg": "DOUBLE",
}  # fmt: skip
SAME = ("min", "max", "any_value", "first", "last", "first_value", "last_value", "lag", "lead",
        "arg_min", "arg_max", "nullif")  # fmt: skip
TYPE_NAMES = {
    "TEXT": "VARCHAR", "STRING": "VARCHAR", "INT": "INTEGER", "INT4": "INTEGER", "INT8": "BIGINT",
    "LONG": "BIGINT", "FLOAT8": "DOUBLE", "BOOL": "BOOLEAN", "DATETIME": "TIMESTAMP",
}  # fmt: skip
PLAIN = ("VARCHAR", "INTEGER", "BIGINT", "DOUBLE", "BOOLEAN", "TIMESTAMP", "DATE", "TIME", "UUID")


class Column(NamedTuple):
    name: str  # as DuckDB shows it
    kind: str | None  # its type, if it is known


class Kinds:
    """The types of a query's columns and expressions, as far as they are plain."""

    def __init__(self, tree: dict, schema: Schema) -> None:
        self.tree, self.schema = tree, schema
        self.resolver = Resolver(tree, schema)
        self.made: dict[Path_, list[Column]] = {}

    def columns(self, source: Path_) -> dict[str, Column]:
        """The columns of a table in a FROM clause, in order; empty if they are not known."""
        known = self.resolver.columns(source)
        if not known:
            return {}
        node, names = get(self.tree, source), []
        cte = None if node["type"] == "SUBQUERY" else self.resolver.cte(source)
        if node["type"] == "SUBQUERY":
            found = self.output((*source, "subquery", "node"))
        elif cte:
            found, names = self.output((*cte, "query_node")), get(self.tree, cte)["aliases"]
        else:
            table = self.resolver.table(source)
            spelled, kinds = self.schema.spelled[table], self.schema.kinds[table]
            found = [Column(name, kinds[column]) for column, name in spelled.items()]
        for given in (names, node["column_name_alias"]):
            found = [Column(n, c.kind) for n, c in zip(given, found, strict=False)] + (
                found[len(given) :]
            )
        return dict(zip(known, found, strict=True))

    def output(self, query: Path_) -> list[Column]:
        """What a SELECT returns, if the resolver knows its columns."""
        if query not in self.made:
            self.made[query] = found = []
            for i, item in enumerate(get(self.tree, query)["select_list"]):
                at = (*query, "select_list", i)
                if item["class"] == "STAR":
                    ((source, _),) = self.resolver.sources((*query, "from_table"))
                    found += self.columns(source).values()
                else:
                    found.append(Column(item["alias"] or self.shown(at), self.kind(at)))
        return self.made[query]

    def shown(self, path: Path_) -> str:
        """The name that DuckDB gives the result of a column reference: as it was declared."""
        found = self.resolver.resolve(path)
        if found.source is None:
            return get(self.tree, path)["column_names"][-1]
        return self.columns(found.source)[found.column].name

    def kind(self, path: Path_) -> str | None:
        node = get(self.tree, path)
        name, kind = node.get("function_name"), node["class"]
        if kind == "COLUMN_REF":
            found = self.resolver.resolve(path)
            return found.source and self.columns(found.source)[found.column].kind
        if kind == "CONSTANT":
            number = integer(node)
            if number is not None:
                return "INTEGER" if abs(number) < 2**31 else None
            return {"STRING": "VARCHAR", "BOOLEAN": "BOOLEAN"}.get(node["literal"]["kind"])
        if kind == "CAST":
            to = node["type_expr"].get("type_name", "").upper()
            to = TYPE_NAMES.get(to, to)
            return to if to in PLAIN else None
        if kind in ("COMPARISON", "CONJUNCTION", "BETWEEN"):
            return "BOOLEAN"
        if kind == "CASE" or node["type"] == "OPERATOR_COALESCE":
            kinds = {self.kind(at) for at in results(node, path) if not is_null(self.tree, at)}
            return kinds.pop() if len(kinds) == 1 else None
        if kind in ("FUNCTION", "WINDOW"):
            if name in SAME and node["arguments"]:
                return self.kind((*path, "arguments", 0, "expression"))
            return RETURNS.get(name)
        return None


def results(node: dict, path: Path_) -> list[Path_]:
    """What a CASE or a COALESCE can give."""
    if node["class"] != "CASE":
        return [(*path, "children", i) for i in range(len(node["children"]))]
    then = [(*path, "case_checks", i, "then_expr") for i in range(len(node["case_checks"]))]
    return [*then, (*path, "else_expr")]


def is_null(tree: dict, path: Path_) -> bool:
    node = get(tree, path)
    return node["class"] == "CONSTANT" and node["literal"]["kind"] == "NULL_LITERAL"


# --- another column --------------------------------------------------------------------


def column_swap(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[tuple[Any, str]]:
    """A column for the one of the same type and table with the most similar name.

    For an `=` between two tables in the ON of a join, for the first two of those. There a wrong
    column is a common mistake, and it does not have to look alike.
    """
    if node.get("class") != "COLUMN_REF":
        return
    found = kinds.resolver.resolve(path)
    if found.source is None:
        return
    columns = kinds.columns(found.source)
    if not columns or not columns[found.column].kind:
        return
    allowed = {
        c for c in columns if c != found.column and columns[c].kind == columns[found.column].kind
    }
    allowed -= used_beside(tree, path, kinds.resolver, found)
    grouped = group_keys(tree, path, kinds.resolver, found)
    if grouped is not None:
        allowed &= grouped
    others = sorted(
        allowed, key=lambda c: (likeness(found.column, c), -[*columns].index(c)), reverse=True
    )
    for other in others[: MOST_IN_JOIN if joins(tree, path, kinds.resolver, found) else 1]:
        names = renamed(tree, path, found, columns[other].name, kinds.resolver)
        if names is None:
            continue
        alias = node["alias"]
        if path[-2] == "select_list":
            alias = alias or kinds.shown(path)
        yield (
            {**node, "column_names": names, "alias": alias},
            f"{'.'.join(node['column_names'])} -> {'.'.join(names)}",
        )


def join_swap(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[tuple[Any, str]]:
    """Two other columns for the `=` that is all of a join's ON: by the date, not by the id.

    `column_swap` changes one side only. Both sides change to the two columns, one of each table,
    that have the same type and the names most alike. The names must be the same or share a word
    that says something: nobody joins a year to an amount, or `team_id` to `player_id`.

    Beside another condition this says no more than `filter_drop`: tried there on wowperf,
    27 changes survived, and at each of them the dropped condition survived too.
    """
    if node.get("type") != "COMPARE_EQUAL" or path[-1] != "condition":
        return
    if not node["left"]["class"] == node["right"]["class"] == "COLUMN_REF":
        return
    sides = [(*path, "left"), (*path, "right")]
    left, right = (kinds.resolver.resolve(at) for at in sides)
    if left.source is None or not joins(tree, sides[0], kinds.resolver, left):
        return
    here, there = kinds.columns(left.source), kinds.columns(right.source)
    pairs = [
        (a, b)
        for a in here
        for b in there
        if a != left.column and b != right.column and here[a].kind == there[b].kind
        if here[a].kind and (a == b or (words(a) & words(b)) - GENERIC)
    ]
    # The first of the best, in the order of the tables' columns.
    for a, b in sorted(pairs, key=lambda pair: likeness(*pair), reverse=True)[:1]:
        new = [
            renamed(tree, at, found, columns[column].name, kinds.resolver)
            for at, found, columns, column in zip(
                sides, (left, right), (here, there), (a, b), strict=True
            )
        ]
        if None not in new:
            old = [get(tree, at)["column_names"] for at in sides]
            before, after = (" = ".join(".".join(n) for n in names) for names in (old, new))
            changed = [
                {**get(tree, at), "column_names": n} for at, n in zip(sides, new, strict=True)
            ]
            yield {**node, "left": changed[0], "right": changed[1]}, f"{before} -> {after}"


def count_column(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[tuple[Any, str]]:
    """The values of a column that can be NULL, for `count(*)`: rows without one are not counted.

    First a column of a table whose rows an outer join may not find; then one that this SELECT
    names; then the first of a table. Not one that a filter, a join or a GROUP BY names: where it
    is NULL there are often no rows, or a group of their own.
    """
    if node.get("class") != "FUNCTION" or node["function_name"] != "count_star":
        return
    at = next(
        path[:end]
        for end in range(len(path) - 1, 0, -1)
        if isinstance(get(tree, path[:end]), dict) and "cte_map" in get(tree, path[:end])
    )
    select = get(tree, at)
    if select["type"] != "SELECT_NODE" or path[len(at)] not in ("select_list", "having"):
        return
    asked = names_in([select[key] for key in ("from_table", "where_clause", "group_expressions")])
    shown = names_in(select["select_list"])
    found = []
    for source, padded in kinds.resolver.sources((*at, "from_table")):
        known = kinds.resolver.columns(source) or {}
        spelled = kinds.columns(source)
        for column, never_null in known.items():
            if padded or not (never_null or column in asked):
                rank = 0 if padded else 1 if column in shown else 2
                found.append((rank, len(found), source, spelled[column].name))
    if not found:
        return
    _, _, source, name = min(found)
    table = get(tree, source)["alias"] or get(tree, source).get("table_name", "")
    column = {
        "class": "COLUMN_REF", "type": "COLUMN_REF", "alias": "",
        "query_location": NO_LOCATION, "query_location_length": 0, "column_names": [table, name],
    }  # fmt: skip
    if not table:
        column["column_names"] = [name]
    qualified = {**node["qualified_name"], "path": [*node["qualified_name"]["path"][:-1], "count"]}
    new = {
        **node,
        "function_name": "count",
        "qualified_name": qualified,
        "arguments": [{"name": "", "expression": column}],
    }
    yield new, f"count(*) -> count({'.'.join(column['column_names'])})"


def names_in(node: Any) -> set[str]:
    return {n["column_names"][-1].lower() for _, n in walk(node) if n.get("class") == "COLUMN_REF"}


def renamed(
    tree: dict, path: Path_, found: Found, name: str, resolver: Resolver
) -> list[str] | None:
    """The reference at `path` with another column of its table, or None if it means another."""
    source = get(tree, found.source)
    # Another table can have such a column too, and then it needs its table.
    for qualifier in (
        get(tree, path)["column_names"][:-1],
        [source["alias"] or source.get("table_name", "")],
    ):
        if resolver.resolve(path, [*qualifier, name])[:2] == (found.source, name.lower()):
            return [*qualifier, name]
    return None


def words(name: str) -> set[str]:
    return {*re.split(r"[^a-z0-9]+", name.lower())} - {""}


def likeness(name: str, other: str) -> tuple[int, float]:
    """How easily one name is taken for another: by the words they share, then by spelling."""
    return len(words(name) & words(other)), SequenceMatcher(None, name, other).ratio()


def used_beside(tree: dict, path: Path_, resolver: Resolver, found: Found) -> set[str]:
    """The columns of the same table that the same comparison, function or window has already.

    Nobody writes `x = x`, and a second `PARTITION BY x` is a key less, which is another mutant.
    """
    for end in range(len(path) - 1, 0, -1):
        node = get(tree, path[:end])
        if isinstance(node, dict) and "class" in node:
            if node["class"] in ("CASE", "CONJUNCTION", "SUBQUERY"):
                return set()
            refs = [at for at, n in walk(node, path[:end]) if n.get("class") == "COLUMN_REF"]
            beside = [resolver.resolve(at) for at in refs if at != path]
            return {f.column for f in beside if f.source == found.source}
        if isinstance(node, dict) and "cte_map" in node:
            break
    return set()


def group_keys(tree: dict, path: Path_, resolver: Resolver, found: Found) -> set[str] | None:
    """The columns that DuckDB takes in place of one that the query groups by, or None for any.

    A key can only change if nothing else names it, and what names a key only to another key.
    """
    for end in range(len(path) - 1, 0, -1):
        select = get(tree, path[:end])
        if not isinstance(select, dict) or "cte_map" not in select:
            continue
        keys = select.get("group_expressions")
        if not keys or path[end] == "where_clause" or path[end] == "from_table":
            return None
        here = path[:end]
        refs = {
            (*here, "group_expressions", i): resolver.resolve((*here, "group_expressions", i))
            for i, key in enumerate(keys)
            if key["class"] == "COLUMN_REF"
        }
        if path[end] == "group_expressions":
            named = [n for _, n in walk([select["select_list"], select["having"]])]
            same = [
                n
                for n in named
                if n.get("class") == "COLUMN_REF" and bare(n) == bare(get(tree, path))
            ]
            return (
                set()
                if same or found.column in {n["alias"].lower() for n in select["select_list"]}
                else None
            )
        same_table = {f.column for f in refs.values() if f.source == found.source}
        return same_table if found.column in same_table else None
    return None


def joins(tree: dict, path: Path_, resolver: Resolver, found: Found) -> bool:
    """Whether the ON of a join has this column `=` one of another table."""
    comparison = get(tree, path[:-1])
    if not isinstance(comparison, dict) or comparison.get("type") != "COMPARE_EQUAL":
        return False
    other = (*path[:-1], "left" if path[-1] == "right" else "right")
    if get(tree, other)["class"] != "COLUMN_REF":
        return False
    at = path[:-1]
    while at[-2:-1] == ("children",) and get(tree, at[:-2]).get("class") == "CONJUNCTION":
        at = at[:-2]
    return at[-1] == "condition" and resolver.resolve(other).source not in (None, found.source)


# --- another text ----------------------------------------------------------------------

# The functions in whose arguments a text is a value. In others it can be a format, a part of a
# date, a regular expression, a path or an option, which only fails if it is changed.
TESTS = ("contains", "starts_with", "ends_with", "prefix", "suffix", "strpos", "instr", "position",
         "list_contains", "array_contains", "count")  # fmt: skip
# Their result is made of the text, so what reads it must take any text too.
PASS_ON = ("||", "concat", "concat_ws", "replace", "lower", "upper", "trim", "string_agg",
           "group_concat", "listagg", "split_part", "string_split", "min", "max", "any_value",
           "first", "last", "nullif", "list_value", "struct_pack", "unnest")  # fmt: skip
# Next to something of an unknown type, this may be a date, a number or a BOOLEAN.
PERHAPS_NOT_TEXT = re.compile(
    r"\s*([-+]?\.?\d.*|true|false|t|f|yes|no|y|n|-?infinity|epoch)?\s*", re.I | re.S
)


def text(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[tuple[Any, str]]:
    """A text with a few letters more, which no data has: a wrong label or a wrong spelling.

    The empty string would say less, since data and defaults often have it.
    """
    if node.get("class") != "CONSTANT" or node["literal"]["kind"] != "STRING":
        return
    old = node["literal"]["text"]
    if not is_value(tree, path) or not takes_any_text(tree, path, old, kinds):
        return
    if excludes_one(tree, path):
        return
    new = old + MARKER
    yield {**node, "literal": {**node["literal"], "text": new}}, f"'{old}' -> '{new}'"


def excludes_one(tree: dict, path: Path_) -> bool:
    """Whether this is `x <> 'a'` or `x NOT IN ('a')` in a filter.

    With another text it keeps every row that has an x, and `filter_drop` keeps every row.
    """
    at = path[:-1]
    node = get(tree, at)
    if path[-2] == "children":
        at, node = path[:-4], get(tree, path[:-2])
        negated = path[-4:-3] == ("children",) and get(tree, at)["type"] == "OPERATOR_NOT"
        if node.get("type") != "COMPARE_IN" or len(node["children"]) != 2 or not negated:
            return False
    elif not isinstance(node, dict) or node.get("type") != "COMPARE_NOTEQUAL":
        return False
    return is_conjunct(tree, at)


def takes_any_text(tree: dict, path: Path_, value: str, kinds: Kinds) -> bool:
    """Whether what reads the text at `path` can read any other, as far as is known."""
    if path[-2] == "select_list":
        return True
    if path[-3:-2] == ("arguments",) and path[-1] == "expression":
        call = get(tree, path[:-3])
        name = call.get("function_name")
        if call.get("class") != "FUNCTION" or name not in (*TESTS, *PASS_ON):
            return False
        beside = [(*path[:-2], i, "expression") for i in range(len(call["arguments"]))]
        if name in ("nullif", "list_value") and not fits(tree, path, beside, value, kinds):
            return False
        return name in TESTS or takes_any_text(tree, path[:-3], value, kinds)
    at = (
        path[:-3] if path[-1] == "then_expr" else path[:-2] if path[-2] == "children" else path[:-1]
    )
    node = get(tree, at)
    if not isinstance(node, dict):
        return False
    if node["class"] == "CAST":
        return kinds.kind(at) == "VARCHAR" and takes_any_text(tree, at, value, kinds)
    if node["class"] == "COMPARISON":
        return fits(tree, path, [(*at, "left"), (*at, "right")], value, kinds)
    if node["class"] == "BETWEEN":
        return fits(tree, path, [(*at, key) for key in ("input", "lower", "upper")], value, kinds)
    if node["type"] in ("COMPARE_IN", "COMPARE_NOT_IN"):
        beside = [(*at, "children", i) for i in range(len(node["children"]))]
        return fits(tree, path, beside, value, kinds)
    if node["class"] == "SUBQUERY":
        return not PERHAPS_NOT_TEXT.fullmatch(value)
    if node["class"] == "CASE" or node["type"] == "OPERATOR_COALESCE":
        beside = results(node, at)
        return fits(tree, path, beside, value, kinds) and takes_any_text(tree, at, value, kinds)
    return node["type"] in ("OPERATOR_IS_NULL", "OPERATOR_IS_NOT_NULL")


def fits(tree: dict, path: Path_, beside: list[Path_], value: str, kinds: Kinds) -> bool:
    """Whether the values that a text is compared or put together with are text."""
    others = [at for at in beside if at != path and get(tree, at)["class"] != "CONSTANT"]
    known = {kinds.kind(at) for at in others} - {None}
    if known:
        return all(kind == "VARCHAR" or kind.startswith("ENUM") for kind in known)
    return not PERHAPS_NOT_TEXT.fullmatch(value)
