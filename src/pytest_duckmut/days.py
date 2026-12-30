"""An operator on a date in a query that rows are compared with: a day too many or too few."""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

from pytest_duckmut.swaps import Kinds
from pytest_duckmut.tree import Path_

# A day, perhaps with its midnight. With a zone, the text may be the midnight of no place.
DAY = re.compile(r"(\d{4}-\d\d-\d\d)((?:[ T]00:00(?::00(?:\.0+)?)?)?)")
BOUNDS = {
    "COMPARE_LESSTHAN": -1,
    "COMPARE_LESSTHANOREQUALTO": 1,
    "COMPARE_GREATERTHAN": 1,
    "COMPARE_GREATERTHANOREQUALTO": -1,
}


def day_shift(tree: dict, path: Path_, node: dict, kinds: Kinds) -> Iterator[tuple[Any, str]]:
    """The first or last day of a range, moved by one, to where `comparison` does not move it.

    For dates `d < 3 May` changed to `d <= 3 May` is a day more, so only `d < 2 May` is new. A
    time before 3 May is on 2 May or earlier, and the common mistake is `t <= 2 May`, which has
    only the midnight of that day. For a date that is the same as before.
    """
    if node.get("class") == "BETWEEN":
        for side, by in (("lower", -1), ("upper", 1)):
            if is_time(kinds, (*path, "input"), node[side]) and (moved := shifted(node[side], by)):
                yield {**node, side: moved[0]}, moved[1]
        return
    if node.get("class") != "COMPARISON" or node["type"] not in BOUNDS:
        return
    for side, other in (("right", "left"), ("left", "right")):
        by = BOUNDS[node["type"]] * (1 if side == "right" else -1)
        if not is_time(kinds, (*path, other), node[side]):
            continue
        moved = shifted(node[side], by)
        if not moved:
            continue
        new, change = {**node, side: moved[0]}, moved[1]
        before = {"right": "COMPARE_LESSTHAN", "left": "COMPARE_GREATERTHAN"}[side]
        if node["type"] == before and (kinds.kind((*path, other)) or "").startswith("TIMESTAMP"):
            symbol = "<" if side == "right" else ">"
            new["type"] += "OREQUALTO"
            change = f"{symbol} {change.replace('-> ', f'-> {symbol}= ')}"
        yield new, change


def is_time(kinds: Kinds, other: Path_, bound: dict) -> bool:
    """Whether a bound is written as a date or a time, or as a text beside a column of one."""
    if bound["class"] == "CAST":
        return bound["type_expr"].get("type_name", "").upper().startswith(("DATE", "TIMESTAMP"))
    return (kinds.kind(other) or "").startswith(("DATE", "TIMESTAMP"))


def shifted(bound: dict, by: int) -> tuple[dict, str] | None:
    """The bound a day earlier or later, and the change in words, if it is a day."""
    text = bound["child"] if bound["class"] == "CAST" else bound
    if text["class"] != "CONSTANT" or text["literal"]["kind"] != "STRING":
        return None
    found = DAY.fullmatch(text["literal"]["text"])
    if not found or found[1] == "1970-01-01" or not "1901" <= found[1] < "2099":
        return None  # such a date stands for "always" or "never", and has no day beside it
    try:
        new = (date.fromisoformat(found[1]) + timedelta(by)).isoformat()
    except ValueError:  # 30 February
        return None
    changed = {**text, "literal": {**text["literal"], "text": new + found[2]}}
    return ({**bound, "child": changed} if text is not bound else changed), f"{found[1]} -> {new}"
