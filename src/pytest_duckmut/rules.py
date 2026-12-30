"""Mutants that no data can tell from the original, by the query and declared constraints.

A rule refuses a mutant only if that is certain. In doubt the mutant is kept.
"""

from __future__ import annotations

from collections.abc import Iterator
from operator import eq, ge, gt, le, lt, ne

from pytest_duckmut.columns import UNKNOWN, Found, Resolver, Schema
from pytest_duckmut.joins import Unmatched
from pytest_duckmut.tree import (
    Path_,
    bare,
    get,
    ignores_duplicates,
    integer,
    only_truth_matters,
    walk,
    window_of,
)

COMPARE = {
    "COMPARE_EQUAL": eq,
    "COMPARE_NOTEQUAL": ne,
    "COMPARE_LESSTHAN": lt,
    "COMPARE_LESSTHANOREQUALTO": le,
    "COMPARE_GREATERTHAN": gt,
    "COMPARE_GREATERTHANOREQUALTO": ge,
}
WHOLE = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "UTINYINT", "USMALLINT", "UINTEGER",
         "UBIGINT")  # fmt: skip
OTHER = {"left": "right", "right": "left"}
KEEPS = {"left": ("LEFT", "FULL"), "right": ("RIGHT", "FULL")}  # rows without a match


class Rules:
    def __init__(self, tree: dict, schema: Schema) -> None:
        self.tree, self.schema = tree, schema
        self.resolver = Resolver(tree, self.schema)

    def refuse(self, path: Path_, operator: str, new: dict) -> bool:
        """Whether putting `new` at `path` cannot change the query's rows."""
        old = get(self.tree, path)
        if operator == "null_as_value":
            return self.nulls_cannot_show(path, old)
        if operator == "set_operation":
            return self.duplicates_cannot_show(path, old, new)
        if operator == "join_type":
            return self.matches_cannot_show(path, old, new)
        if operator == "group_distinct_drop":
            return self.rows_are_apart(path)
        if operator == "frame_mode":
            return self.peers_cannot_show(path, old)
        if operator == "frame_bound":
            return self.end_cannot_show(path)
        if operator == "partition_drop":
            return self.key_says_nothing(path, old, new)
        if operator == "ranking":
            return self.ties_cannot_show(path, old, new)
        if operator == "constant":
            return self.never_used(path)
        if operator == "text":
            return self.is_spare(path) or self.only_null_shows(path)
        if operator == "order_reverse":
            return self.direction_cannot_show(path)
        if operator == "column_swap":
            return self.other_column_cannot_show(path, new)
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

    def matches_cannot_show(self, path: Path_, old: dict, new: dict) -> bool:
        """Two kinds of join that differ only for a row without a match.

        They are the same if each row has one, or if the rest of the query drops the others.
        """
        kinds = old["join_type"], new["join_type"]
        if not {*kinds} <= {"INNER", "LEFT", "RIGHT", "FULL"}:
            return False
        differ = [side for side, keep in KEEPS.items() if len({k in keep for k in kinds}) == 2]
        return all(
            self.always_matches(path, old, side)
            or Unmatched(self.tree, self.resolver, path, OTHER[side]).are_dropped()
            for side in differ
        )

    def always_matches(self, path: Path_, join: dict, side: str) -> bool:
        """Whether a foreign key gives each row on this side a match on the other."""
        here, other_side = (*path, OTHER[side]), join[OTHER[side]]
        target = self.resolver.table(here)
        some_rows = (
            other_side["sample"]
            or other_side.get("at_clause")
            or other_side.get("column_name_alias")
        )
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
            sides = [self.resolver.sources((*path, side)) for side in ("left", "right")]
            left, right = (self.resolver.among(side, [name.lower()]) for side in sides)
            yield left or UNKNOWN, right or UNKNOWN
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

    # --- windows ------------------------------------------------------------------------

    def peers_cannot_show(self, path: Path_, window: dict) -> bool:
        """ROWS against RANGE: they differ where rows tie in the ORDER BY, or at an offset."""
        if window["start_expr"] or window["end_expr"]:
            return False
        keys = [*window["partitions"], *(o["expression"] for o in window["orders"])]
        if self.are_apart(path, keys):
            return True
        # From the first row of the partition, or to its last, whichever that is.
        first = ("FIRST_VALUE", "start", "UNBOUNDED_PRECEDING")
        last = ("LAST_VALUE", "end", "UNBOUNDED_FOLLOWING")
        return any(
            self.takes(window, kind) and window[end] == all_ for kind, end, all_ in (first, last)
        )

    def end_cannot_show(self, path: Path_) -> bool:
        """The end of a frame for first_value(), or its start for last_value().

        If the frame has the current row in any case, it is never empty. In a RANGE the
        number is added to a value, which can fail.
        """
        window = window_of(self.tree, path)
        if window["end" if "end_expr" in path else "start"].endswith("_RANGE"):
            return False
        around = not window["start"].startswith("EXPR_FOLLOWING") and not window["end"].startswith(
            "EXPR_PRECEDING"
        )
        unread = "FIRST_VALUE" if "end_expr" in path else "LAST_VALUE"
        return around and self.takes(window, unread)

    @staticmethod
    def takes(window: dict, kind: str) -> bool:
        """Whether a window function takes the first (or last) row of its frame, whatever it is."""
        picky = ("ignore_nulls", "filter_expr", "arg_orders", "distinct")
        return (
            window["type"] == f"WINDOW_{kind}"
            and window["exclude_clause"] == "NO_OTHER"
            and not any(window[key] for key in picky)
        )

    def key_says_nothing(self, path: Path_, old: dict, new: dict) -> bool:
        """A PARTITION BY key whose value follows from the keys that stay."""
        before, rest = old["partitions"], new["partitions"]
        i = next(i for i in range(len(before)) if before[:i] + before[i + 1 :] == rest)
        if bare(before[i]) in bare(rest) or self.are_apart(path, rest):
            return True
        dropped = self.column(path, before[i])
        if not dropped:
            return False
        found = [self.column(path, key) for key in rest]
        return self.has_key(
            dropped.source, {f.column for f in found if f and f.source == dropped.source}
        )

    def rows_are_apart(self, path: Path_) -> bool:
        """A GROUP BY with a key of the only table, so that each group is one row."""
        source, count = (*path, "from_table"), len(get(self.tree, path)["group_expressions"])
        keys = [(*path, "group_expressions", i) for i in range(count)]
        found = [
            self.resolver.resolve(at) for at in keys if get(self.tree, at)["class"] == "COLUMN_REF"
        ]
        return self.has_key(source, {f.column for f in found if f.source == source})

    def ties_cannot_show(self, path: Path_, old: dict, new: dict) -> bool:
        """rank(), dense_rank() and row_number() differ only after a tie, or in one."""
        if old["arg_orders"]:
            return False
        orders = [o["expression"] for o in old["orders"]]
        if self.are_apart(path, [*old["partitions"], *orders]):
            return True
        # The first two are 1 for the same rows.
        no_row_number = "row_number" not in (old["function_name"], new["function_name"])
        return no_row_number and (not orders or self.only_first_asked(path))

    def are_apart(self, path: Path_, keys: list[dict]) -> bool:
        """Whether no two rows that a window function sees have the same values of `keys`."""
        at = self.select(path)
        if at is None:
            return False
        select = get(self.tree, at)
        groups = select["group_expressions"]
        if groups:
            if len(select["group_sets"]) != 1:
                return False
            # `GROUP BY 1` is the first column of the result, and `PARTITION BY 1` is a constant.
            return all(integer(g) is None and bare(g) in bare(keys) for g in groups)
        if select["aggregate_handling"] != "STANDARD_HANDLING":  # GROUP BY ALL
            return False
        source = (*at, "from_table")
        found = [self.column(path, key) for key in keys]
        return self.has_key(source, {f.column for f in found if f and f.source == source})

    def has_key(self, source: Path_ | None, columns: set[str]) -> bool:
        """Whether a table in the FROM clause has one row at most for values of these columns."""
        if source is None or get(self.tree, source).get("column_name_alias"):
            return False
        table = self.resolver.table(source)
        return bool(table) and any(key <= columns for key in self.schema.keys.get(table, []))

    def select(self, path: Path_) -> Path_ | None:
        """The SELECT whose rows a window function sees."""
        for end in range(len(path) - 1, 0, -1):
            node = get(self.tree, path[:end])
            if isinstance(node, dict) and "cte_map" in node:
                inside = node["type"] == "SELECT_NODE" and path[end] in ("select_list", "qualify")
                return path[:end] if inside else None
        return None

    def column(self, window: Path_, key: dict) -> Found | None:
        """What a key of a window means, if it is a column."""
        if key["class"] != "COLUMN_REF":
            return None
        for i, partition in enumerate(get(self.tree, window)["partitions"]):
            if partition == key:
                return self.resolver.resolve((*window, "partitions", i))
        for i, order in enumerate(get(self.tree, window)["orders"]):
            if order["expression"] == key:
                return self.resolver.resolve((*window, "orders", i, "expression"))
        return None

    def only_first_asked(self, path: Path_) -> bool:
        """Whether all that is asked of a rank is if it is 1, as in `rank() OVER (...) = 1`.

        Also in `SELECT x FROM (SELECT x, rank() OVER (...) AS r FROM t) WHERE r = 1`.
        """
        if self.is_first(path):
            return True
        select, name = path[:-2], get(self.tree, path)["alias"].lower()
        # In a FROM clause or a CTE; an expression, as in `x IN (SELECT ...)`, has a class.
        inner = select[-1:] == ("query_node",) or (
            select[-2:] == ("subquery", "node") and "class" not in get(self.tree, select[:-2])
        )
        if path[-2] != "select_list" or not inner or not name:
            return False
        if get(self.tree, select)["modifiers"]:
            return False
        for at, node in walk(self.tree):
            kind = node.get("class") or node.get("type")
            if kind == "COLUMN_REF":
                names = [n.lower() for n in node["column_names"]]
                if name in names and not (names[-1] == name and self.is_first(at)):
                    return False
            # What can read the column without its name, or by another.
            elif kind == "STAR":
                if at[:-2] != select or at[-2] != "select_list":
                    return False
            elif kind == "JOIN":
                using = [n.lower() for n in node["using_columns"]]
                if node["ref_type"] == "NATURAL" or name in using:
                    return False
            elif (
                kind in ("SET_OPERATION_NODE", "RECURSIVE_CTE_NODE", "PIVOT")
                or node.get("column_name_alias")
                or node.get("aliases")
            ):
                return False
        return not self.is_read_whole(select)

    def is_read_whole(self, select: Path_) -> bool:
        """Whether a column's name may be that of a table, which then means its whole row."""
        tables = set()
        for _, node in walk(self.tree):
            if node.get("type") in ("SUBQUERY", "BASE_TABLE") and "sample" in node:
                tables |= {node["alias"].lower(), node.get("table_name", "").lower()}
        return any(
            node["column_names"][-1].lower() in tables
            for _, node in walk(self.tree)
            if node.get("class") == "COLUMN_REF"
        )

    def is_first(self, path: Path_) -> bool:
        """Whether what is at `path` is compared so that 2 and all above give one answer."""
        parent = get(self.tree, path[:-1])
        if not isinstance(parent, dict) or parent.get("type") not in COMPARE:
            return False
        number = integer(parent[OTHER[path[-1]]])
        if number is None:
            return False
        compare = COMPARE[parent["type"]]
        flipped = path[-1] == "right"
        # Above both 2 and the number nothing changes any more.
        answers = {
            compare(number, n) if flipped else compare(n, number)
            for n in range(2, max(number, 2) + 2)
        }
        return len(answers) == 1

    # --- the direction of an ORDER BY ---------------------------------------------------

    def direction_cannot_show(self, path: Path_) -> bool:
        """ASC against DESC for one key of a window or of an aggregate."""
        if path[-3] == "order_bys":
            return self.ignores_order(path[:-3])
        if path[-2] != "orders" or "partitions" not in get(self.tree, path[:-2]):
            return False
        at = path[:-2]
        window = get(self.tree, at)
        if window["type"] == "WINDOW_AGGREGATE" and not window["arg_orders"]:
            ends = window["start"], window["end"], window["exclude_clause"]
            whole = ends == ("UNBOUNDED_PRECEDING", "UNBOUNDED_FOLLOWING", "NO_OTHER")
            if whole and self.ignores_order(at):
                return True
        key = window["orders"][path[-1]]["expression"]
        if window["start_expr"] or window["end_expr"]:
            return False
        # Each partition has one row, or all of its rows tie in this key.
        if key["class"] == "CONSTANT" or self.are_apart(at, window["partitions"]):
            return True
        if key["class"] == "COLUMN_REF" and self.follows((*path, "expression")):
            return True
        # `lag` with the rows the other way round is `lead`, which `lag_lead` makes already.
        turned = window["type"] in ("WINDOW_LAG", "WINDOW_LEAD") and not window["arg_orders"]
        return (
            turned
            and len(window["orders"]) == 1
            and self.are_apart(at, [*window["partitions"], key])
        )

    def ignores_order(self, path: Path_) -> bool:
        """Whether an aggregate gives the same for its rows in any order.

        Not the sum of a DOUBLE, which is rounded on the way, nor the greatest of texts, which can
        be equal and yet differ, by their collation.
        """
        call = get(self.tree, path)
        name, arguments = call["function_name"], call["arguments"]
        if name in ("count", "count_star", "bool_and", "bool_or"):
            return True
        if name not in ("sum", "min", "max") or len(arguments) != 1:
            return False
        if arguments[0]["expression"]["class"] != "COLUMN_REF":
            return False
        kind = self.resolver.kind((*path, "arguments", 0, "expression"))
        return kind in (WHOLE if name == "sum" else (*WHOLE, "DATE", "TIMESTAMP"))

    # --- another column or text ---------------------------------------------------------

    def other_column_cannot_show(self, path: Path_, new: dict) -> bool:
        """A column against another of the same type and the same table."""
        if self.is_spare(path) or self.is_only_counted(path) or self.follows(path):
            return True
        # A join that pads a row makes both NULL.
        found = self.resolver.resolve(path)
        columns = self.resolver.columns(found.source)
        other = new["column_names"][-1].lower()
        return columns[found.column] and columns[other] and self.only_null_shows(path)

    def is_spare(self, path: Path_) -> bool:
        """Whether this is an argument of a COALESCE after one that is never NULL."""
        if path[-2] != "children" or get(self.tree, path[:-2]).get("type") != "OPERATOR_COALESCE":
            return False
        return any(self.resolver.never_null((*path[:-1], i)) for i in range(path[-1]))

    def only_null_shows(self, path: Path_) -> bool:
        """Whether all that is asked of a value is if it is NULL: `count(x)`, `x IS NULL`.

        Also through a COALESCE or the result of a CASE.
        """
        while True:
            if path[-3:-2] == ("arguments",) and path[-1] == "expression":
                call = get(self.tree, path[:-3])
                return call["function_name"] == "count" and not call["distinct"]
            if path[-1] == "then_expr":
                path = path[:-3]
            elif path[-1] == "else_expr":
                path = path[:-1]
            elif path[-2] == "children":
                path = path[:-2]
                kind = get(self.tree, path).get("type")
                if kind != "OPERATOR_COALESCE":
                    return kind in ("OPERATOR_IS_NULL", "OPERATOR_IS_NOT_NULL")
            else:
                return False

    def is_only_counted(self, path: Path_) -> bool:
        """Whether this is `x` in EXISTS (SELECT x FROM ...), which asks only for a row."""
        if path[-2] != "select_list" or path[-4:-2] != ("subquery", "node"):
            return False
        select = get(self.tree, path[:-2])
        clauses = ("group_expressions", "having", "qualify", "modifiers")
        plain = select["aggregate_handling"] == "STANDARD_HANDLING"
        kind = get(self.tree, path[:-4]).get("subquery_type")
        return kind in ("EXISTS", "NOT_EXISTS") and plain and not any(select[c] for c in clauses)

    def follows(self, path: Path_) -> bool:
        """Whether a key's value follows from the keys beside it, as from an id.

        Then another column of the same table makes the same groups, and leaves the same rows
        in the same order.
        """
        if path[-2] in ("group_expressions", "partitions"):
            count = len(get(self.tree, path[:-1]))
            others = [(*path[:-1], i) for i in range(count) if i != path[-1]]
        elif path[-3:-2] == ("orders",) and "partitions" in get(self.tree, path[:-3]):
            window = get(self.tree, path[:-3])
            if window["start_expr"] or window["end_expr"]:
                return False
            others = [(*path[:-3], "partitions", i) for i in range(len(window["partitions"]))]
            others += [(*path[:-2], i, "expression") for i in range(path[-2])]
        else:
            return False
        source = self.resolver.resolve(path).source
        columns = [at for at in others if get(self.tree, at)["class"] == "COLUMN_REF"]
        found = [self.resolver.resolve(at) for at in columns]
        return self.has_key(source, {f.column for f in found if f.source == source})

    # --- constants ----------------------------------------------------------------------

    def never_used(self, path: Path_) -> bool:
        """Whether a constant is the default of a COALESCE that never needs one."""
        for end in range(len(path) - 1, 1, -1):
            if path[end - 1] == "children" and path[end] != 0:
                node = get(self.tree, path[: end - 1])
                if node.get("type") == "OPERATOR_COALESCE":
                    before = range(path[end])
                    if any(self.resolver.never_null((*path[:end], i)) for i in before):
                        return True
        return False
