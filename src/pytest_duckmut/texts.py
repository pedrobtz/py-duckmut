"""Where a text is written: only in the tests, or also in the rest of the project.

A test often reads a view with a query of its own, and a change of that says little about the
project's SQL. To leave out a query of the project would hide a hole, so a query is only
left out if all of it is known to come from a test file or a conftest.py. An f-string is known
if what is in its gaps is a plain value, or is written in the tests too.
"""

from __future__ import annotations

import ast
import codecs
import os
import re
import unicodedata
import warnings
from collections.abc import Collection, Iterable, Iterator
from contextlib import suppress
from functools import cache
from itertools import groupby
from pathlib import Path

from pytest_duckmut.record import Recorder
from pytest_duckmut.sources import Files

SKIP = ("*.egg", ".*", "_darcs", "build", "CVS", "dist", "node_modules", "venv", "{arch}")
MOST = 5_000_000  # bytes of a Python file to parse, which takes about a second for each million
DEEP = 2  # f-strings in the gaps of an f-string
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
QUOTED = re.compile(r"'[^']*'?")
VALUE = re.compile(r"[\w\s.,:/\\\"~@$%()\[\]-]*")  # without what is in quotes
CALL = re.compile(r"\w\s*\(")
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
    """Whether it is only names, numbers and texts, so nothing that a change could be in."""
    rest = QUOTED.sub(" ", text)
    if not WORD.search(rest) and not re.search(r"\d", rest):
        return True
    return bool(VALUE.fullmatch(rest)) and not CALL.search(rest) and not words(rest) & SQL


# --- the tests and the project ----------------------------------------------------------


def literals(node: ast.AST) -> Iterator[ast.AST]:
    """The texts that a value is made of, but not those that it gives to a function."""
    if isinstance(node, ast.Call):
        function = node.func
        name = getattr(function, "attr", getattr(function, "id", ""))
        inside = node.args if name in ("dedent", "cleandoc") else [getattr(function, "value", None)]
    else:
        yield node
        inside = ast.iter_child_nodes(node)
    for each in inside:
        if each:
            yield from literals(each)


def expected(tree: ast.Module) -> set[int]:
    """The nodes of texts that are compared, or that have a name which is.

    `assert build("t") == "SELECT x FROM t"` has the text of a query of the project.
    """
    sides = [
        s for n in ast.walk(tree) if isinstance(n, ast.Compare) for s in (n.left, *n.comparators)
    ]
    names = {side.id for side in sides if isinstance(side, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign | ast.AnnAssign) and node.value:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id in names for t in targets):
                sides.append(node.value)
    return {id(node) for side in sides for node in literals(side)}


class Tests:
    """The texts in the test files."""

    def __init__(self, paths: Iterable[str | Path]) -> None:
        self.whole: set[str] = set()
        self.patterns: list[Pattern] = []
        for path in paths:
            with suppress(*UNREADABLE):
                self.read(Path(path).read_bytes())

    def read(self, source: bytes) -> None:
        tree = parsed(source)
        no_proof = expected(tree)
        for node, parts in python_texts(tree):
            if id(node) in no_proof or (None in parts and not isinstance(node, ast.JoinedStr)):
                continue
            for each in statements(parts):
                if None in each:
                    self.patterns.append(Pattern(each))
                else:
                    self.whole.add(one_space("".join(each)))

    def wrote(self, text: str, depth: int = 0) -> set[str] | None:
        """The texts that this one is made of, if all are written here; None if not."""
        if text in self.whole:
            return {text}
        for pattern in self.patterns if depth <= DEEP else ():
            # Whoever writes `f"SELECT {x} FROM {y}"` did not write each query that fits it.
            gaps = pattern.gaps(text) if pattern.telling >= (1 if depth else 2) else None
            if gaps is None:
                continue
            made_of = [self.wrote(gap, depth + 1) for gap in gaps if not is_value(gap)]
            if None not in made_of:
                return {text}.union(*made_of)
        return None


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
    ours = {one_name(os.path.realpath(path)): Path(path) for path in recorder.test_files}
    ours |= {name: path for name, path in paths.items() if path.name == "conftest.py"}
    tests, made_of = Tests(ours.values()), {}
    for i, entry in enumerate(queries):
        found = [tests.wrote(one_space(text)) for text in entry.texts]
        if None not in found:
            made_of[i] = set().union(*found)
    wanted = set().union(*made_of.values())
    for name, path in paths.items():
        if wanted and name not in ours:
            wanted -= also_in(path, wanted)
    for i, texts in made_of.items():
        queries[i].in_tests = texts <= wanted
