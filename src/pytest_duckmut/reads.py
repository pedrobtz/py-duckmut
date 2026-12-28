"""Which tests may read a view in a way that cannot be changed.

Such a test might notice a change that no other test does, so nothing that the others
let through can be said to survive.
"""

from __future__ import annotations

import re

import duckdb

from pytest_duckmut.record import CREATE, NAME, NOT_CHANGED, Recorder, split_name

WORD = re.compile(r"\w+")
NOT_NAMES = re.compile(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/", re.S)  # strings and comments
MACRO = re.compile(
    rf"{CREATE}(?:macro|function)\s+(?:if\s+not\s+exists\s+)?({NAME}(?:\.{NAME})*)", re.I
)
FROM_STRING = re.compile(r"\bquery(?:_table)?\s*\(", re.I)  # these take a query or a name

MACROS = "it may also read the view through a macro"


def words(text: str) -> set[str]:
    return set(WORD.findall(NOT_NAMES.sub(" ", text.lower())))


class Reads:
    """What reads one view, by the text of all that the suite ran."""

    def __init__(self, recorder: Recorder, view: str) -> None:
        texts: dict[str, set[str]] = {}
        names: dict[str, set[str]] = {}
        for catalog in recorder.catalogs.values():
            for (*_, name), found in catalog.views.items():
                read, start = recorder.reads(found.sql)
                texts.setdefault(name, set()).update(words(found.sql))
                known = {n[-1].lower() for n in read}
                names.setdefault(name, set()).update(words(found.sql) if start is None else known)
        # The view, and the views that read it.
        self.readers = closure({view.partition(".")[2].lower()}, names)
        macros = {name: used for name, used in self.macros(recorder) if used & self.readers}
        hidden = closure(set(macros), {**texts, **dict(self.macros(recorder))}) if macros else set()
        self.unread: dict[str, str] = {}  # why, by test
        for (test, text), unread in recorder.ran.items():
            named = words(text)
            if FROM_STRING.search(text):
                named, unread = set(WORD.findall(text.lower())), NOT_CHANGED
            if named & hidden:
                self.unread[test] = MACROS
            elif unread and named & self.readers:
                self.unread.setdefault(test, unread)

    @staticmethod
    def macros(recorder: Recorder) -> list[tuple[str, set[str]]]:
        """Each macro that the suite made, and the words in it."""
        found = []
        for text in recorder.creating:
            try:
                statements = recorder.connection.extract_statements(text)
            except duckdb.Error:
                continue
            for sql in (s.query for s in statements):
                found += [(split_name(m[1])[-1].lower(), words(sql)) for m in MACRO.finditer(sql)]
        return found


def closure(names: set[str], uses: dict[str, set[str]]) -> set[str]:
    """The names, and all that use one of them, also through others."""
    found, more = set(), names
    while more:
        found |= more
        more = {name for name, used in uses.items() if used & more} - found
    return found
