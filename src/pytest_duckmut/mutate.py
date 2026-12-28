"""List the mutants of one SELECT, each a query changed in exactly one place.

DuckDB turns the query into a JSON tree, an operator replaces one node of the
tree, and DuckDB turns the tree back into SQL. The operators are the Clause,
Operator and NULL families of the design (§4). By default the mutants that
rules.py knows to be equivalent are left out, and so are two noisy operators.

    uv run python -m pytest_duckmut.mutate query.sql --schema schema.sql
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb

from pytest_duckmut.columns import Schema
from pytest_duckmut.rules import Rules
from pytest_duckmut.tree import (
    ROOT,
    Path_,
    get,
    has_modifier,
    ignores_duplicates,
    is_conjunct,
    location,
    order_is_visible,
    parse,
    replaced,
    unparse,
    walk,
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
# Stage 0: a DISTINCT rarely changes anything, and a dropped key is still selected.
OFF_BY_DEFAULT = ("distinct_add", "group_drop")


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


def names_argument(tree: dict, path: Path_, node: dict) -> bool:
    """Whether this is `header = true` in read_csv('a.csv', header = true), not a comparison."""
    if path[-4:-2] != ("function", "arguments") or node.get("type") != "COMPARE_EQUAL":
        return False
    in_table = get(tree, path[:-4]).get("type") == "TABLE_FUNCTION"
    return in_table and node["left"]["type"] == "COLUMN_REF"


def changed_trees(
    con: duckdb.DuckDBPyConnection, tree: dict
) -> Iterator[tuple[Path_, str, str, str, dict]]:
    """Every (path, family, operator, change, new tree), in a fixed order."""
    for path, node in walk(tree):
        if names_argument(tree, path, node):
            continue
        for family, operators in OPERATORS.items():
            for operator in operators:
                for value, change in operator(tree, path, node):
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
    if rules and schema is None:
        schema = Schema(lambda query: con.execute(query).fetchall())
    known = Rules(tree, schema) if rules else None
    original = unparse(con, tree)
    text = sql.encode()
    found: dict[str, Mutant] = {}
    for path, family, operator, change, new in changed_trees(con, tree):
        if operator in off or (known and known.refuse(path, operator, get(new, path))):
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
            line=text[: location(tree, new, path)].count(b"\n") + 1,
            path=path,
            sql=mutated,
        )
    return list(found.values())


def lines(con: duckdb.DuckDBPyConnection, sql: str) -> dict[tuple[Path_, str, str], int]:
    """The line in `sql` of each change, by the mutant's path, operator and change."""
    tree, text = parse(con, sql), sql.encode()
    return {
        (path, operator, change): text[: location(tree, new, path)].count(b"\n") + 1
        for path, _, operator, change, new in changed_trees(con, tree)
    }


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
    parser = argparse.ArgumentParser(
        prog="pytest_duckmut.mutate", description="List a query's mutants."
    )
    parser.add_argument("query", type=Path, help="a file with one SELECT")
    parser.add_argument("--schema", type=Path, help="SQL that creates the tables; adds verdicts")
    parser.add_argument("--sql", action="store_true", help="print each mutant's SQL too")
    parser.add_argument("--all", action="store_true", help="every operator, and no rules")
    args = parser.parse_args(argv)
    sql = args.query.read_text(encoding="utf-8")
    with duckdb.connect() as con:
        try:
            if args.schema:
                con.execute(args.schema.read_text(encoding="utf-8"))
            found = mutants(con, sql, off=(), rules=False) if args.all else mutants(con, sql)
            verdicts = classify(con, sql, found) if args.schema else {}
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
