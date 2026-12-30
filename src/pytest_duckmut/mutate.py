"""List the mutants of one SELECT, each a query changed in exactly one place.

DuckDB turns the query into a JSON tree, an operator replaces one node of the
tree, and DuckDB turns the tree back into SQL. The operators are those of the
design (§4). By default the mutants that rules.py knows to be equivalent are left
out, and so are those in OFF_BY_DEFAULT.

    uv run python -m pytest_duckmut.mutate query.sql --schema schema.sql
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb

from pytest_duckmut.columns import Schema
from pytest_duckmut.days import day_shift
from pytest_duckmut.names import uses_session
from pytest_duckmut.rules import Rules
from pytest_duckmut.swaps import Kinds, column_swap, count_column, join_swap, text
from pytest_duckmut.tree import (
    ROOT,
    Path_,
    aggregates,
    get,
    has_modifier,
    has_window,
    ignores_duplicates,
    ignores_frame,
    integer,
    is_conjunct,
    is_value,
    location,
    names_argument,
    order_is_visible,
    parse,
    replaced,
    unparse,
    walk,
    window_of,
)

Edit = tuple[Any, str]  # the node's replacement, and the change in words


@dataclass(frozen=True)
class Mutant:
    name: str  # stable across runs and processes
    family: str
    operator: str
    change: str  # "LEFT JOIN -> INNER JOIN"
    line: int  # 1-based, in the original text
    path: Path_  # the one node replaced
    sql: str


def function(node: dict) -> str | None:
    return node["function_name"] if node.get("class") == "FUNCTION" else None


def renamed(node: dict, name: str, **changes: Any) -> dict:
    qualified = {**node["qualified_name"], "path": [*node["qualified_name"]["path"][:-1], name]}
    return {**node, "function_name": name, "qualified_name": qualified, **changes}


# --- Clause ----------------------------------------------------------------------------

JOINS = ("INNER", "LEFT", "RIGHT", "FULL")
AGGREGATES = {"sum": "avg", "avg": "sum", "min": "max", "max": "min"}
AGGREGATE_NAMES = {*AGGREGATES, "count", "count_star"}
SET_OPERATIONS = (("UNION", True), ("UNION", False), ("INTERSECT", False), ("EXCEPT", False))


def join_type(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("type") == "JOIN" and node["ref_type"] in ("REGULAR", "NATURAL"):
        old = node["join_type"]
        if old in JOINS:
            others = [new for new in JOINS if new != old]
        else:
            others = {"SEMI": ["ANTI"], "ANTI": ["SEMI"]}.get(old, [])
        for new in others:
            yield {**node, "join_type": new}, f"{old} JOIN -> {new} JOIN"


def distinct_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if "modifiers" in node and has_modifier(node, "DISTINCT_MODIFIER"):
        on = any(m.get("distinct_on_targets") for m in node["modifiers"])
        if not on and ignores_duplicates(tree, path):
            return
        kept = [m for m in node["modifiers"] if m["type"] != "DISTINCT_MODIFIER"]
        yield {**node, "modifiers": kept}, "drop DISTINCT ON" if on else "drop DISTINCT"


def distinct_add(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("type") != "SELECT_NODE" or has_modifier(node, "DISTINCT_MODIFIER"):
        return
    # After grouping, a DISTINCT rarely changes anything (design §4).
    grouped = node["group_expressions"] or node["aggregate_handling"] == "FORCE_AGGREGATES"
    aggregated = any(function(n) in AGGREGATE_NAMES for _, n in walk(node["select_list"]))
    if grouped or aggregated or ignores_duplicates(tree, path):
        return
    distinct = {"type": "DISTINCT_MODIFIER", "distinct_on_targets": []}
    yield {**node, "modifiers": [distinct, *node["modifiers"]]}, "add DISTINCT"


def aggregate(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    name = function(node)
    if name in AGGREGATES:
        new = AGGREGATES[name]
        yield renamed(node, new), f"{name}() -> {new}()"
    if name == "count" and not node["distinct"]:
        yield renamed(node, "count_star", arguments=[]), "count(x) -> count(*)"
    if name in ("count", "sum", "avg") and node["distinct"]:
        yield {**node, "distinct": False}, f"{name}(DISTINCT x) -> {name}(x)"


def set_operation(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("type") != "SET_OPERATION_NODE" or node["setop_type"] == "UNION_BY_NAME":
        return
    # A chain of UNIONs is one node with many children; the others take two.
    bare = {**node, "modifiers": [], "cte_map": {"map": []}}
    children = node["children"]
    old = (node["setop_type"], node["setop_all"])
    for i in range(1, len(children)):
        left = children[0] if i == 1 else {**bare, "children": children[:i]}
        for new in SET_OPERATIONS:
            if new == old:
                continue
            kind = {"setop_type": new[0], "setop_all": new[1]}
            if i == len(children) - 1:
                edit = {**node, **kind, "children": [left, children[i]]}
            else:
                changed = {**bare, **kind, "children": [left, children[i]]}
                edit = {**node, "children": [changed, *children[i + 1 :]]}
            where = f" (number {i})" if len(children) > 2 else ""
            yield edit, " -> ".join(k + " ALL" * a for k, a in (old, new)) + where


def group_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    groups = node.get("group_expressions") or []
    # ROLLUP, CUBE and GROUPING SETS have more than one set.
    if len(groups) < 2 or node["group_sets"] != [list(range(len(groups)))]:
        return
    for i in range(len(groups)):
        kept = groups[:i] + groups[i + 1 :]
        yield (
            {**node, "group_expressions": kept, "group_sets": [list(range(len(kept)))]},
            f"drop GROUP BY key {i + 1}",
        )


def group_distinct_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    """Drop a GROUP BY that only does what a DISTINCT does: there is no aggregate."""
    if node.get("type") != "SELECT_NODE" or node["having"]:
        return
    groups = node["group_expressions"]
    if groups:
        if node["group_sets"] != [list(range(len(groups)))]:  # ROLLUP and the like
            return
    elif node["aggregate_handling"] != "FORCE_AGGREGATES":  # GROUP BY ALL
        return
    if aggregates([node["select_list"], node["qualify"], node["modifiers"]]):
        return
    unseen = has_modifier(node, "DISTINCT_MODIFIER") or ignores_duplicates(tree, path)
    if unseen and not has_window(node):
        return
    plain = {"group_expressions": [], "group_sets": [], "aggregate_handling": "STANDARD_HANDLING"}
    yield {**node, **plain}, "drop GROUP BY"


def order_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if "modifiers" not in node or not order_is_visible(tree, path):
        return
    for m, modifier in enumerate(node["modifiers"]):
        if modifier["type"] != "ORDER_MODIFIER":
            continue
        for i in range(len(modifier["orders"])):
            kept = modifier["orders"][:i] + modifier["orders"][i + 1 :]
            new = [{**modifier, "orders": kept}] if kept else []
            modifiers = node["modifiers"][:m] + new + node["modifiers"][m + 1 :]
            yield {**node, "modifiers": modifiers}, f"drop ORDER BY key {i + 1}"


def order_reverse(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[Edit]:
    """One key of a window or an ordered aggregate in the other direction."""
    if path[-2:-1] in (("orders",), ("arg_orders",)) and path[-4:-3] != ("modifiers",):
        yield turned(path, node, kinds.schema)


def query_order_reverse(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[Edit]:
    """One key of the ORDER BY of a query, or of a part of it, in the other direction."""
    of_a_query = path[-2:-1] == ("orders",) and path[-4:-3] == ("modifiers",)
    if of_a_query and order_is_visible(tree, path[:-4]):
        yield turned(path, node, kinds.schema)


def turned(path: Path_, node: dict, schema: Schema) -> Edit:
    """A key of an ORDER BY in the other direction, with its NULLs where they were.

    What the key does not say comes from the settings `default_order` and `default_null_order`.
    By default NULLs are last in both directions, so what is not said stays unsaid.
    """
    unsaid = "DESCENDING" if schema.descending else "ASCENDING"
    direction = unsaid if node["type"] == "ORDER_DEFAULT" else node["type"]
    old, new = ("DESC", "ASC") if direction == "DESCENDING" else ("ASC", "DESC")
    kind = {"ASC": "ASCENDING", "DESC": "DESCENDING"}[new]
    return {**node, "type": kind}, f"ORDER BY key {path[-1] + 1}: {old} -> {new}"


def filter_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    for key, words in (("where_clause", "WHERE"), ("having", "HAVING"), ("filter", "FILTER")):
        # With an AND, dropping one part at a time is the harder mutant to kill.
        if node.get(key) and node[key]["type"] != "CONJUNCTION_AND":
            yield {**node, key: None}, f"drop {words}"
    if node.get("type") == "CONJUNCTION_AND" and (
        path[-1] == "condition" or is_conjunct(tree, path)
    ):
        for i in range(len(node["children"])):
            kept = node["children"][:i] + node["children"][i + 1 :]
            new = {**node, "children": kept} if len(kept) > 1 else kept[0]
            yield new, f"drop condition {i + 1} of {len(node['children'])}"


# --- Operator --------------------------------------------------------------------------

SYMBOLS = {
    "COMPARE_GREATERTHAN": ">",
    "COMPARE_GREATERTHANOREQUALTO": ">=",
    "COMPARE_LESSTHAN": "<",
    "COMPARE_LESSTHANOREQUALTO": "<=",
    "COMPARE_EQUAL": "=",
    "COMPARE_NOTEQUAL": "<>",
}
TYPES = {symbol: kind for kind, symbol in SYMBOLS.items()}
COMPARISONS = {
    ">": (">=", "="),
    ">=": (">", "="),
    "<": ("<=", "="),
    "<=": ("<", "="),
    "=": (">=", "<="),
    "<>": ("=",),
}
LIKES = {"~~": "LIKE", "!~~": "NOT LIKE", "~~*": "ILIKE", "!~~*": "NOT ILIKE"}


def comparison(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    old = SYMBOLS.get(node["type"]) if node.get("class") == "COMPARISON" else None
    # <> -> = negates; negating a filter is weaker than dropping it (design §4).
    if old and not (old == "<>" and is_conjunct(tree, path)):
        for new in COMPARISONS[old]:
            yield {**node, "type": TYPES[new]}, f"{old} -> {new}"


def logic(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("class") == "CONJUNCTION":
        old, new = ("AND", "OR") if node["type"] == "CONJUNCTION_AND" else ("OR", "AND")
        yield {**node, "type": f"CONJUNCTION_{new}"}, f"{old} -> {new}"


def or_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("type") == "CONJUNCTION_OR":
        parts = node["children"]
        for i in range(len(parts)):
            kept = parts[:i] + parts[i + 1 :]
            new = {**node, "children": kept} if len(kept) > 1 else kept[0]
            yield new, f"drop alternative {i + 1} of {len(parts)}"


def arithmetic(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    name = function(node)
    if name in ("+", "-") and node["is_operator"] and len(node["arguments"]) == 2:
        new = "-" if name == "+" else "+"
        yield renamed(node, new), f"{name} -> {new}"


def between(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("class") != "BETWEEN":
        return
    for lower, upper, change in ((">", "<=", "lower"), (">=", "<", "upper")):
        shared = {k: node[k] for k in ("query_location", "query_location_length") if k in node}
        parts = [
            {
                "class": "COMPARISON",
                "type": TYPES[symbol],
                "alias": "",
                **shared,
                "left": node["input"],
                "right": bound,
            }
            for symbol, bound in ((lower, node["lower"]), (upper, node["upper"]))
        ]
        yield (
            {
                "class": "CONJUNCTION",
                "type": "CONJUNCTION_AND",
                "alias": node["alias"],
                **shared,
                "children": parts,
            },
            f"BETWEEN excludes its {change} bound",
        )


def like(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    name = function(node)
    if name not in LIKES:
        return
    pattern = node["arguments"][1]["expression"]
    if pattern["class"] != "CONSTANT" or pattern["literal"]["kind"] != "STRING":
        return
    text = pattern["literal"]["text"]
    for new in dict.fromkeys((text.removeprefix("%"), text.removesuffix("%"))):
        if new != text:
            arguments = replaced(node["arguments"], (1, "expression", "literal", "text"), new)
            yield {**node, "arguments": arguments}, f"{LIKES[name]} '{text}' -> '{new}'"


# --- NULL ------------------------------------------------------------------------------


def is_null(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    names = {"OPERATOR_IS_NULL": "IS NULL", "OPERATOR_IS_NOT_NULL": "IS NOT NULL"}
    old = node["type"] if node.get("class") == "OPERATOR" else None
    if old in names and not is_conjunct(tree, path):  # a negation, as above
        new = next(kind for kind in names if kind != old)
        yield {**node, "type": new}, f"{names[old]} -> {names[new]}"


def null_as_value(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    names = {
        "COMPARE_EQUAL": ("=", "COMPARE_NOT_DISTINCT_FROM", "IS NOT DISTINCT FROM"),
        "COMPARE_NOTEQUAL": ("<>", "COMPARE_DISTINCT_FROM", "IS DISTINCT FROM"),
    }
    if node.get("class") == "COMPARISON" and node["type"] in names:
        old, kind, new = names[node["type"]]
        yield {**node, "type": kind}, f"{old} -> {new}"


def coalesce_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    if node.get("type") == "OPERATOR_COALESCE":
        first = node["children"][0]
        yield {**first, "alias": node["alias"]}, "COALESCE(x, ...) -> x"


# --- DuckDB: what its queries use and neither published catalogue has ---------------------

RANKS = ("rank", "dense_rank", "row_number")
REVERSED = {">": "<", ">=": "<=", "<": ">", "<=": ">="}


def frame_mode(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    # Without an ORDER BY, ROWS counts rows that come in any order.
    if node.get("class") != "WINDOW" or not node["orders"] or ignores_frame(node):
        return
    offsets = [node[key] for key in ("start_expr", "end_expr") if node[key]]
    if (len(node["orders"]) > 1 and offsets) or any(integer(n) is None for n in offsets):
        return  # RANGE needs one key to add an offset to, and ROWS a number
    for old, new in (("ROWS", "RANGE"), ("RANGE", "ROWS")):
        ends = {key: node[key].replace(f"_{old}", f"_{new}") for key in ("start", "end")}
        if any(node[key] != end for key, end in ends.items()):
            yield {**node, **ends}, f"{old} -> {new}"


def frame_bound(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    window, old = window_of(tree, path), integer(node)
    if window is None or old is None or ignores_frame(window):
        return
    for new in (old + 1, old - 1):
        if new >= 0:
            yield with_number(node, new), f"frame bound {old} -> {new}"


def partition_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    keys = node["partitions"] if node.get("class") == "WINDOW" else []
    for i in range(len(keys)):
        yield {**node, "partitions": keys[:i] + keys[i + 1 :]}, f"drop PARTITION BY key {i + 1}"


def lag_lead(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    names = {"lag": "lead", "lead": "lag"}
    old = node["function_name"] if node.get("class") == "WINDOW" else None
    if old in names:
        yield renamed(node, names[old]), f"{old}() -> {names[old]}()"


def ranking(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    old = node["function_name"] if node.get("class") == "WINDOW" else None
    if old in RANKS:
        # rank() and dense_rank() are 1 for the same rows, so one of them will do.
        same = old == "row_number" and is_first(get(tree, path[:-1]))
        for new in RANKS[:1] if same else RANKS:
            if new != old:
                yield renamed(node, new), f"{old}() -> {new}()"


def qualify_drop(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    condition = node.get("qualify")
    if not condition:
        return
    if condition["type"] != "CONJUNCTION_AND":
        if not is_first(condition):
            yield {**node, "qualify": None}, "drop QUALIFY"
        return
    parts = condition["children"]
    for i, part in enumerate(parts):
        if is_first(part):
            continue
        kept = parts[:i] + parts[i + 1 :]
        rest = {**condition, "children": kept} if len(kept) > 1 else kept[0]
        new = {**node, "qualify": rest}
        if not any(n.get("class") == "WINDOW" for _, n in walk([node["select_list"], kept])):
            # DuckDB refuses a QUALIFY without a window function; then it is a plain filter.
            grouped = node["group_expressions"] or node["aggregate_handling"] == "FORCE_AGGREGATES"
            key = "having" if grouped else "where_clause"
            both = {**condition, "children": [node[key], *kept]} if node[key] else rest
            new = {**node, "qualify": None, key: both}
        yield new, f"drop QUALIFY condition {i + 1} of {len(parts)}"


def is_first(condition: Any) -> bool:
    """Whether this is `row_number() OVER (...) = 1`.

    `comparison` makes that `>= 1`, which is always true, so it drops the condition too.
    """
    if not isinstance(condition, dict) or condition.get("type") != "COMPARE_EQUAL":
        return False
    sides = condition["left"], condition["right"]
    ranks = any(s["class"] == "WINDOW" and s["function_name"] in RANKS for s in sides)
    return ranks and any(integer(s) == 1 for s in sides)


def asof_reverse(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    old = SYMBOLS.get(node["type"]) if node.get("class") == "COMPARISON" else None
    if old not in REVERSED or "condition" not in path[-3:]:
        return
    at = path[:-1] if path[-1] == "condition" else path[:-3]
    if path[len(at)] == "condition" and get(tree, at).get("ref_type") == "ASOF":
        yield {**node, "type": TYPES[REVERSED[old]]}, f"ASOF {old} -> {REVERSED[old]}"


# --- Identifier ------------------------------------------------------------------------


def constant(tree: dict, path: Path_, node: dict) -> Iterator[Edit]:
    """An integer, one more. Or one less where one more says no more than `comparison`.

    For integers `x > 5` changed to `x >= 5` is `x > 4` already, so only `x > 6` is new;
    for `x >= 5` it is the other way round.
    """
    old = integer(node)
    if old is None or window_of(tree, path) or not is_value(tree, path):
        return
    parent, side = get(tree, path[:-1]), path[-1]
    less = False
    if isinstance(parent, dict) and parent.get("class") == "COMPARISON":
        symbol = SYMBOLS.get(parent["type"])
        if side == "left":
            symbol = REVERSED.get(symbol, symbol)
        less = symbol in (">=", "<")
    elif isinstance(parent, dict) and parent.get("class") == "BETWEEN":
        less = side == "lower"
    new = old - 1 if less else old + 1
    yield with_number(node, new), f"{old} -> {new}"


def with_number(node: dict, number: int) -> dict:
    return {**node, "literal": {**node["literal"], "text": str(number)}}


Operator = Callable[..., Iterator[Edit]]  # of the tree, a node's path and the node
OPERATORS: dict[str, tuple[Operator, ...]] = {
    "clause": (
        join_type,
        distinct_drop,
        distinct_add,
        aggregate,
        set_operation,
        group_drop,
        group_distinct_drop,
        order_drop,
        filter_drop,
        order_reverse,
        query_order_reverse,
    ),
    "operator": (comparison, logic, or_drop, arithmetic, between, like),
    "null": (is_null, null_as_value, coalesce_drop),
    "duckdb": (
        frame_mode,
        frame_bound,
        partition_drop,
        lag_lead,
        ranking,
        qualify_drop,
        asof_reverse,
    ),
    "identifier": (constant, column_swap, text, join_swap, day_shift, count_column),
}
# These also ask for the type of a column, or for the direction of a key that says none.
NEED_KINDS = (
    column_swap,
    text,
    join_swap,
    day_shift,
    count_column,
    order_reverse,
    query_order_reverse,
)
# Stage 0: a DISTINCT rarely changes anything, and a dropped key is still selected.
# Stage 4: two matter only where rows tie, and no test noticed one (0 of 11). `=` that also
# matches NULL with NULL was never noticed either, and of 11 labelled none was a hole.
# Stage 11: the ORDER BY of a query, where 1 of 17 was a hole. A test often compares sorted rows.
# After 0.1.0: the column that `count(*)` counts is almost never NULL. Tests noticed 1 of 39.
OFF_BY_DEFAULT = (
    "distinct_add",
    "group_drop",
    "ranking",
    "frame_mode",
    "null_as_value",
    "query_order_reverse",
    "count_column",
)
NAMES = tuple(o.__name__ for operators in OPERATORS.values() for o in operators)


# --- mutants ---------------------------------------------------------------------------


def with_names_kept(con: duckdb.DuckDBPyConnection, tree: dict, new: dict, path: Path_) -> dict:
    """Give changed columns their original names.

    Without it `sum(x) -> avg(x)` also renames the column, and a test that only
    looks the column up by name would kill the mutant.
    """
    for i, step in enumerate(path):
        if step != "select_list" or i + 1 >= len(path):
            continue
        item = path[: i + 2]
        original = get(tree, item)
        if original["alias"] or original["class"] in ("COLUMN_REF", "STAR") or expands(original):
            continue
        only = parse(con, "SELECT 1")
        only = replaced(only, (*ROOT, "select_list"), [original])
        name = unparse(con, only).removeprefix("SELECT ")
        new = replaced(new, (*item, "alias"), name)
    return new


def expands(node: Any) -> bool:
    """Whether COLUMNS(...) makes several columns of an item, each with its own name."""
    if isinstance(node, list):
        return any(map(expands, node))
    if not isinstance(node, dict) or node.get("type") == "OPERATOR_UNPACK":  # *COLUMNS(...)
        return False
    if node.get("class") == "STAR" and node["columns"]:
        return True
    return any(expands(child) for key, child in node.items() if key != "subquery")


def changed_trees(
    con: duckdb.DuckDBPyConnection,
    tree: dict,
    kinds: Kinds | None = None,
    off: Collection[str] = (),
) -> Iterator[tuple[Path_, str, str, str, dict]]:
    """Every (path, family, operator, change, new tree), in a fixed order.

    Without `kinds`, those that need them are left out.
    """
    for path, node in walk(tree):
        if names_argument(tree, path, node):
            continue
        for family, operators in OPERATORS.items():
            for operator in operators:
                more = (kinds,) if operator in NEED_KINDS else ()
                if operator.__name__ in off or None in more:
                    continue
                for value, change in operator(tree, path, node, *more):
                    new = with_names_kept(con, tree, replaced(tree, path, value), path)
                    yield path, family, operator.__name__, change, new


def mutants(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    *,
    off: Collection[str] = OFF_BY_DEFAULT,
    rules: bool = True,
    schema: Schema | None = None,
    lasting: Callable[[str], str] = str,
) -> list[Mutant]:
    """The mutants of one SELECT, in a fixed order, without repeats.

    The rules use the constraints of the tables in `schema`, or else of those that
    `con` has. A table it does not have only means that more mutants are kept.
    `lasting` takes out of a text what differs between runs, before it counts for a name.
    """
    tree = parse(con, sql)
    typed = any(operator.__name__ not in off for operator in NEED_KINDS)
    if (rules or typed) and schema is None:
        schema = Schema(lambda query: con.execute(query).fetchall())
    known = Rules(tree, schema) if rules else None
    kinds = Kinds(tree, schema) if typed else None
    original = unparse(con, tree)
    data = sql.encode()
    found: dict[str, Mutant] = {}
    for path, family, operator, change, new in changed_trees(con, tree, kinds, off):
        if known and known.refuse(path, operator, get(new, path)):
            continue
        mutated = unparse(con, new)
        if mutated == original or mutated in found:
            continue
        key = json.dumps([lasting(original), path, operator, lasting(change)])
        found[mutated] = Mutant(
            name=hashlib.sha256(key.encode()).hexdigest()[:12],
            family=family,
            operator=operator,
            change=change,
            line=data[: location(tree, new, path)].count(b"\n") + 1,
            path=path,
            sql=mutated,
        )
    return list(found.values())


def lines(con: duckdb.DuckDBPyConnection, sql: str, found: Iterable[Mutant]) -> dict[str, int]:
    """The line in `sql` of each mutant of the same query in another layout, by its name."""
    tree, data = parse(con, sql), sql.encode()
    at = {
        (path, operator, change): location(tree, new, path)
        for path, _, operator, change, new in changed_trees(con, tree)
    }
    alone = {operator.__name__ for operator in NEED_KINDS}  # they change nothing but one node
    at |= {(m.path, m.operator, m.change): location(tree, tree, m.path)
           for m in found if m.operator in alone}  # fmt: skip
    keys = {m.name: (m.path, m.operator, m.change) for m in found}
    return {n: data[: at[key]].count(b"\n") + 1 for n, key in keys.items() if key in at}


# --- filters ---------------------------------------------------------------------------

# Where an expression stands in the text, which DuckDB only uses to point at an error. It is
# always a key: JSON writes a quote inside a string as \", so no constant can look like this.
POSITION = re.compile(r'"query_location(?:_length)?":\d+,')


def optimised_plan(con: duckdb.DuckDBPyConnection, sql: str) -> str | None:
    """The optimised plan without positions in the text, or None if the query does not bind.

    Statistics propagation is off, because with it the plan depends on the rows
    in the tables: `c > 1` and `c >= 1` get one plan when every c is above 1,
    and the filter would drop a mutant that better data can kill (design §7).
    """
    before = con.execute("SELECT current_setting('disabled_optimizers')").fetchone()[0]
    off = ",".join(filter(None, (before, "statistics_propagation")))
    con.execute(f"SET disabled_optimizers = '{off}'")
    try:
        plan = con.execute(
            "SELECT json_serialize_plan(?::VARCHAR, optimize := true)", [sql]
        ).fetchone()[0]
    finally:
        con.execute(f"SET disabled_optimizers = '{before}'")
    parsed = json.loads(plan)
    if not parsed["error"]:
        return POSITION.sub("", plan)
    if parsed["error_type"] in ("binder", "catalog"):
        return None
    raise RuntimeError(f"no plan for this query: {parsed['error_message']}\n{sql}")


def classify(con: duckdb.DuckDBPyConnection, sql: str, found: list[Mutant]) -> dict[str, str]:
    """Each mutant's name with `invalid`, `equivalent` (trivially) or `run`.

    A plan with a value of the session says nothing of other values, so then none is equivalent.
    """
    original = optimised_plan(con, unparse(con, parse(con, sql)))
    if original is None:
        raise ValueError("the original query does not bind; load its schema first")
    verdicts = {}
    same = "run" if uses_session(con, sql) else "equivalent"
    for mutant in found:
        plan = optimised_plan(con, mutant.sql)
        if plan is None:
            verdicts[mutant.name] = "invalid"
        else:
            verdicts[mutant.name] = same if plan == original else "run"
    return verdicts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pytest_duckmut.mutate", description="List the changes of one query."
    )
    parser.add_argument("query", type=Path, help="a file with one SELECT")
    parser.add_argument("--schema", type=Path, help="SQL that creates the tables; adds verdicts")
    parser.add_argument("--sql", action="store_true", help="print the SQL of each change too")
    parser.add_argument(
        "--all",
        action="store_true",
        help="also the kinds that are off by default, and pointless changes",
    )
    args = parser.parse_args(argv)
    with duckdb.connect() as con:
        try:
            sql = args.query.read_text(encoding="utf-8")
            if args.schema:
                con.execute(args.schema.read_text(encoding="utf-8"))
            found = mutants(con, sql, off=(), rules=False) if args.all else mutants(con, sql)
            verdicts = classify(con, sql, found) if args.schema else {}
        except (OSError, ValueError, RuntimeError, duckdb.Error) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
    for m in found:
        verdict = f"{verdicts[m.name]:<11}" if verdicts else ""
        print(f"{m.name}  {verdict}{args.query}:{m.line}  {m.operator}: {m.change}")
        if args.sql:
            print(f"    {m.sql}")
    counts = "".join(f", {n} {verdict}" for verdict, n in Counter(verdicts.values()).items())
    print(f"{len(found)} changes{counts}")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # on Windows, a file or pipe takes few characters
        stream.reconfigure(errors="backslashreplace")
    sys.exit(main())
