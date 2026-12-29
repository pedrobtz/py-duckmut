"""Where the text of a query or view was written.

DuckDB keeps a view on one line, so its lines come from the CREATE VIEW that the suite
ran. If that statement, or a query, is a whole statement of a .sql file, they are lines
of that file. What is not certain is left out.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Collection, Iterator
from contextlib import suppress
from fnmatch import fnmatch
from functools import cached_property
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

import duckdb

from pytest_duckmut.mutate import lines
from pytest_duckmut.record import (
    COMMENT,
    CREATES_VIEW,
    NAME,
    STARTS,
    Recorded,
    Recorder,
    split_name,
)
from pytest_duckmut.tree import parse, walk

VIEW_NAME = re.compile(
    rf"\s*(?:if\s+not\s+exists\s+)?({NAME}(?:\s*\.\s*{NAME})*)", re.I
)  # after CREATE VIEW


class Written(NamedTuple):
    """A CREATE VIEW statement that the suite ran."""

    statement: str
    create: int  # where it starts, after any comments
    select: int  # where its SELECT starts


class Files:
    """The .sql files under a directory, or those with other suffixes."""

    def __init__(
        self, root: Path, skip: Collection[str], suffix: str | tuple[str, ...] = ".sql"
    ) -> None:
        self.root, self.skip = root, skip  # patterns for directories, as pytest has them
        self.suffix = suffix

    def paths(self) -> Iterator[Path]:
        for folder, inside, names in os.walk(self.root):
            inside[:] = [
                name
                for name in inside
                if not any(fnmatch(name, pattern) for pattern in self.skip)
                and not Path(folder, name, "pyvenv.cfg").exists()
            ]
            yield from (Path(folder, name) for name in names if name.lower().endswith(self.suffix))

    @cached_property
    def texts(self) -> dict[str, str]:
        found = {}
        for path in self.paths():
            with suppress(OSError, UnicodeDecodeError):
                found[path.relative_to(self.root).as_posix()] = path.read_text("utf-8")
        return found

    def find(self, statement: str) -> tuple[str, int] | None:
        """The one file that has this as a whole statement, and the lines before it."""
        text = statement.replace("\r\n", "\n")  # as read_text() gives it, or it was read as bytes
        text = text.strip().rstrip(";").rstrip()
        whole = re.compile(rf"(?:\A|;)\s*({re.escape(text)})\s*(?:;|\Z)")
        found = [(name, m) for name, sql in self.texts.items() for m in whole.finditer(sql)]
        if len(found) != 1:
            return None
        ((name, match),) = found
        return name, match.string[: match.start(1)].count("\n")


def locate(recorder: Recorder, files: Files) -> None:
    """Give each recorded query and view its lines, and its file."""
    written = views_written(recorder)
    for entry in recorder.recorded.values():
        if entry.view is None:
            blank = entry.sql[: len(entry.sql) - len(entry.sql.lstrip())].count("\n")
            place = files.find(entry.sql)
            entry.file, before = place or (None, 0)
            entry.lines = {m.name: before + m.line - blank for m in entry.mutants.values()}
        else:
            locate_view(recorder, files, entry, written)


def views_written(recorder: Recorder) -> dict[str, dict[tuple[str, ...], Written]]:
    """Every CREATE VIEW that ran, by the view's name without its schema.

    Those that differ only in a temporary folder count as one, by their text without it.
    """
    without = recorder.passing.without
    found: dict[str, dict[tuple[str, ...], Written]] = {}
    for text in recorder.creating:
        try:
            statements = [s.query for s in recorder.connection.extract_statements(text)]
        except duckdb.Error:
            continue
        for statement in statements:
            for create in CREATES_VIEW.finditer(statement):
                name = VIEW_NAME.match(statement, create.end())
                if not name:
                    continue
                for start in STARTS.finditer(statement, name.end()):
                    try:
                        parse(recorder.own, statement[start.start() :])
                    except ValueError:
                        continue
                    last = split_name(name[1])[-1].lower()
                    one = Written(statement, create.start(), start.start())
                    cuts = (0, one.create, one.select, None)
                    parts = (statement[a:b] for a, b in pairwise(cuts))
                    found.setdefault(last, {}).setdefault(tuple(map(without, parts)), one)
                    break
    return found


def locate_view(
    recorder: Recorder,
    files: Files,
    entry: Recorded,
    written: dict[str, dict[tuple[str, ...], Written]],
) -> None:
    same = [
        one
        for one in written.get(entry.view.partition(".")[2].lower(), {}).values()
        if meaning(recorder, one.statement[one.select :]) == meaning(recorder, entry.normal)
    ]
    if len(same) != 1:
        return
    ((statement, create, select),) = same
    place, start = files.find(statement), 0
    if not place:  # it can be `"CREATE VIEW v AS " + Path("v.sql").read_text()`
        start = after_as(statement, create, select)
        place = files.find(statement[start:])
    text = statement[start:]
    leading = text[: len(text) - len(text.lstrip())].count("\n")
    if place:
        entry.file, before = place[0], place[1] - leading + statement[start:select].count("\n")
    else:
        before = statement[create:select].count("\n")
    at = lines(recorder.own, statement[select:], [*entry.mutants.values()])
    entry.lines |= {name: before + line for name, line in at.items()}


def after_as(statement: str, create: int, select: int) -> int:
    """Where the text after the AS of a CREATE VIEW starts, with the comments before its SELECT."""
    for found in re.finditer(r"\bas\b", statement[create:select], re.I):
        start = create + found.end()
        if not COMMENT.sub(lambda m: m[1] or "", statement[start:select]).strip():
            return start
    return select


def meaning(recorder: Recorder, sql: str) -> str:
    """The query for a comparison. DuckDB keeps the columns of an EXCLUDE in no order."""
    tree = parse(recorder.own, recorder.passing.without(recorder.without_layout(sql)))
    for _, node in walk(tree):
        node.pop("query_location", None)
        node.pop("query_location_length", None)
        for key in ("exclude_list", "qualified_exclude_list"):
            if node.get(key):
                node[key].sort(key=json.dumps)
    return json.dumps(tree)
