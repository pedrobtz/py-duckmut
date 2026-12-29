"""Where a text is written: only in the tests, or also in the rest of the project.

A test often reads a view with a query of its own, and a change of that says little about the
project's SQL. To leave out a query of the project would hide a hole, so a query is only
left out if `writers` saw the tests write it and no other file has its text, or may make it.
"""

from __future__ import annotations

import ast
import codecs
import os
import re
import unicodedata
import warnings
from collections.abc import Collection, Iterable, Iterator
from functools import cache
from itertools import groupby
from pathlib import Path

from pytest_duckmut.record import Recorder
from pytest_duckmut.sources import Files

SKIP = ("*.egg", ".*", "_darcs", "build", "CVS", "dist", "node_modules", "venv", "{arch}")
MOST = 5_000_000  # bytes of a Python file to parse, which takes about a second for each million
UNREADABLE = (OSError, SyntaxError, ValueError, RecursionError, MemoryError)

# Words that say nothing about whose query it is.
SQL = {
    *re.findall(
        r"\w+",
        "all and any as asc avg between by case cast count cross desc describe distinct else end"
        " except exists false filter first from full group having ilike in inner intersect interval"
        " is join last lateral left like limit max min natural not null nulls offset on or order"
        " outer over partition pivot qualify right row_number select semi show sum summarize table"
        " then true union unpivot using values when where window with",
    )
}
STARTS = {"from", "with", "pivot", "unpivot", "values", "table", "summarize", "describe", "show"}
WORD = re.compile(r"[^\W\d]\w*")
QUOTED = re.compile(r"(?:'[^']*')+")
VALUE = re.compile(
    r"""-?\d[\d._]*(?:e[+-]?\d+)?|(?:[^\W\d]\w*|"[^"]*")(?:\.(?:\w+|"[^"]*"))*""", re.I
)
CONSTANTS = {"true", "false", "null"}
COMMENT = re.compile(r"""('[^']*'?|"[^"]*"?)|--[^\n]*|/\*.*?(?:\*/|\Z)""", re.S)
FORMAT = re.compile(
    r"(?<!\{)\{++[^{}]*+\}+|%(?:\(\w+\))?[sdifr]"
)  # a gap for .format(), % or a template

Parts = tuple[str | None, ...]  # of a text, with None for what is only known when it runs


def one_name(path: str) -> str:
    """The same for the same file, whatever the system does with letters and slashes."""
    return unicodedata.normalize("NFC", path.replace(os.sep, "/")).casefold()


def one_space(text: str) -> str:
    return " ".join(text.split()).strip("; ")


def words(text: str) -> set[str]:
    return {word.lower() for word in WORD.findall(text)}


# --- the texts of a file ----------------------------------------------------------------


def joined(node: ast.AST) -> Parts:
    """The parts of a text, an f-string or a sum of them."""
    parts: list[str | None] = []
    left = [node]
    while left:
        each = left.pop()
        if isinstance(each, ast.BinOp) and isinstance(each.op, ast.Add):
            left += [each.right, each.left]
        elif isinstance(each, ast.JoinedStr):
            left += reversed(each.values)
        else:
            text = isinstance(each, ast.Constant) and isinstance(each.value, str)
            parts.append(each.value if text else None)
    same = groupby(parts, key=lambda part: part is None)
    return tuple(None if gap else "".join(group) for gap, group in same)


def parsed(source: str | bytes) -> ast.Module:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ast.parse(source)


def python_texts(tree: ast.Module) -> Iterator[tuple[ast.AST, Parts]]:
    """Each text in Python code that can be a query or a part of one."""
    inside = set()  # of a sum that was seen as a whole
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if id(node) not in inside:
                yield node, joined(node)
            inside |= {id(node.left), id(node.right)}
        elif isinstance(node, ast.JoinedStr) or (
            isinstance(node, ast.Constant) and isinstance(node.value, str)
        ):
            yield node, joined(node)


def statements(parts: Parts) -> Iterator[Parts]:
    """The whole text, and also each statement if it has several."""
    yield parts
    if not any(part and ";" in part for part in parts):
        return
    current: list[str | None] = []
    for part in parts:
        first, *others = [None] if part is None else part.split(";")
        current.append(first)
        for other in others:
            yield tuple(current)
            current = [other]
    yield tuple(current)


def pieces(name: str, text: str) -> Iterator[str]:
    """Each text in a file that can be a query, if all of it is known."""
    texts = (
        (parts for _, parts in python_texts(parsed(text))) if name.endswith(".py") else [(text,)]
    )
    for parts in texts:
        if len(parts) == 1 and parts[0] is not None:
            yield from (one_space(piece) for (piece,) in statements(parts))


def patterns(name: str, text: str) -> Iterator[Pattern]:
    """Each query with gaps in a file: an f-string, a sum, or a text for `.format()` or `%`."""
    texts = (
        (parts for _, parts in python_texts(parsed(text))) if name.endswith(".py") else [(text,)]
    )
    for whole in texts:
        for parts in statements(whole):
            if len(parts) == 1 and parts[0] is not None:
                parts = tuple(with_gaps(parts[0]))
            if None in parts and (pattern := Pattern(parts)).is_query:
                yield pattern


# --- a text with gaps -------------------------------------------------------------------


class Pattern:
    """A text with gaps. It looks for one part after the other, so it takes no long time."""

    def __init__(self, parts: Parts) -> None:
        spaced = [part and re.sub(r"\s+", " ", part) for part in parts]
        if spaced[0]:
            spaced[0] = " " + spaced[0].lstrip("; ")
        if spaced[-1]:
            spaced[-1] = spaced[-1].rstrip("; ") + " "
        self.parts = [part for part in spaced if part != ""]
        known = " ".join(part for part in self.parts if part)
        self.longest = max((part for part in self.parts if part), key=len, default="")
        found = words(known)
        self.telling = len(found - SQL)  # words that say whose it is
        first = WORD.search(self.parts[0] or "") if self.parts else None
        self.is_query = "select" in found or bool(first and first[0].lower() in STARTS)

    def gaps(self, text: str) -> list[str] | None:
        """What this text, with single spaces, has in the gaps; None if it does not fit."""
        text = f" {text} "
        at, found = 0, []
        for i, part in enumerate(self.parts):
            if part is None:
                continue
            # The spaces around an empty gap are one in the text.
            start = at - 1 if at and part[0] == text[at - 1] == " " else at
            if i == 0:
                place = 0 if text.startswith(part) else -1
            elif i == len(self.parts) - 1:
                place = len(text) - len(part) if text.endswith(part) else -1
            else:
                place = text.find(part, start)
            if place < start:
                return None
            if i:
                found.append(text[at:place])
            at = place + len(part)
        if self.parts and self.parts[-1] is None:
            found.append(text[at:])
        return [one_space(gap) for gap in found]


def is_value(text: str) -> bool:
    """Whether it is only names, numbers and texts, so that no operator, function or clause of
    the project can be in it. `price - discount` is not one, and neither is `2026-01-02`."""
    items = QUOTED.sub("0", text).split(",")
    return all(
        item in ("", "*") or (VALUE.fullmatch(item) and not words(item) & (SQL - CONSTANTS))
        for item in (item.strip(" ()[]") for item in items)
    )


# --- the project ------------------------------------------------------------------------


def also_in(path: Path, wanted: Collection[str]) -> set[str]:
    """Those of the texts that a file of the project has, or may have made."""
    try:
        source = path.read_bytes()
    except OSError:
        return set()
    if not path.name.lower().endswith(".py"):
        text = decoded(source)
        texts: Iterable[Parts] = [(text,), (COMMENT.sub(lambda m: m[1] or " ", text),)]
    elif not any(key in source.lower() for key in set(map(rare_word, wanted))):
        return set()  # as most files, and to parse them takes long
    else:
        try:
            if len(source) > MOST:
                raise ValueError
            texts = [parts for _, parts in python_texts(parsed(source))]
        except UNREADABLE:
            there = words(re.sub(r"\\.", " ", decoded(source)))
            return {text for text in wanted if words(text) <= there}
    found: set[str] = set()
    together = "\n".join(f" {text} " for text in wanted)  # one search in this is fast
    for parts in texts:
        for each in statements(parts):
            if len(each) == 1 and each[0] is not None:
                found.add(one_space(each[0]))
                each = tuple(with_gaps(each[0]))
            if None in each:
                pattern = Pattern(each)
                if pattern.longest in together and (pattern.telling >= 2 or pattern.is_query):
                    found |= {text for text in wanted if pattern.gaps(text) is not None}
    return found.intersection(wanted)


@cache
def rare_word(text: str) -> bytes:
    """A word without which a file does not have this text."""
    found = words(text)
    return b"select" if "select" in found else max(found, key=len, default="").encode()


def decoded(source: bytes) -> str:
    if source.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return source.decode("utf-16", "replace")
    try:
        return source.decode("utf-8-sig")
    except UnicodeDecodeError:
        return source.decode("latin-1")


def with_gaps(text: str) -> Iterator[str | None]:
    """The parts of a text that is for `.format()`, for `%` or for a template."""
    for i, part in enumerate(FORMAT.split(text)):
        if i:
            yield None
        if part:
            yield part


def find_those_of_tests(recorder: Recorder, root: Path) -> None:
    """Mark each query that is written only in the tests. A view is never one of these."""
    queries = [e for e in recorder.recorded.values() if e.mutants and not (e.view or e.file)]
    if not queries:
        return
    files = Files(root, SKIP, (".py", ".sql")).paths()
    paths = {one_name(os.path.realpath(path)): path for path in files}
    ours = {one_name(os.path.realpath(path)) for path in recorder.test_files}
    ours |= {name for name, path in paths.items() if path.name == "conftest.py"}
    made_of = {}
    for i, entry in enumerate(queries):
        found = [recorder.writers.made_of.get(text) for text in entry.texts]
        if None not in found:
            made_of[i] = set().union(*found)
    wanted = set().union(*made_of.values())
    for name, path in paths.items():
        if wanted and name not in ours:
            wanted -= also_in(path, wanted)
    for i, texts in made_of.items():
        queries[i].in_tests = texts <= wanted
