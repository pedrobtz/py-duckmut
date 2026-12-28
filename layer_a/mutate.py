"""List the mutants of one SELECT, each a query changed in exactly one place.

DuckDB turns the query into a JSON tree, an operator replaces one node of the
tree, and DuckDB turns the tree back into SQL. The operators are the Clause,
Operator and NULL families of the design (§4). The tree's layout is DuckDB
2.x's; older versions name some fields differently.

    uv run python -m layer_a.mutate query.sql --schema schema.sql
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb

Path_ = tuple[str | int, ...]
Edit = tuple[Any, str]  # the node's replacement, and the change in words

NO_LOCATION = 2**64 - 1
ROOT: Path_ = ("statements", 0, "node")


@dataclass(frozen=True)
class Mutant:
    name: str  # stable across runs and processes
    family: str
    operator: str
    change: str  # "LEFT JOIN -> INNER JOIN"
    line: int  # 1-based, in the original text
    path: Path_  # the one node replaced
    sql: str


# --- the tree --------------------------------------------------------------------------


def parse(con: duckdb.DuckDBPyConnection, sql: str) -> dict:
    """The JSON tree of one SELECT. ValueError for anything else."""
    if int(duckdb.__version__.split(".")[0]) < 2:
        raise RuntimeError(f"Layer A needs DuckDB 2.0 or newer, this is {duckdb.__version__}")
    tree = json.loads(con.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()[0])
    if tree.get("error"):
        raise ValueError(tree["error_message"])
    if len(tree["statements"]) != 1:
        raise ValueError(f"expected one statement, got {len(tree['statements'])}")
    return tree


def unparse(con: duckdb.DuckDBPyConnection, tree: dict) -> str:
    return con.execute("SELECT json_deserialize_sql(?::JSON)", [json.dumps(tree)]).fetchone()[0]


def get(tree: Any, path: Path_) -> Any:
    for step in path:
        tree = tree[step]
    return tree


def replaced(tree: dict, path: Path_, value: Any) -> dict:
    tree = copy.deepcopy(tree)
    get(tree, path[:-1])[path[-1]] = copy.deepcopy(value)
    return tree


def walk(node: Any, path: Path_ = ()) -> Iterator[tuple[Path_, dict]]:
    if isinstance(node, dict):
        yield path, node
        for key, child in node.items():
            yield from walk(child, (*path, key))
    elif isinstance(node, list):
        for i, child in enumerate(node):
            yield from walk(child, (*path, i))


def first_location(node: Any) -> int | None:
    for _, child in walk(node):
        at = child.get("query_location", NO_LOCATION)
        if at != NO_LOCATION:
            return at
    return None


def location(tree: dict, new: dict, path: Path_) -> int:
    """The byte offset of the change, or of the nearest thing to it that has one."""
    old, changed = get(tree, path), get(new, path)
    if changed in old.get("children", []):  # one of two conditions is left
        changed = {**old, "children": [changed]}
    if "modifiers" in old or old.get("class") == "CONJUNCTION":
        # These span lines, so look for the clause, key or condition that differs.
        for key, part in old.items():
            other = changed.get(key)
            if part == other or not isinstance(part, dict | list):
                continue
            if key == "modifiers":
                part = [o for m in part for o in m.get("orders", [])]
                other = [o for m in other for o in m.get("orders", [])]
            if isinstance(part, list) and isinstance(other, list):
                part = [p for p in part if p not in other]
            at = first_location(part)
            if at is not None:
                return at
    for end in range(len(path), 0, -1):
        at = first_location(get(tree, path[:end]))
        if at is not None:
            return at
    return 0


# --- where a node sits -----------------------------------------------------------------


def is_conjunct(tree: dict, path: Path_) -> bool:
    """Whether the node is a whole filter, or one AND-ed part of one."""
    if path[-1] in ("where_clause", "having", "filter"):
        return True
    if path[-2:-1] != ("children",):
        return False
    parent = path[:-2]
    return get(tree, parent).get("type") == "CONJUNCTION_AND" and (
        parent[-1] == "condition" or is_conjunct(tree, parent)
    )


def has_modifier(node: dict, kind: str) -> bool:
    return any(m["type"] == kind for m in node["modifiers"])


def has_limit(node: dict) -> bool:
    return has_modifier(node, "LIMIT_MODIFIER") or has_modifier(node, "LIMIT_PERCENT_MODIFIER")


def ignores_duplicates(tree: dict, path: Path_) -> bool:
    """Whether what reads this SELECT cannot see its duplicate rows."""
    if has_limit(get(tree, path)):
        return False
    if path[-2:] == ("subquery", "node"):
        return get(tree, path[:-2]).get("subquery_type") in ("ANY", "EXISTS", "NOT_EXISTS")
    if path[-2:-1] == ("children",):
        parent = get(tree, path[:-2])
        return parent["type"] == "SET_OPERATION_NODE" and not parent["setop_all"]
    return False


def order_is_visible(tree: dict, path: Path_) -> bool:
    node = get(tree, path)
    distinct_on = any(m.get("distinct_on_targets") for m in node["modifiers"])
    return path == ROOT or has_limit(node) or distinct_on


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
    if node.get("type") in names and not is_conjunct(tree, path):  # a negation, as above
        old = node["type"]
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


Operator = Callable[[dict, Path_, dict], Iterator[Edit]]
OPERATORS: dict[str, tuple[Operator, ...]] = {
    "clause": (
        join_type,
        distinct_drop,
        distinct_add,
        aggregate,
        set_operation,
        group_drop,
        order_drop,
        filter_drop,
    ),
    "operator": (comparison, logic, arithmetic, between, like),
    "null": (is_null, null_as_value, coalesce_drop),
}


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
        if original["alias"] or original["class"] in ("COLUMN_REF", "STAR"):
            continue
        only = parse(con, "SELECT 1")
        only = replaced(only, (*ROOT, "select_list"), [original])
        name = unparse(con, only).removeprefix("SELECT ")
        new = replaced(new, (*item, "alias"), name)
    return new


def changed_trees(
    con: duckdb.DuckDBPyConnection, tree: dict
) -> Iterator[tuple[Path_, str, str, str, dict]]:
    """Every (path, family, operator, change, new tree), in a fixed order."""
    for path, node in walk(tree):
        for family, operators in OPERATORS.items():
            for operator in operators:
                for value, change in operator(tree, path, node):
                    new = with_names_kept(con, tree, replaced(tree, path, value), path)
                    yield path, family, operator.__name__, change, new


def mutants(con: duckdb.DuckDBPyConnection, sql: str) -> list[Mutant]:
    """Every mutant of one SELECT, in a fixed order, without repeats."""
    tree = parse(con, sql)
    original = unparse(con, tree)
    text = sql.encode()
    found: dict[str, Mutant] = {}
    for path, family, operator, change, new in changed_trees(con, tree):
        mutated = unparse(con, new)
        if mutated == original or mutated in found:
            continue
        key = json.dumps([original, path, operator, change])
        found[mutated] = Mutant(
            name=hashlib.sha256(key.encode()).hexdigest()[:12],
            family=family,
            operator=operator,
            change=change,
            line=text[: location(tree, new, path)].count(b"\n") + 1,
            path=path,
            sql=mutated,
        )
    return list(found.values())


# --- filters ---------------------------------------------------------------------------


def optimised_plan(con: duckdb.DuckDBPyConnection, sql: str) -> str | None:
    """The optimised plan, or None if the query does not bind.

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
        return plan
    if parsed["error_type"] in ("binder", "catalog"):
        return None
    raise RuntimeError(f"no plan for this query: {parsed['error_message']}\n{sql}")


def classify(con: duckdb.DuckDBPyConnection, sql: str, found: list[Mutant]) -> dict[str, str]:
    """Each mutant's name with `invalid`, `equivalent` (trivially) or `run`."""
    original = optimised_plan(con, unparse(con, parse(con, sql)))
    if original is None:
        raise ValueError("the original query does not bind; load its schema first")
    verdicts = {}
    for mutant in found:
        plan = optimised_plan(con, mutant.sql)
        if plan is None:
            verdicts[mutant.name] = "invalid"
        else:
            verdicts[mutant.name] = "equivalent" if plan == original else "run"
    return verdicts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="layer_a.mutate", description="List a query's mutants.")
    parser.add_argument("query", type=Path, help="a file with one SELECT")
    parser.add_argument("--schema", type=Path, help="SQL that creates the tables; adds verdicts")
    parser.add_argument("--sql", action="store_true", help="print each mutant's SQL too")
    args = parser.parse_args(argv)
    sql = args.query.read_text(encoding="utf-8")
    with duckdb.connect() as con:
        try:
            found = mutants(con, sql)
            verdicts = {}
            if args.schema:
                con.execute(args.schema.read_text(encoding="utf-8"))
                verdicts = classify(con, sql, found)
        except (ValueError, duckdb.Error) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
    for m in found:
        verdict = f"{verdicts[m.name]:<11}" if verdicts else ""
        print(f"{m.name}  {verdict}{args.query}:{m.line}  {m.operator}: {m.change}")
        if args.sql:
            print(f"    {m.sql}")
    counts = "".join(f", {n} {verdict}" for verdict, n in Counter(verdicts.values()).items())
    print(f"{len(found)} mutants{counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
