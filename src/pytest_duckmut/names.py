"""Which views, macros and functions the text of a statement names."""

from __future__ import annotations

import re
from collections.abc import Collection
from typing import Any

WORD = re.compile(r"\w+")
# Names in quotes, which stay, and strings and comments.
QUOTED = re.compile(
    r"""("(?:[^"]|"")*")|\be'(?:[^'\\]|\\.|'')*'|'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/""", re.S | re.I
)
FROM_STRING = re.compile(r"\bquery(?:_table)?\s*\(", re.I)  # these take a query or a name

# What DuckDB replaces by its value when it plans a query: a variable, a setting, what USE
# chose, the clock.
SESSION = re.compile(
    r"\b(?:getvariable|current_(?:setting|database|schemas?|catalog)|in_search_path|txid_current"
    r'|now|today|ago|transaction_timestamp)\b"?\s*\('
    r"|\b(?:get_)?current_(?:date|time(?:stamp)?|catalog|schema|localtime(?:stamp)?)\b"
    r"|\blocaltime(?:stamp)?\b",
    re.I,
)
DEFINITIONS = """
SELECT view_name, sql FROM duckdb_views() WHERE NOT internal
UNION ALL
SELECT function_name, macro_definition FROM duckdb_functions()
WHERE NOT internal AND macro_definition IS NOT NULL
"""


def without_strings(text: str) -> str:
    """The text without its strings and comments, unless a string can have a query in it."""
    if FROM_STRING.search(text):
        return text.replace("''", "'")
    return QUOTED.sub(lambda found: found[1] or " ", text)


class Names:
    """Some names, in small letters, to look for in a text."""

    def __init__(self, names: Collection[str]) -> None:
        self.words = {name for name in names if WORD.fullmatch(name)}
        self.others = set(names) - self.words  # such as "daily-sales"

    def within(self, text: str) -> set[str]:
        text = without_strings(text).lower()
        others = {n for n in self.others if n in text or n.replace('"', '""') in text}
        return self.words & set(WORD.findall(text)) | others


def closure(names: set[str], uses: dict[str, set[str]]) -> set[str]:
    """The names, and all that use one of them, also through others."""
    found, more = set(), names
    while more:
        found |= more
        more = {name for name, used in uses.items() if used & more} - found
    return found


def uses_session(con: Any, sql: str) -> bool:
    """Whether a query's plan has a value of the session, also through a view or macro."""
    if SESSION.search(without_strings(sql)):
        return True
    made = [(name.lower(), text) for name, text in con.execute(DEFINITIONS).fetchall()]
    direct = {name for name, text in made if SESSION.search(without_strings(text))}
    if not direct:
        return False
    names, uses = Names({name for name, _ in made}), {}
    for name, text in made:
        uses.setdefault(name, set()).update(names.within(text))
    return bool(Names(closure(direct, uses)).within(sql))
