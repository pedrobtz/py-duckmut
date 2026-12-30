"""DuckDB's JSON tree of a query: read it, write it, and say where a node sits.

The layout is DuckDB 2.x's; older versions name some fields differently.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Iterator
from typing import Any

import duckdb

Path_ = tuple[str | int, ...]

NO_LOCATION = 2**64 - 1
ROOT: Path_ = ("statements", 0, "node")
LOWEST = "2.0.1"  # also the bound in pyproject.toml


def too_old() -> str | None:
    """What is wrong with the installed DuckDB, if it is older than the package allows.

    pip can be told to install it all the same.
    """
    now = duckdb.__version__
    found, lowest = ([int(n) for n in re.findall(r"\d+", v)[:3]] for v in (now, LOWEST))
    return None if found >= lowest else f"needs DuckDB {LOWEST} or newer, this is {now}"


def parse(con: duckdb.DuckDBPyConnection, sql: str) -> dict:
    """The JSON tree of one SELECT. ValueError for anything else."""
    if old := too_old():
        raise RuntimeError(f"pytest-duckmut {old}")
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


def integer(node: dict) -> int | None:
    """The number, if the node is an integer written in the query."""
    if node.get("class") != "CONSTANT" or node["literal"]["kind"] != "INTEGER":
        return None
    return int(node["literal"]["text"])


def bare(node: Any) -> Any:
    """The node without its alias and its place in the text, to compare it with another."""
    if isinstance(node, dict):
        kept = {k: v for k, v in node.items() if k != "alias" and "query_location" not in k}
        return {k: bare(v) for k, v in kept.items()}
    return [bare(n) for n in node] if isinstance(node, list) else node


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
    if "modifiers" in old or old.get("class") in ("CONJUNCTION", "WINDOW"):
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


def tables(tree: dict) -> Iterator[tuple[str, ...]]:
    """Each table or view that a query names, with its schema if given, but no CTE."""
    for path, node in walk(tree):
        if node.get("type") == "BASE_TABLE":
            name = node["qualified_name"]["path"]
            if len(name) > 1 or not means_cte(tree, path, name[0]):
                yield tuple(name)


def means_cte(tree: dict, path: Path_, name: str) -> bool:
    for end in range(len(path) - 1, 0, -1):
        node = get(tree, path[:end])
        if not isinstance(node, dict) or "cte_map" not in node:
            continue
        ctes = node["cte_map"]["map"]
        # Inside a CTE only those before it exist, and itself if it is recursive.
        inside = path[end + 2] if path[end] == "cte_map" else len(ctes)
        for i, cte in enumerate(ctes[: inside + 1]):
            recursive = cte["value"]["query_node"]["type"] == "RECURSIVE_CTE_NODE"
            if cte["key"].lower() == name.lower() and (i < inside or recursive):
                return True
    return False


# --- where a node sits -----------------------------------------------------------------


def is_value(tree: dict, path: Path_) -> bool:
    """Whether a constant is part of what the query computes or compares."""
    # The type DECIMAL(10, 2), and VALUES: a table written out, not logic.
    if "type_expr" in path or "values" in path:
        return False
    # ORDER BY 1, GROUP BY 1, DISTINCT ON (1): a position, or nothing at all in a window.
    if path[-3:-2] == ("orders",) or path[-2] in (
        "group_expressions",
        "distinct_on_targets",
        "partitions",
    ):
        return False
    if path[-3:-1] == ("arguments", 0) and get(tree, path[:-3]).get("function_name") == "count":
        return False  # count(1) counts every row, as count(2) does
    for end in range(1, len(path)):
        node = get(tree, path[:end])
        if isinstance(node, dict) and names_argument(tree, path[:end], node):
            return False
    # EXISTS (SELECT 1 ... LIMIT 1) asks for a row, not for what is in it.
    ends = {"select_list": 2, "limit": 3}
    for key, length in ends.items():
        if key in path[-2:] and path[-length - 2 : -length] == ("subquery", "node"):
            kind = get(tree, path[: -length - 2]).get("subquery_type")
            return kind not in ("EXISTS", "NOT_EXISTS")
    return True


def names_argument(tree: dict, path: Path_, node: dict) -> bool:
    """Whether this is `header = true` in read_csv('a.csv', header = true), not a comparison."""
    if path[-4:-2] != ("function", "arguments") or node.get("type") != "COMPARE_EQUAL":
        return False
    in_table = get(tree, path[:-4]).get("type") == "TABLE_FUNCTION"
    return in_table and node["left"]["type"] == "COLUMN_REF"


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


def only_truth_matters(tree: dict, path: Path_) -> bool:
    """Whether what reads this condition treats NULL as it treats false."""
    if path[-1] in ("where_clause", "having", "qualify", "filter", "filter_expr", "when_expr"):
        return True
    if path[-1] == "condition":
        return get(tree, path[:-1]).get("type") == "JOIN"
    # AND and OR are true for the same rows whether a part is NULL or false.
    return (
        path[-2:-1] == ("children",)
        and get(tree, path[:-2]).get("class") == "CONJUNCTION"
        and only_truth_matters(tree, path[:-2])
    )


def window_of(tree: dict, path: Path_) -> dict | None:
    """The window function that has this node in a bound of its frame."""
    for bound in ("start_expr", "end_expr"):
        if bound in path:
            return get(tree, path[: path.index(bound)])
    return None


def ignores_frame(window: dict) -> bool:
    """Whether a window function looks at its whole partition whatever its frame.

    An ORDER BY among its arguments makes it look at the frame.
    """
    kinds = ("ROW_NUMBER", "RANK", "RANK_DENSE", "PERCENT_RANK", "CUME_DIST", "NTILE")
    kinds += ("LAG", "LEAD", "FILL")
    return window["type"].removeprefix("WINDOW_") in kinds and not window["arg_orders"]


# DuckDB's aggregates. Its tree calls them functions, as it does `upper`.
AGGREGATES = frozenset(re.findall(r"\w+", """
    any_value approx_count_distinct approx_quantile approx_top_k arbitrary arg_max arg_max_null
    arg_max_nulls_last arg_min arg_min_null arg_min_nulls_last argmax argmin array_agg avg bit_and
    bit_or bit_xor bitstring_agg bool_and bool_or combine_aggr corr count count_if count_star
    countif covar_pop covar_samp decimal_average entropy favg first fsum group_concat histogram
    histogram_exact kahan_sum kurtosis kurtosis_pop last list listagg lttb mad max max_by mean
    median min min_by mode product quantile quantile_cont quantile_disc regr_avgx regr_avgy
    regr_count regr_intercept regr_r2 regr_slope regr_sxx regr_sxy regr_syy reservoir_quantile sem
    skewness stddev stddev_pop stddev_samp string_agg sum sum_no_overflow sumkahan var_pop
    var_samp variance variant_group_object
"""))  # fmt: skip


def aggregates(node: Any) -> bool:
    """Whether an expression has an aggregate of its own SELECT, not of a subquery in it."""
    if isinstance(node, list):
        return any(map(aggregates, node))
    if not isinstance(node, dict):
        return False
    if node.get("class") == "FUNCTION" and node["function_name"].lower() in AGGREGATES:
        return True
    if node.get("type") == "GROUPING_FUNCTION":  # needs a GROUP BY as well
        return True
    return any(aggregates(child) for key, child in node.items() if key != "subquery")


def has_window(select: dict) -> bool:
    """Whether a SELECT counts or ranks its rows, before a DISTINCT but after a GROUP BY."""
    parts = [select[key] for key in ("select_list", "qualify", "modifiers")]
    return any(node.get("class") == "WINDOW" for _, node in walk(parts))


def has_modifier(node: dict, kind: str) -> bool:
    return any(m["type"] == kind for m in node["modifiers"])


def has_limit(node: dict) -> bool:
    return has_modifier(node, "LIMIT_MODIFIER")  # also LIMIT 5%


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
