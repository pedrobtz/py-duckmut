"""Which tests may read a view in a way that cannot be changed.

Such a test might notice a change that no other test does, so nothing that the others
let through can be said to survive.
"""

from __future__ import annotations

import re

import duckdb

from pytest_duckmut.names import FROM_STRING, Names, closure
from pytest_duckmut.record import CREATE, NAME, NOT_CHANGED, Recorder, split_name

MADE = re.compile(
    rf"{CREATE}(view|macro|function)\s+(?:if\s+not\s+exists\s+)?({NAME}(?:\.{NAME})*)", re.I
)

MACROS = "it may also read the view through a macro"


class Reads:
    """What reads one view, by the text of all that the suite ran."""

    def __init__(self, recorder: Recorder, view: str) -> None:
        views = [(k[-1], v.sql) for c in recorder.catalogs.values() for k, v in c.views.items()]
        made = self.made(recorder)
        every = Names({name for *_, name, _ in views + made} | {view.partition(".")[2].lower()})
        texts: dict[str, set[str]] = {}
        names: dict[str, set[str]] = {}
        for name, sql in dict.fromkeys(views):
            named, reading = every.within(sql), recorder.reads(sql)
            texts.setdefault(name, set()).update(named)
            known = {n[-1].lower() for n in reading.names}
            names.setdefault(name, set()).update(known if reading.known else named)
        macros = [(name, every.within(sql)) for is_view, name, sql in made if not is_view]
        in_catalogs = set(names)
        for is_view, name, sql in made:
            if is_view and name not in in_catalogs:  # as when only a PIVOT reads it
                for used in (texts, names):
                    used.setdefault(name, set()).update(every.within(sql))
        # The view, and the views that read it.
        self.readers = closure({view.partition(".")[2].lower()}, names)
        hidden = {name for name, used in macros if used & self.readers}
        if hidden:
            hidden = closure(hidden, {**texts, **dict(macros)})
        self.unread: dict[str, str] = {}  # why, by test
        for (test, text), unread in recorder.ran.items():
            named = every.within(text)
            if FROM_STRING.search(text):
                unread = NOT_CHANGED
            if named & hidden:
                self.unread[test] = MACROS
            elif unread and named & self.readers:
                self.unread.setdefault(test, unread)

    @staticmethod
    def made(recorder: Recorder) -> list[tuple[bool, str, str]]:
        """Each view and macro that the suite made: if it is a view, its name and the statement."""
        found = []
        for text in recorder.creating:
            try:
                statements = recorder.connection.extract_statements(text)
            except duckdb.Error:
                continue
            for sql in (s.query for s in statements):
                for m in MADE.finditer(sql):
                    found.append((m[1].lower() == "view", split_name(m[2])[-1].lower(), sql))
        return found
