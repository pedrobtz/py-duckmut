"""Record the queries that tests run, and the views those queries read.

DuckDB's methods are replaced by wrappers. During a test a wrapper only notes the
text of the query and what the catalog says; the mutants are listed after the last
test, on a connection of our own.
"""

from __future__ import annotations

import functools
import re
import threading
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, NamedTuple

import duckdb

from pytest_duckmut.calls import _duckmut_wrapper
from pytest_duckmut.columns import Ask, Schema, Table
from pytest_duckmut.mutate import Mutant, mutants
from pytest_duckmut.tree import parse, tables, unparse

RUNS_NOW = ("execute", "executemany")
QUERIES = (*RUNS_NOW, "sql", "query", "from_query")
RELATIONS = (
    "table", "view", "values", "table_function", "read_csv", "from_csv_auto", "read_json",
    "read_parquet", "from_parquet", "from_df", "from_arrow", "query_df",
)  # fmt: skip

# The first argument's name, where it is a query or the name of a table.
FIRST = ("query", "table_name", "view_name")

OUTSIDE = "run outside a test's body, such as in a fixture"
NOT_SELECT = "not a SELECT"
NOT_SERIALISED = "a SELECT that DuckDB does not serialise, such as a PIVOT"
RELATION = "built with relation methods"
RAISED = "raised an error"
NOT_LAST = "a SELECT that is not the last statement of its string"
CHANGED = "a view that the same string may have changed before reading it"
NOT_TEXT = "not given as text"

SELECTS = ("SELECT", "MULTI")  # DuckDB makes several statements of a PIVOT
# Statements after which a name still means what it did.
KEEP_NAMES = {"SELECT", "INSERT", "UPDATE", "DELETE", "MERGE_INTO", "EXPLAIN"}

# Where the SELECT of a CREATE TABLE AS or an INSERT can start; creating a view reads nothing.
STARTS = re.compile(r"\b(?:with|select|from)\b", re.I)
READS_NOTHING = re.compile(
    r"\s*create\s+(?:or\s+replace\s+)?(?:temp(?:orary)?\s+)?(?:view|macro|function)\b", re.I
)

NAME = r'(?:"(?:[^"]|"")*"|[^\s".,()]+)'
VIEW = re.compile(
    rf"CREATE (?:TEMP )?VIEW {NAME}(?:\.{NAME})*(?: \({NAME}(?:, {NAME})*\))? AS (.*?);?", re.S
)


def unrecorded(error: Exception) -> str:
    first_line = str(error).partition("\n")[0]
    return f"could not be recorded: {type(error).__name__}: {first_line}"


def split_name(name: str) -> list[str]:
    parts = re.findall(NAME, name)
    return [p[1:-1].replace('""', '"') if p[0] == '"' else p for p in parts]


Name = tuple[str, ...]  # in a query, with or without a schema and database


@dataclass(frozen=True)
class View:
    name: str  # as its author wrote it, with its schema
    sql: str  # its SELECT


class Catalog:
    """What names meant on a connection when a query ran."""

    def __init__(self, ask: Ask) -> None:
        self.schema = Schema(ask)
        self.views: dict[Table, View] = {}
        for database, schema, name, sql in ask(
            "SELECT database_name, schema_name, view_name, sql FROM duckdb_views()"
            " WHERE NOT internal"
        ):
            found = VIEW.fullmatch(sql)
            shown = f"{'temp' if database == 'temp' else schema}.{name}"
            key = (database.lower(), schema.lower(), name.lower())
            self.views[key] = View(shown, found[1] if found else sql)
        ((searched,),) = ask("SELECT current_setting('search_path')")
        database, _ = self.schema.searched[0]
        self.searched = [("temp", "main"), self.schema.searched[0]]
        for entry in re.findall(rf"{NAME}(?:\.{NAME})?", searched.lower()):
            *where, last = split_name(entry)
            self.searched += [(where[0], last)] if where else [(database, last), (last, "main")]
        self.searched.append((database, "main"))

    def is_table(self, name: Name) -> bool:
        found = self.find(name)
        return found is not None and found not in self.views

    def find(self, name: Name, home: tuple[str, str] | None = None) -> Table | None:
        """The table or view that a name means, in a query or in a view of the schema `home`."""
        *where, last = (part.lower() for part in name)
        searched = [self.searched[0], *([home] if home else []), *self.searched[1:]]
        if len(where) == 1:
            searched = [s for s in searched if s[1] == where[0]]
            searched += [(database, where[0]) for database, _ in self.searched[1:]]
            searched.append((where[0], "main"))
        elif where:
            searched = [(where[0], where[1])]
        for place in searched:
            if (*place, last) in self.schema.tables or (*place, last) in self.views:
                return (*place, last)
        return None


class Parsed(NamedTuple):
    kind: str
    text: str
    names: tuple[Name, ...]  # the tables and views it reads, as it names them


@dataclass(frozen=True)
class Seen:
    """One statement that DuckDB was asked to run."""

    text: str
    reason: str | None = None  # why it is not mutated
    test: str | None = None  # whose body ran it
    names: tuple[Name, ...] = ()
    catalog: Catalog | None = None  # None if it reads none, or if it is not known


@dataclass
class Recorded:
    """A query or view that tests read, with its mutants."""

    view: str | None
    sql: str
    tests: dict[str, None] = field(default_factory=dict)  # a set that keeps its order
    mutants: dict[str, Mutant] = field(default_factory=dict)


class Recorder:
    def __init__(self) -> None:
        self.test: str | None = None  # whose body is running
        self.seen: dict[Seen, None] = {}
        self.not_mutated: Counter[tuple[str, str]] = Counter()  # by reason and text
        self.recorded: dict[tuple[str | None, str], Recorded] = {}
        self.parsed: dict[str, tuple[Parsed, ...]] = {}
        self.listed: dict[tuple[str, str], tuple[str, list[Mutant]]] = {}
        self.catalogs: dict[str, Catalog] = {}
        self.replaced: list[tuple[Any, str, Any, Any]] = []
        self.connection = duckdb.connect()
        execute = functools.partial(duckdb.DuckDBPyConnection.execute, self.connection)
        self.own = SimpleNamespace(execute=execute)  # DuckDB's method, not our wrapper
        self.lock = threading.Lock()  # for `connection`, because tests can use threads

    # --- DuckDB's methods ---------------------------------------------------------------

    def start(self) -> None:
        connection = duckdb.DuckDBPyConnection
        self.sql, self.execute = connection.sql, connection.execute
        for owner in (connection, duckdb):
            for name in QUERIES + RELATIONS:
                original = vars(owner).get(name)
                if original:
                    look = functools.partial(self.look, name, owner is duckdb)
                    wrapper = _duckmut_wrapper(original, look, self.done)
                    setattr(owner, name, wrapper)
                    self.replaced.append((owner, name, original, wrapper))

    def stop(self) -> None:
        """Put them back. A wrapper that someone imported then only passes calls on."""
        while self.replaced:
            owner, name, original, wrapper = self.replaced.pop()
            if vars(owner)[name] is wrapper:  # or something else has wrapped it since
                setattr(owner, name, original)

    @contextmanager
    def during(self, test: str | None) -> Iterator[None]:
        before, self.test = self.test, test
        try:
            yield
        finally:
            self.test = before

    # --- one call -----------------------------------------------------------------------

    def look(self, name: str, of_module: bool, args: tuple, kwargs: dict) -> list[Seen]:
        """What a call is about to run. Must not raise, or change anything a test can see."""
        if not self.replaced:
            return []
        given = [*args[not of_module :], *(kwargs[k] for k in FIRST if k in kwargs), None]
        query = given[0]
        text = query.query if isinstance(query, duckdb.Statement) else query
        if name in RELATIONS:
            shown = f"{name}({text!r})" if isinstance(text, str) else f"{name}(...)"
        else:
            shown = text if isinstance(text, str) else repr(type(text))
        if self.test is None:
            return [Seen(shown, OUTSIDE)]
        try:
            if name in RELATIONS:
                reads = name in ("table", "view") and isinstance(text, str)
                statements = self.statements(f"FROM {text}") if reads else ()
                names = statements[0].names if len(statements) == 1 else ()
            elif not isinstance(text, str):
                return [Seen(shown, NOT_TEXT, self.test)]
            else:
                statements = self.statements(text)
                names = statements[-1].names if statements else ()
            catalog = None
            if names:
                con = kwargs.get("connection") if of_module else args[0]
                catalog = self.catalog(con or duckdb.default_connection(), name in RUNS_NOW)
            if name in RELATIONS:
                return [Seen(shown, RELATION, self.test, names, catalog)]
            return self.script(statements, catalog)
        except duckdb.ParserException:
            return [Seen(shown, RAISED, self.test)]  # as the call itself is about to
        except Exception as error:
            return [Seen(shown, unrecorded(error), self.test)]

    def done(self, seen: list[Seen], error: Exception | None) -> None:
        if error:
            text = "".join(s.text for s in seen)
            seen = [Seen(text, RAISED if self.test else OUTSIDE)] if seen else []
        for each in seen:
            if each.reason:
                self.not_mutated[each.reason, each.text] += 1
            if each.names or not each.reason:
                self.seen[each] = None

    def script(self, statements: tuple[Parsed, ...], catalog: Catalog | None) -> list[Seen]:
        """One Seen for each statement of a string. Only the last gives the caller rows."""
        seen, kinds = [], set()
        for kind, text, _ in statements[:-1]:
            seen.append(Seen(text, NOT_LAST if kind in SELECTS else NOT_SELECT, self.test))
            kinds.add(kind)
        for kind, text, names in statements[-1:]:
            if catalog and not kinds <= KEEP_NAMES:
                # The catalog was read before the string ran, so only trust it on tables.
                unsure = [n for n in names if not catalog.is_table(n)]
                seen += [Seen(".".join(n), CHANGED, self.test) for n in unsure]
                names, catalog = (), None
            reason = None if kind in SELECTS else NOT_SELECT
            seen.append(Seen(text, reason, self.test, names, catalog))
        return seen

    def statements(self, text: str) -> tuple[Parsed, ...]:
        with self.lock:
            if text not in self.parsed:
                found = self.connection.extract_statements(text)
                self.parsed[text] = tuple(
                    Parsed(s.type.name, s.query, self.names(s.query)) for s in found
                )
            return self.parsed[text]

    def names(self, text: str) -> tuple[Name, ...]:
        """The tables and views that a statement reads, as far as DuckDB's JSON tells.

        Its get_table_names() would bind the query, which on the test's connection can
        abort a transaction and on ours fails without the test's macros.
        """
        if READS_NOTHING.match(text):
            return ()
        for start in (0, *(m.start() for m in STARTS.finditer(text))):
            with suppress(ValueError):
                return tuple(dict.fromkeys(tables(parse(self.own, text[start:]))))
        return ()

    def catalog(self, con: duckdb.DuckDBPyConnection, runs_now: bool) -> Catalog:
        """Read on the test's connection: only that one knows its temporary views.

        `sql` refuses to run while a result of `execute` is being read, so it cannot
        harm that result. The call to come, if it is an `execute`, drops it anyway.
        """
        answers = []

        def ask(query: str) -> list[tuple]:
            try:
                rows = self.sql(con, query).fetchall()
            except duckdb.ResourceInUseException:
                if not runs_now:
                    raise
                rows = self.execute(con, query).fetchall()
            answers.append(rows)
            return rows

        found = Catalog(ask)
        return self.catalogs.setdefault(repr(answers), found)

    # --- after the last test ------------------------------------------------------------

    def finish(self) -> None:
        """List the mutants of all that was seen."""
        self.stop()
        for seen in list(self.seen):
            if not seen.reason:
                self.add(None, seen.text, seen)
            views: dict[Table, None] = {}
            left = [(name, None) for name in seen.names]
            while left:
                key = seen.catalog.find(*left.pop(0))
                if key in seen.catalog.views and key not in views:
                    views[key] = None
                    left += [(n, key[:2]) for n in self.names(seen.catalog.views[key].sql)]
            for key in views:
                view = seen.catalog.views[key]
                self.add(view.name, view.sql, seen, key[:2])
        self.connection.close()

    def add(
        self, view: str | None, sql: str, seen: Seen, home: tuple[str, str] | None = None
    ) -> None:
        try:
            names = {name[-1].lower() for name in self.names(sql)}
            schema = seen.catalog.schema.part(names, home) if seen.catalog else None
            normal, found = self.mutants(sql, schema)
        except ValueError:
            self.not_mutated[NOT_SERIALISED, sql] += 1
            return
        except Exception as error:
            self.not_mutated[unrecorded(error), sql] += 1
            return
        recorded = self.recorded.setdefault((view, normal), Recorded(view, sql))
        recorded.tests[seen.test] = None
        for mutant in found:
            recorded.mutants.setdefault(mutant.name, mutant)

    def mutants(self, sql: str, schema: Schema | None) -> tuple[str, list[Mutant]]:
        """The query without its layout, and its mutants. Without a schema no table is known."""
        key = sql, repr(schema and vars(schema))
        if key not in self.listed:
            normal = unparse(self.own, parse(self.own, sql))
            self.listed[key] = normal, mutants(self.own, sql, schema=schema)
        return self.listed[key]

    def as_json(self) -> dict[str, Any]:
        shown = ("name", "family", "operator", "change", "line")
        return {
            "recorded": [
                {
                    "view": r.view,
                    "sql": r.sql,
                    "tests": list(r.tests),
                    "mutants": [{k: getattr(m, k) for k in shown} for m in r.mutants.values()],
                }
                for r in self.recorded.values()
            ],
            "not_mutated": [
                {"reason": reason, "sql": sql, "count": count}
                for (reason, sql), count in self.not_mutated.items()
            ],
        }

    def summary(self) -> Iterator[str]:
        found = self.recorded.values()
        views = sum(r.view is not None for r in found)
        tests = len({test for r in found for test in r.tests})
        yield (
            f"{len(found) - views} queries and {views} views, read by {tests} tests:"
            f" {sum(len(r.mutants) for r in found)} mutants"
        )
        for r in found:
            what = f"view {r.view}" if r.view else " ".join(r.sql.split())
            what = what if len(what) <= 60 else what[:57] + "..."
            yield f"  {what:<60} {len(r.mutants):>4} mutants {len(r.tests):>4} tests"
        reasons: Counter[str] = Counter()
        for (reason, _), count in self.not_mutated.items():
            reasons[reason] += count
        if reasons:
            yield "Not mutated, by reason:"
            for reason, count in reasons.most_common():
                yield f"  {count:>4}  {reason}"
