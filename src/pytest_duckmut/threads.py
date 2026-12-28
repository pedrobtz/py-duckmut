"""One DuckDB thread while tests are judged.

With more, rows without an ORDER BY come in another order each time, and so a change can
be noticed in one run and not in the next. The number belongs to the database, not to a
connection, and a second `connect` to a file must not ask for another one than the first.
So it is set after connecting, before each call that DuckDB gets. A cursor sets it: that
has its own transaction and result, whatever state the test's connection is in.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING
from weakref import WeakSet, ref

import duckdb

if TYPE_CHECKING:
    from pytest_duckmut.record import Call


class Threads:
    def __init__(self) -> None:
        connection = duckdb.DuckDBPyConnection  # its methods before they are wrapped
        self.cursor, self.execute = connection.cursor, connection.execute
        self.one = False
        self.used: WeakSet[duckdb.DuckDBPyConnection] = WeakSet()
        self.uses_default = False  # Python's object for it does not last

    def look(self, call: Call) -> None:
        """Before a call."""
        if self.one:
            self.set_one(call.connection)
        elif call.is_default:
            self.uses_default = True
        else:
            self.used.add(call.connection)

    def set_one(self, con: duckdb.DuckDBPyConnection) -> None:
        if self.number(con) != 1:
            self.number(con, 1)

    @contextmanager
    def only_one(self) -> Iterator[None]:
        """Until the end. Then the connections that the suite had before get theirs back."""
        lasting = [ref(con) for con in self.used]
        if self.uses_default:
            lasting.append(duckdb.default_connection)
        # Two can have the same database, so read them all before setting any.
        before = [(con, self.number(con())) for con in lasting]
        self.one = True
        try:
            for con, _ in before:
                self.number(con(), 1)
            yield
        finally:
            self.one = False
            for con, number in before:
                self.number(con(), number)

    def number(self, con: duckdb.DuckDBPyConnection | None, new: int | None = None) -> int | None:
        """The database's number of threads, after setting it if there is a new one.

        None if the connection is gone or closed, or its settings are locked.
        """
        if con is None:
            return None
        try:
            cursor = self.cursor(con)
            try:
                if new:
                    self.execute(cursor, f"SET threads = {new}")
                rows = self.execute(cursor, "SELECT current_setting('threads')")
                return rows.fetchone()[0]
            finally:
                cursor.close()
        except duckdb.Error:
            return None
