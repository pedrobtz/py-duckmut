"""Whether the code of a test wrote the query that DuckDB is asked to run.

That a test file has the same text is no proof: `assertEqual(build(), "SELECT ...")` has the
text of a query that the project makes. So this follows the argument of the call, in the
code that is running, back to where it was written. It knows texts, f-strings, names that only
get such values, the arguments of functions in the tests and `parametrize`. Whatever else it finds,
the query is not known to be of the tests, and is judged.
"""

from __future__ import annotations

import ast
import os
from collections.abc import Iterable, Iterator
from itertools import groupby, islice
from pathlib import Path
from types import CodeType, FrameType
from typing import NamedTuple

from pytest_duckmut.texts import Pattern, is_value, joined, one_name, one_space, parsed

DEEP = 10  # names and arguments to follow, one after the other
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.Lambda, ast.ClassDef, ast.Module)
INSIDE = ("<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>")  # functions, for older Pythons


class Source:
    """The code of one test file."""

    def __init__(self, path: str) -> None:
        self.tree = parsed(Path(path).read_bytes())
        self.parents = {
            child: node for node in ast.walk(self.tree) for child in ast.iter_child_nodes(node)
        }
        self.calls = [node for node in self.parents if isinstance(node, ast.Call)]
        self.bound: dict[ast.AST, dict[str, list[ast.expr] | None]] = {}

    def scope(self, node: ast.AST) -> ast.AST:
        while not isinstance(node, SCOPES):
            node = self.parents[node]
        return node

    def names(self, scope: ast.AST) -> dict[str, list[ast.expr] | None]:
        """What each name of a scope can be; None if it can be something else."""
        if scope not in self.bound:
            self.bound[scope] = found = {}
            for name, value in bindings(scope):
                before = found.setdefault(name, [])
                found[name] = None if value is None or before is None else [*before, value]
            if scope is self.tree:
                changed = [n for n in ast.walk(scope) if isinstance(n, ast.Global)]
                found |= {name: None for node in changed for name in node.names}
        return self.bound[scope]


def bindings(scope: ast.AST) -> Iterator[tuple[str, ast.expr | None]]:
    known, left = set(), list(ast.iter_child_nodes(scope))
    while left:
        node = left.pop()
        pairs: list[tuple[ast.expr, list[ast.expr]]] = []
        if isinstance(node, ast.Assign):
            pairs = [(target, [node.value]) for target in node.targets]
        elif isinstance(node, ast.AnnAssign) and node.value:
            pairs = [(node.target, [node.value])]
        elif isinstance(node, ast.For | ast.comprehension) and isinstance(
            node.iter, ast.Tuple | ast.List | ast.Set
        ):
            pairs = [(node.target, node.iter.elts)]
        elif isinstance(node, ast.Global | ast.Nonlocal):
            yield from ((name, None) for name in node.names)
        elif isinstance(node, ast.Import | ast.ImportFrom):
            yield from ((a.asname or a.name.partition(".")[0], None) for a in node.names)
        elif isinstance(node, ast.ExceptHandler | ast.MatchAs | ast.MatchStar) and node.name:
            yield node.name, None
        elif isinstance(node, ast.MatchMapping) and node.rest:
            yield node.rest, None
        elif isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            yield node.name, None
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node not in known:
            yield node.id, None
        for target, values in pairs:
            if isinstance(target, ast.Name):
                known.add(target)
                yield from ((target.id, value) for value in values)
        if not isinstance(node, SCOPES):
            left += ast.iter_child_nodes(node)


class Place(NamedTuple):
    """Where an expression is: what its names mean, and which call of its function runs."""

    source: Source
    scope: ast.AST
    frame: FrameType | None


Written = list[tuple[ast.expr, Place]]  # texts and f-strings


class Writers:
    def __init__(self, test_files: set[str]) -> None:
        self.test_files = test_files  # those that pytest collected
        # By statement: the texts that it is made of, or None if a call did not show that it
        # was written in the tests.
        self.made_of: dict[str, set[str] | None] = {}
        self.sources: dict[str, Source | None] = {}
        self.asked: dict[tuple[int, int, str], tuple[CodeType, list[ast.Call]]] = {}

    def add(self, other: dict[str, set[str] | None]) -> None:
        for text, found in other.items():
            before = self.made_of.get(text, set())
            self.made_of[text] = None if None in (before, found) else before | found

    def note(self, text: str, name: str, statements: Iterable[str], frame: FrameType) -> None:
        """`frame` calls DuckDB's function `name` with this text. Must not raise."""
        left = [s for s in statements if self.made_of.get(s, ()) is not None]
        if not left:
            return
        try:
            found = self.made(self.arguments(frame, name, 0, ("query",), 0), text)
        except Exception:  # code that this does not understand
            found = None
        self.add({s: None if found is None else {one_space(s), *found} for s in left})

    def source(self, path: str) -> Source | None:
        """None if it is not a test file."""
        if path not in self.sources:
            real = one_name(os.path.realpath(path))
            ours = {one_name(os.path.realpath(each)) for each in self.test_files}
            is_test = real in ours or os.path.basename(path) == "conftest.py"
            self.sources[path] = Source(path) if is_test else None
        return self.sources[path]

    def calls(self, frame: FrameType, source: Source, name: str) -> list[ast.Call]:
        """The calls of `name` that can be the one that runs: where pytest has rewritten an
        assert, older versions only tell which statement it is."""
        key = id(frame.f_code), frame.f_lasti, name
        if key not in self.asked:
            at = next(islice(frame.f_code.co_positions(), frame.f_lasti // 2, None))
            line, last, column, end = at
            if None in at:
                line = last = frame.f_lineno
                nodes = [n for n in source.calls if n.lineno <= line <= n.end_lineno]
            else:
                start, stop = (line, column), (last, end)
                spans = [
                    (n, (n.lineno, n.col_offset), (n.end_lineno, n.end_col_offset))
                    for n in source.calls
                ]
                nodes = [n for n, first, final in spans if (first, final) == (start, stop)]
                nodes = nodes or [n for n, a, b in spans if start <= a and b <= stop]
            nodes = [n for n in nodes if called(n) == name]
            self.asked[key] = frame.f_code, nodes  # the code too, or another could get its id
        return self.asked[key][1]

    def arguments(
        self, frame: FrameType | None, name: str, at: int, keywords: tuple[str, ...], depth: int
    ) -> Written | None:
        """What the running call gives a function for one of its parameters."""
        source = self.source(frame.f_code.co_filename) if frame else None
        if not source:
            return None
        found: Written = []
        for call in self.calls(frame, source, name):
            if any(isinstance(a, ast.Starred) for a in call.args):
                return None
            given = [k.value for k in call.keywords if k.arg in keywords] or call.args[at : at + 1]
            place = Place(source, source.scope(call), frame)
            values = self.values(given[0], place, depth) if given else None
            if values is None:
                return None
            found += values
        return found

    def values(self, node: ast.expr, place: Place, depth: int) -> Written | None:
        """All that an expression can be, if each of these is written in the tests."""
        if depth > DEEP:
            return None
        if isinstance(node, ast.JoinedStr) or None not in joined(node):
            return [(node, place)]
        inside: list[ast.expr] | None = None
        if isinstance(node, ast.Call):
            name = called(node)
            if name in ("dedent", "cleandoc") and len(node.args) == 1:
                inside = node.args
            elif name in ("strip", "lstrip", "rstrip") and not node.args:
                inside = [node.func.value] if isinstance(node.func, ast.Attribute) else None
        elif isinstance(node, ast.IfExp):
            inside = [node.body, node.orelse]
        elif isinstance(node, ast.Name):
            source, scope, _ = place
            if isinstance(scope, FUNCTIONS):
                names = source.names(scope)
                if node.id in names:
                    inside = None if node.id in parameters(scope) else names[node.id]
                elif node.id in parameters(scope):
                    return self.parameter(node.id, place, depth + 1)
                elif isinstance(source.parents[scope], ast.Module | ast.ClassDef):
                    scope = source.tree
            if scope is source.tree:
                inside = source.names(scope).get(node.id)
                place = Place(source, scope, None)
        if inside is None:
            return None
        found = [self.values(each, place, depth + 1) for each in inside]
        return None if None in found else [one for each in found for one in each]

    def parameter(self, name: str, place: Place, depth: int) -> Written | None:
        source, function, frame = place
        rows = [
            row
            for mark in function.decorator_list
            if isinstance(mark, ast.Call) and called(mark) == "parametrize"
            for row in parametrized(mark, name)
        ]
        if rows:
            everywhere = Place(source, source.tree, None)
            found = [row and self.values(row, everywhere, depth) for row in rows]
            return None if None in found else [one for each in found for one in each]
        while frame and frame.f_code.co_name in INSIDE:
            frame = frame.f_back
        if not frame or frame.f_code.co_name != function.name:
            return None
        given = function.args
        at = [each.arg for each in (*given.posonlyargs, *given.args)]
        method = isinstance(source.parents[function], ast.ClassDef) and not any(
            isinstance(mark, ast.Name) and mark.id == "staticmethod"
            for mark in function.decorator_list
        )
        place_of = at.index(name) - method if name in at else len(at)
        return self.arguments(frame.f_back, function.name, place_of, (name,), depth)

    def made(self, written: Written | None, text: str) -> set[str] | None:
        """The texts in the gaps of an f-string, if one of these is or makes the text."""
        text = one_space(text)
        for node, place in written or ():
            parts = joined(node)
            if None not in parts:
                if one_space("".join(parts)) == text:
                    return set()
                continue
            gaps = Pattern(parts).gaps(text)
            found = None if gaps is None else self.filled(node, parts, gaps, place)
            if found is not None:
                return found
        return None

    def filled(
        self, node: ast.JoinedStr, parts: tuple[str | None, ...], gaps: list[str], place: Place
    ) -> set[str] | None:
        same = groupby(node.values, key=lambda value: isinstance(value, ast.FormattedValue))
        put_in = [list(group) for is_gap, group in same if is_gap]
        found: set[str] = set()
        before, left = "", iter(zip(gaps, put_in, strict=True))
        for part in parts:
            if part is not None:
                before += part
                continue
            gap, values = next(left)
            in_quotes = before.count("'") % 2 == 1
            before += gap
            if "'" not in gap if in_quotes else is_value(gap):
                continue
            if len(values) > 1:
                return None
            inner = self.made(self.values(values[0].value, place, 1), gap)
            if inner is None:
                return None
            found |= {gap, *inner}
        return found


def called(node: ast.Call) -> str:
    return getattr(node.func, "attr", getattr(node.func, "id", ""))


def parameters(function: ast.AST) -> set[str]:
    return {node.arg for node in ast.walk(function.args) if isinstance(node, ast.arg)}


def parametrized(mark: ast.Call, name: str) -> list[ast.expr | None]:
    """What a mark gives a parameter: None for what is not written there. Empty if nothing."""
    if len(mark.args) < 2:
        return [None]
    names, rows = mark.args[:2]
    if isinstance(names, ast.Constant) and isinstance(names.value, str):
        given = [each.strip() for each in names.value.split(",") if each.strip()]
    elif isinstance(names, ast.Tuple | ast.List):
        given = [getattr(each, "value", None) for each in names.elts]
    else:
        return [None]
    if name not in given:
        return []
    if not isinstance(rows, ast.Tuple | ast.List):
        return [None]
    found: list[ast.expr | None] = []
    for row in rows.elts:
        cells = [row]
        if isinstance(row, ast.Call) and called(row) == "param":
            cells = row.args
        elif len(given) > 1:
            cells = row.elts if isinstance(row, ast.Tuple | ast.List) else []
        found.append(cells[given.index(name)] if len(cells) == len(given) else None)
    return found or [None]
