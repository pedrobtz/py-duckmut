"""Record the queries that tests run, and the views those queries read.

DuckDB's methods are replaced by wrappers. During a test a wrapper only notes the
text of the query and what the catalog says; the mutants are listed after the last
test, on a connection of our own. When the tests run again, `change` says what a
wrapper runs instead.
"""

from __future__ import annotations

import functools
import re
import sys
import threading
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field, replace
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, NamedTuple

import duckdb

from pytest_duckmut.calls import _duckmut_wrapper
from pytest_duckmut.columns import Ask, Schema, Table
from pytest_duckmut.fixtures import Fixtures, Reader, Setup
from pytest_duckmut.mutate import OFF_BY_DEFAULT, Mutant, mutants
from pytest_duckmut.threads import Threads
from pytest_duckmut.tree import ROOT, get, means_cte, parse, tables, unparse, walk

if TYPE_CHECKING:
    from pytest_duckmut.change import Change
    from pytest_duckmut.since import Origins
    from pytest_duckmut.writers import Writers

RUNS_NOW = ("execute", "executemany")
QUERIES = (*RUNS_NOW, "sql", "query", "from_query")
RELATIONS = (
    "table", "view", "values", "table_function", "read_csv", "from_csv_auto", "read_json",
    "read_parquet", "from_parquet", "from_df", "from_arrow", "query_df",
)  # fmt: skip
CURSORS = ("cursor", "duplicate")  # another connection to the same database
# Those that take SQL text and read what it names: a relation's methods, functions of the
# module that do the same with a data frame, and two of RELATIONS.
READ_TEXT = (
    "query", "filter", "project", "select", "aggregate", "order", "sort", "join",
    "with_columns", "update",
)  # fmt: skip
ALSO_READ_TEXT = ("query_df", "table_function")

# The first argument's name, where it is a query or the name of a table.
FIRST = ("query", "table_name", "view_name")

OUTSIDE = "run outside a test and its fixtures, such as on import or in a teardown"
NOT_SELECT = "not a SELECT"
IN_WRITE = (
    "a SELECT in a statement that writes, such as CREATE TABLE ... AS: this SQL was not checked"
)
NOT_SERIALISED = "a SELECT that DuckDB does not serialise, such as a PIVOT without IN"
RELATION = "built with relation methods"
RAISED = "raised an error"
NOT_LAST = "a SELECT that is not the last statement of its string"
CHANGED = "a view that the same string may have changed before reading it"
NOT_TEXT = "not given as text"
NOT_CHANGED = (
    "it may also read the view in a statement that duckmut cannot change,"
    " such as a PIVOT without IN"
)

SELECTS = ("SELECT", "MULTI")  # DuckDB makes several statements of a PIVOT
# Statements after which a name still means what it did.
KEEP_NAMES = {"SELECT", "INSERT", "UPDATE", "DELETE", "MERGE_INTO", "EXPLAIN"}

# Where the SELECT of a CREATE TABLE AS or an INSERT can start; creating a view reads nothing.
STARTS = re.compile(r"\b(?:with|select|from)\b", re.I)
START_WORDS = ("with", "select", "from")
MOST_STARTS = 10  # to try, or a long statement takes quadratic time
MAY_READ = re.compile(r"\b(?:select|from|table)\b", re.I)  # to look closer, which takes long
READ_WORDS = (*START_WORDS, "pivot", "unpivot", "summarize", "describe", "show")
WRITES = ("insert", "update", "delete", "merge")  # what can come after a WITH
COMMENT = re.compile(  # or a text in quotes, which can hold what looks like one
    r"""('(?:[^']|'')*'|"(?:[^"]|"")*"|\$(\w*)\$.*?\$\2\$)|--[^\n]*|/\*.*?\*/""", re.S
)
COMMENTS = r"(?:\s|--[^\n]*(?:\n|$)|/\*.*?\*/)*"
CREATE = r"\bcreate\s+(?:or\s+replace\s+)?(?:temp(?:orary)?\s+)?"
READS_NOTHING = re.compile(rf"{COMMENTS}{CREATE}(?:view|macro|function)\b", re.I | re.S)
CREATES_VIEW = re.compile(rf"{CREATE}view\b", re.I)
CREATES = re.compile(rf"{CREATE}(?:view|macro|function)\b", re.I)
# These can name a view, but read no rows from it.
NO_ROWS = {
    "ALTER", "ANALYZE", "ATTACH", "DETACH", "DROP", "LOAD", "PRAGMA", "SET", "TRANSACTION",
    "VACUUM", "VARIABLE_SET",
}  # fmt: skip

NAME = r'(?:"(?:[^"]|"")*"|[^\s".,()]+)'
VIEW = re.compile(
    rf"CREATE (?:TEMP )?VIEW {NAME}(?:\.{NAME})*(?: \(({NAME}(?:, {NAME})*)\))? AS (.*?);?", re.S
)


def unrecorded(error: Exception) -> str:
    first_line = str(error).partition("\n")[0]
    return f"could not be recorded: {type(error).__name__}: {first_line}"


def split_name(name: str) -> list[str]:
    parts = re.findall(NAME, name)
    return [p[1:-1].replace('""', '"') if p[0] == '"' else p for p in parts]


class Passing:
    """What a query's text has only in this run: pytest's temporary folders, which are new
    for each run and test, and the random names that DuckDB gives to relations."""

    def __init__(self, folder: Callable[[], Path | None]) -> None:
        self.folder = folder  # pytest's own, or None as long as no test asked for one
        self.workers = False  # whether each worker of pytest-xdist has its own in there

    @property
    def pattern(self) -> re.Pattern:
        relation = "unnamed_relation_[0-9a-f]{16}"
        folder = self.folder()
        if folder is None:
            return re.compile(relation)
        # Between its names there may be two backslashes, from a repr() of the path.
        names = r"[/\\]+".join(re.escape(name) for name in re.split(r"[/\\]+", str(folder)))
        # Next in the path comes the folder of one test, or a file with nothing before it.
        folder = r"[/\\]+[^/\\'\"]*(?=[/\\])|[/\\]+(?P<last>[^/\\'\"]*?)\d*(?=['\"]|$)"
        worker = r"(?:[/\\]+popen-gw\d+)?" if self.workers else ""
        return re.compile(rf"{relation}|{names}{worker}(?:{folder})?")

    def without(self, text: str) -> str:
        """The text with a number for each of them, so that two in one query stay apart."""
        numbers: dict[str, int] = {}

        def number(found: re.Match) -> str:
            last = found.groupdict().get("last") or ""
            return f"<{last}{numbers.setdefault(found[0], len(numbers))}>"

        return self.pattern.sub(number, text)

    def moved(self, sql: str, before: str, now: str) -> str:
        """`sql` with what is only in the text `now`, if it has what was only in `before`."""
        pattern = self.pattern
        old, new = ([m[0] for m in pattern.finditer(text)] for text in (before, now))
        places = dict(zip(old, new, strict=True))
        return pattern.sub(lambda found: places[found[0]], sql)


Name = tuple[str, ...]  # in a query, with or without a schema and database


@dataclass(frozen=True)
class View:
    name: str  # as its author wrote it, with its schema
    sql: str  # its SELECT
    columns: tuple[str, ...] = ()  # the names it gives its columns, if it does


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
            columns = tuple(split_name(found[1] or "")) if found else ()
            self.views[key] = View(shown, found[2] if found else sql, columns)
        ((searched,),) = ask("SELECT current_setting('search_path')")
        database, _ = self.schema.searched[0]
        self.searched = [("temp", "main"), self.schema.searched[0]]
        for entry in re.findall(rf"{NAME}(?:\.{NAME})?", searched.lower()):
            *where, last = split_name(entry)
            self.searched += [(where[0], last)] if where else [(database, last), (last, "main")]
        self.searched.append((database, "main"))

    def unsure(self, names: tuple[Name, ...]) -> list[Name]:
        """The names that a string may have changed the meaning of: all but those of tables."""
        found = {name: self.find(name) for name in names}
        return [name for name, key in found.items() if key is None or key in self.views]

    def find(self, name: Name, home: tuple[str, str] | None = None) -> Table | None:
        """The table or view that a name means, in a query or in a view of the schema `home`."""
        *where, last = (part.lower() for part in name)
        searched = [self.searched[0], *([home] if home else []), *self.searched[1:]]
        if len(where) == 1:
            searched = [s for s in searched if s[1] == where[0]]
            searched += [(database, where[0]) for database, _ in self.searched[1:]]
            searched += [s for s in self.searched if s[0] == where[0]]
            searched.append((where[0], "main"))
        elif where:
            searched = [(where[0], where[1])]
        for place in searched:
            if (*place, last) in self.schema.tables or (*place, last) in self.views:
                return (*place, last)
        return None


Home = tuple[str, str]  # the database and schema of a view


def write_out(
    own: Any,
    tree: dict,
    catalog: Catalog,
    home: Home | None,
    body: Callable[[Table], tuple[dict, View] | None],
) -> bool:
    """Put a SELECT in place of each view that has a `body`. Whether there were any.

    In a view, a name means what it does in the view's schema, `home`, so the names
    that stay get their schema.
    """
    found = False
    for path, node in [(p, n) for p, n in walk(tree) if n.get("type") == "BASE_TABLE"]:
        name = tuple(node["qualified_name"]["path"])
        if len(name) == 1 and means_cte(tree, path, name[0]):
            continue
        key = catalog.find(name, home)
        written = body(key) if key in catalog.views else None
        if written:
            select, view = written
            aliases = node["column_name_alias"]
            new = get(parse(own, "SELECT * FROM (SELECT 1) AS a"), (*ROOT, "from_table"))
            new["alias"] = node["alias"] or name[-1]
            new["sample"] = node["sample"]
            new["column_name_alias"] = [*aliases, *view.columns[len(aliases) :]]
            new["subquery"]["node"] = select
            found = True
        elif home and key:
            database, schema, _ = key
            where = {"catalog_name": database, "schema_name": schema}
            new = {**node, **where, "qualified_name": {"path": [database, schema, name[-1]]}}
        else:
            continue
        get(tree, path[:-1])[path[-1]] = new
    return found


class Reading(NamedTuple):
    """What a statement reads, as far as DuckDB's JSON tells."""

    names: tuple[Name, ...] = ()  # the tables and views, as it names them
    start: int | None = None  # where its SELECT starts, if DuckDB serialises it
    ctes: int = 0  # where a WITH ends that comes before an INSERT, UPDATE or DELETE
    known: bool = False  # whether it reads nothing but `names`


NOTHING = Reading(known=True)


class Parsed(NamedTuple):
    kind: str
    text: str
    names: tuple[Name, ...]
    start: int | None
    ctes: int
    known: bool
    reason: str | None = None  # why it is not mutated, whatever it reads

    @property
    def unread(self) -> str:
        """Why it may read more than `names`, if it may."""
        no_rows = self.kind in NO_ROWS and not reads_rows(self.text)
        return "" if self.known or no_rows else NOT_CHANGED


def outline(text: str) -> list[tuple[int, str, int]]:
    """The place of each token in UTF-8, the token if it is a keyword or a bracket, and the
    number of brackets around it."""
    data, depth, found = text.encode(), 0, []
    ends = [*duckdb.tokenize(text), (len(data), None)]
    for (at, kind), (end, _) in pairwise(ends):
        word = ""
        if kind == duckdb.token_type.keyword or data[at : at + 1] in (b"(", b")"):
            word = data[at:end].split()[0].decode().lower()
        depth -= word == ")"
        found.append((at, word, depth))
        depth += word == "("
    return found


def reads_rows(text: str | list[tuple[int, str, int]]) -> bool:
    """Whether SQL text, or a part of its outline, may have a query in it."""
    words = [word for _, word, _ in (outline(text) if isinstance(text, str) else text)]
    return any(word in READ_WORDS for word in words) or ("(", "table") in pairwise(words)


def why_not(kind: str, text: str) -> str | None:
    """Why a statement of this kind is not mutated."""
    if kind in SELECTS:
        return None
    if kind not in ("CREATE", "INSERT", "UPDATE", "DELETE", "MERGE_INTO", "COPY"):
        return NOT_SELECT
    if not MAY_READ.search(text) or READS_NOTHING.match(text):
        return NOT_SELECT
    tokens = outline(COMMENT.sub(lambda m: m[1] or " ", text))
    words = [word for _, word, _ in tokens]
    if "select" in words or ("(", "from") in pairwise(words):  # not in quotes, so no names
        return IN_WRITE
    # What fills the table can also be `FROM t` or `TABLE t`, but VALUES has no query.
    after = {"INSERT": "into", "CREATE": "as"}.get(kind)
    outer = {word for _, word, depth in tokens if not depth}
    if after not in outer or (kind == "CREATE" and "table" not in outer):
        return NOT_SELECT
    source = (w for w in words[words.index(after) :] if w in ("values", "table", *READ_WORDS))
    return IN_WRITE if next(source, "values") != "values" else NOT_SELECT


def sql_in(given: Any) -> Iterator[str]:
    """The texts among the arguments of a relation's method."""
    if isinstance(given, str | duckdb.Expression):
        yield str(given)
    elif isinstance(given, list | tuple | dict):
        for each in given.values() if isinstance(given, dict) else given:
            yield from sql_in(each)


def in_turn(statements: tuple[Parsed, ...]) -> Iterator[tuple[Parsed, bool]]:
    """Each statement of a string, and whether names still mean what they did before it."""
    sure = True
    for statement in statements:
        yield statement, sure
        sure = sure and statement.kind in KEEP_NAMES


@dataclass(frozen=True)
class Call:
    """One call of a wrapper."""

    original: Callable
    name: str
    of_module: bool
    args: tuple
    kwargs: dict[str, Any]

    @property
    def text(self) -> Any:
        """What it is asked to run or read."""
        given = [*self.args[not self.of_module :], *(self.kwargs.get(k) for k in FIRST), None]
        query = next((g for g in given if g is not None), None)
        return query.query if isinstance(query, duckdb.Statement) else query

    @property
    def is_default(self) -> bool:
        return self.of_module and not self.kwargs.get("connection")

    @property
    def connection(self) -> duckdb.DuckDBPyConnection:
        if self.is_default:
            return duckdb.default_connection()
        return self.kwargs["connection"] if self.of_module else self.args[0]


@dataclass(frozen=True)
class Seen:
    """One statement that DuckDB was asked to run."""

    text: str
    reason: str | None = None  # why it is not mutated
    test: Reader | None = None  # whose body ran it, or the fixture until `settle`
    names: tuple[Name, ...] = ()
    catalog: Catalog | None = None  # None if it reads none, or if it is not known
    unread: str = ""  # why it may read more than `names`, if it may


Runs = Counter[str]  # how often something ran, by the name of the reader


def used_by(reader: Reader) -> Iterable[str]:
    return reader.tests if isinstance(reader, Setup) else [reader]


@dataclass
class Recorded:
    """A query or view that tests read, with its mutants."""

    view: str | None
    sql: str
    normal: str  # without its layout
    # Where each test ran it, in its own body and in the fixtures that it used.
    tests: dict[str, Runs] = field(default_factory=dict)
    mutants: dict[str, Mutant] = field(default_factory=dict)
    file: str | None = None  # the .sql file that has its text
    lines: dict[str, int] = field(default_factory=dict)  # by mutant; in `file`, or in its text
    texts: dict[str, None] = field(default_factory=dict)  # of the statements that read it
    in_tests: bool = False  # whether it is a query that is written only in the tests

    @property
    def title(self) -> str:
        what = f"view {self.view}" if self.view else COMMENT.sub(lambda m: m[1] or " ", self.sql)
        what = " ".join(what.split())
        return what if len(what) <= 60 else what[:57] + "..."


class Recorder:
    def __init__(self, passing: Passing, off: Collection[str] = OFF_BY_DEFAULT) -> None:
        self.passing = passing
        self.off = off  # the operators that are not used
        self.fixtures = Fixtures()
        self.reader: Reader | None = None  # whose body, or which fixture, is running
        self.raised: BaseException | None = None  # by a test's body, or because of the change
        self.broken: list[BaseException] = []  # raised by fixtures for another reason
        self.change: Change | None = None
        self.origins: Origins | None = None  # with --duckmut-since
        self.test_files: set[str] = set()  # those that pytest collected
        self.writers: Writers | None = None  # of the queries, where the tests are recorded
        self.listing = False  # or done with it, so that nothing more is recorded
        self.creating: dict[str, None] = {}  # each text that creates a view or macro
        self.seen: dict[Seen, Runs] = {}
        self.ran: dict[tuple[Reader, str], str] = {}  # by test and text, as Seen.unread
        self.not_mutated: Counter[tuple[str, str]] = Counter()  # by reason and text
        self.recorded: dict[tuple[str | None, str], Recorded] = {}
        self.parsed: dict[tuple[str, bool], tuple[Parsed, ...]] = {}
        self.read: dict[str, Reading] = {}
        self.normal: dict[str, str] = {}
        self.listed: dict[tuple[str, str], tuple[str, list[Mutant]]] = {}
        self.catalogs: dict[str, Catalog] = {}
        self.lost: list[str] = []  # tests of a worker that died, so nobody knows what they read
        self.replaced: list[tuple[Any, str, Any, Any]] = []
        self.threads = Threads()
        self.connection = duckdb.connect()
        execute = functools.partial(duckdb.DuckDBPyConnection.execute, self.connection)
        self.own = SimpleNamespace(execute=execute)  # DuckDB's method, not our wrapper
        self.lock = threading.Lock()  # for `connection`, because tests can use threads

    # --- DuckDB's methods ---------------------------------------------------------------

    def start(self) -> None:
        connection, relation = duckdb.DuckDBPyConnection, duckdb.DuckDBPyRelation
        self.sql, self.execute = connection.sql, connection.execute
        self.cursor = connection.cursor
        names = (*QUERIES, *RELATIONS, *CURSORS)
        for owner in (connection, duckdb, relation):
            for name in dict.fromkeys((*names, *READ_TEXT)):
                original = vars(owner).get(name)
                if original:
                    look = functools.partial(self.look, original, name, owner is duckdb)
                    if owner is relation or name not in names:
                        look = self.look_at_text
                    wrapper = _duckmut_wrapper(original, look)
                    setattr(owner, name, wrapper)
                    self.replaced.append((owner, name, original, wrapper))

    def stop(self) -> None:
        """Put them back. A wrapper that someone imported then only passes calls on."""
        while self.replaced:
            owner, name, original, wrapper = self.replaced.pop()
            if vars(owner)[name] is wrapper:  # or something else has wrapped it since
                setattr(owner, name, original)
        self.connection.close()

    @contextmanager
    def during(self, reader: Reader) -> Iterator[None]:
        before, self.reader = self.reader, reader
        if self.fixtures_changed():  # a relation from there runs the query without a call
            self.change.watch()
        try:
            yield
        except BaseException as error:
            if self.listing:  # tests run again; before that, an error kept is a connection kept
                if isinstance(reader, str) or self.fixtures_changed():
                    self.raised = error
                else:
                    self.broken.append(error)
            raise
        finally:
            self.reader = before

    def fixtures_changed(self) -> bool:
        """Whether a fixture that the test has used until now ran the changed query. What fails
        after that can be another fixture, which got the rows or finds other data."""
        change = self.change
        return bool(change and any(each in change.applied for each in self.fixtures.so_far()))

    # --- one call -----------------------------------------------------------------------

    def look(
        self, original: Callable, name: str, of_module: bool, args: tuple, kwargs: dict
    ) -> tuple[Callable | None, Callable[[Exception | None], None]]:
        """What a wrapper asks. Must not raise, or change anything a test can see."""
        call = Call(original, name, of_module, args, kwargs)
        if name in ALSO_READ_TEXT:
            self.look_at_text(args, kwargs)[1](None)
        if self.replaced:
            self.threads.look(call)
        if name in CURSORS:
            return None, lambda error: None
        if self.listing:
            run, done = None, lambda error: None
            if self.change and self.reader is not None:
                run, done = self.change.look(call)
            if self.threads.one and isinstance(call.text, str) and "threads" in call.text.lower():
                return run, functools.partial(self.set_threads, call, done)
            return run, done
        if self.replaced:
            seen = self.note(call)
            queries = [each.text for each in seen if each.test is not None and not each.reason]
            if self.writers and queries:
                self.writers.note(call.text, name, queries, sys._getframe(2))
            if self.origins:
                whole = [call.text] if isinstance(call.text, str) else []
                self.origins.note([*whole, *(each.text for each in seen)])
            return None, functools.partial(self.done, seen)
        return None, lambda error: None

    def look_at_text(
        self, args: tuple, kwargs: dict
    ) -> tuple[None, Callable[[Exception | None], None]]:
        """The same for READ_TEXT: what such a text reads is never changed."""
        text = " ".join(sql_in((*args, kwargs))) if self.reader is not None else ""

        def done(error: Exception | None) -> None:
            if error or not text:
                return
            unread = NOT_CHANGED if reads_rows(text) else ""
            if self.change:
                self.change.see(text, unread)
            elif self.replaced and not self.listing:
                key = self.reader, text
                self.ran[key] = self.ran.get(key) or unread

        return None, done

    def set_threads(self, call: Call, done: Callable, error: Exception | None) -> None:
        """After a call that may have set the number: a relation runs without another call."""
        self.threads.set_one(call.connection)
        done(error)

    def note(self, call: Call) -> list[Seen]:
        """What a call is about to run."""
        name, text = call.name, call.text
        if name in RELATIONS:
            shown = f"{name}({text!r})" if isinstance(text, str) else f"{name}(...)"
        else:
            shown = text if isinstance(text, str) else repr(type(text))
            if isinstance(text, str) and CREATES.search(text):
                self.creating[text] = None
        if self.reader is None:
            return [Seen(shown, OUTSIDE)]
        try:
            if name in RELATIONS:
                reads = name in ("table", "view") and isinstance(text, str)
                statements = self.statements(f"FROM {text}") if reads else ()
                names = statements[0].names if len(statements) == 1 else ()
            elif not isinstance(text, str):
                return [Seen(shown, NOT_TEXT, self.reader)]
            else:
                statements = self.statements(text)
                names = tuple(name for s in statements for name in s.names)
            catalog = None
            if names:
                catalog = self.catalog(call.connection, name in RUNS_NOW)
            if name in RELATIONS:
                return [Seen(shown, RELATION, self.reader, names, catalog)]
            return self.script(statements, catalog)
        except duckdb.ParserException:
            return [Seen(shown, RAISED, self.reader)]  # as the call itself is about to
        except Exception as error:
            return [Seen(shown, unrecorded(error), self.reader, unread=unrecorded(error))]

    def done(self, seen: list[Seen], error: Exception | None) -> None:
        if error:
            text = "".join(s.text for s in seen)
            seen = [Seen(text, RAISED if self.reader else OUTSIDE)] if seen else []
        for each in seen:
            if each.test:
                self.ran[each.test, each.text] = each.unread
            if each.reason:
                self.not_mutated[each.reason, each.text] += 1
            if each.names or not each.reason:
                name = each.test.name if isinstance(each.test, Setup) else each.test
                self.seen.setdefault(each, Counter())[name] += 1

    def script(self, statements: tuple[Parsed, ...], catalog: Catalog | None) -> list[Seen]:
        """One Seen for each statement of a string."""
        seen = []
        for statement, sure in in_turn(statements):
            names, known = statement.names, catalog
            if catalog and not sure:
                unsure = catalog.unsure(names)
                seen += [Seen(".".join(n), CHANGED, self.reader, unread=CHANGED) for n in unsure]
                names, known = (), None
            reason = statement.reason
            if reason and isinstance(self.reader, Setup):  # it prepares data
                seen.append(Seen(statement.text, reason))
                continue
            if not reason and statement is not statements[-1]:
                reason, names = NOT_LAST, ()  # nobody gets its rows
            seen.append(Seen(statement.text, reason, self.reader, names, known, statement.unread))
        return seen

    def statements(self, text: str) -> tuple[Parsed, ...]:
        """In a fixture, what is not a SELECT prepares data. That is left alone, so there it
        is as if it read nothing."""
        prepares = isinstance(self.reader, Setup)
        key = text, prepares
        with self.lock:
            if key not in self.parsed:
                found = [(s.type.name, s.query) for s in self.connection.extract_statements(text)]
                self.parsed[key] = tuple(
                    Parsed(
                        kind,
                        sql,
                        *(NOTHING if prepares and kind not in SELECTS else self.reads(sql)),
                        why_not(kind, sql),
                    )
                    for kind, sql in found
                )
            return self.parsed[key]

    def reads(self, text: str) -> Reading:
        """DuckDB's get_table_names() would bind the query, which on the test's connection can
        abort a transaction and on ours fails without the test's macros.
        """
        if text not in self.read:
            self.read[text] = self.reading(text)
        return self.read[text]

    def reading(self, text: str) -> Reading:
        def names(sql: str) -> tuple[Name, ...]:
            return tuple(dict.fromkeys(tables(parse(self.own, sql))))

        if READS_NOTHING.match(text):
            return NOTHING
        with suppress(ValueError):
            return Reading(names(text), 0, known=True)
        tokens = outline(text)
        outer = [i for i, (_, word, depth) in enumerate(tokens) if word and not depth]
        first = 0  # the token after the WITH
        if outer and tokens[outer[0]][1] == "with":
            first = next((i for i in outer if tokens[i][1] in WRITES), 0)
        starts = []
        for i in outer:
            inside = i
            while tokens[inside][1] == "(" and inside + 1 < len(tokens):
                inside += 1
            if i >= first and tokens[inside][1] in START_WORDS:
                starts.append(i)
        data = text.encode()
        ctes = data[: tokens[first][0]].decode() if first else ""
        for i in starts[:MOST_STARTS]:
            before, rest = (part.decode() for part in (data[: tokens[i][0]], data[tokens[i][0] :]))
            with suppress(ValueError):
                known = not reads_rows(tokens[first:i])
                return Reading(names(ctes + rest), len(before), len(ctes), known)
            if ctes and tokens[i][1] == "with":  # what comes later can name what this makes
                break
        return Reading()

    def names(self, text: str) -> tuple[Name, ...]:
        return self.reads(text).names

    def without_layout(self, sql: str) -> str:
        if sql not in self.normal:
            self.normal[sql] = unparse(self.own, parse(self.own, sql))
        return self.normal[sql]

    def catalog(self, con: duckdb.DuckDBPyConnection, runs_now: bool) -> Catalog:
        """Read on the test's connection: only that one knows its temporary views.

        `sql` refuses to run while a result of `execute` is being read, so it cannot
        harm that result. The call to come, if it is an `execute`, drops it anyway.
        """
        answers = []

        def ask(query: str) -> list[tuple]:
            answers.append(self.ask(con, runs_now, query))
            return answers[-1]

        found = Catalog(ask)
        return self.catalogs.setdefault(repr(answers), found)

    def ask(
        self, con: duckdb.DuckDBPyConnection, runs_now: bool, query: str, values: Any = None
    ) -> list[tuple]:
        try:
            return self.sql(con, query, params=values).fetchall()
        except duckdb.ResourceInUseException:
            if not runs_now:
                raise
            return self.execute(con, query, values).fetchall()

    # --- after the last test ------------------------------------------------------------

    def settle(self, tests: Iterable[str]) -> None:
        """Give what ran in fixtures to the tests that use them, all in the order of `tests`.

        So the order is the same with pytest-xdist, where each worker sets up its own.
        """
        place = {test: i for i, test in enumerate(tests)}
        seen: dict[Seen, Runs] = {}
        ran: dict[tuple[str, str], str] = {}
        for each, runs in self.seen.items():
            for test in used_by(each.test):
                one = replace(each, test=test)
                seen[one] = seen.get(one, Counter()) | runs
        for (reader, text), unread in self.ran.items():
            for test in used_by(reader):
                ran[test, text] = ran.get((test, text)) or unread
        last = len(place)
        self.seen = dict(sorted(seen.items(), key=lambda entry: place.get(entry[0].test, last)))
        self.ran = dict(sorted(ran.items(), key=lambda entry: place.get(entry[0][0], last)))

    def finish(self) -> None:
        """List the mutants of all that was seen."""
        self.listing = True
        for seen, runs in self.seen.items():
            found = [] if seen.reason else [self.add(None, seen.text, seen)]
            views: dict[Table, None] = {}
            left = [(name, None) for name in seen.names]
            while left:
                key = seen.catalog.find(*left.pop(0))
                if key in seen.catalog.views and key not in views:
                    views[key] = None
                    left += [(n, key[:2]) for n in self.names(seen.catalog.views[key].sql)]
            for key in views:
                view = seen.catalog.views[key]
                found.append(self.add(view.name, view.sql, seen, key[:2]))
            # Once, also if two views with one name and text are read.
            for recorded in {id(each): each for each in found if each}.values():
                recorded.tests.setdefault(seen.test, Counter()).update(runs)

    def add(
        self, view: str | None, sql: str, seen: Seen, home: tuple[str, str] | None = None
    ) -> Recorded | None:
        try:
            names = {name[-1].lower() for name in self.names(sql)}
            schema = seen.catalog.schema.part(names, home) if seen.catalog else None
            normal, found = self.mutants(sql, schema)
        except ValueError:
            self.not_mutated[NOT_SERIALISED, sql] += 1
            return None
        except Exception as error:
            self.not_mutated[unrecorded(error), sql] += 1
            return None
        key = view, self.passing.without(normal)
        recorded = self.recorded.setdefault(key, Recorded(view, sql, normal))
        recorded.texts[seen.text] = None
        for mutant in found:
            recorded.mutants.setdefault(mutant.name, mutant)
        return recorded

    def mutants(self, sql: str, schema: Schema | None) -> tuple[str, list[Mutant]]:
        """The query without its layout, and its mutants. Without a schema no table is known."""
        key = sql, repr(schema and vars(schema))
        if key not in self.listed:
            lasting = self.passing.without
            found = mutants(self.own, sql, off=self.off, schema=schema, lasting=lasting)
            self.listed[key] = self.without_layout(sql), found
        return self.listed[key]

    def as_json(self) -> dict[str, Any]:
        shown = ("name", "family", "operator", "change")
        return {
            "recorded": [
                {
                    "view": r.view,
                    "sql": r.sql,
                    "file": r.file,
                    "in_tests": r.in_tests,
                    "tests": list(r.tests),
                    "mutants": [
                        {k: getattr(m, k) for k in shown} | {"line": r.lines.get(m.name)}
                        for m in r.mutants.values()
                    ],
                }
                for r in self.recorded.values()
            ],
            "not_mutated": [
                {"reason": reason, "sql": sql, "count": count}
                for (reason, sql), count in self.not_mutated.items()
            ],
            "lost": self.lost,
        }

    def summary(self) -> Iterator[str]:
        found = self.recorded.values()
        views = sum(r.view is not None for r in found)
        tests = len({test for r in found for test in r.tests})
        yield (
            f"{len(found) - views} queries and {views} views, read by {tests} tests:"
            f" {sum(len(r.mutants) for r in found)} changes"
        )
        for r in found:
            yield f"  {r.title:<60} {len(r.mutants):>4} changes {len(r.tests):>4} tests"
        if left := sum(r.in_tests for r in found):
            yield f"--duckmut leaves out {left} of these queries, because they are written in the tests, unless"
            yield "you also use --duckmut-test-queries"
        yield from self.reasons()

    def reasons(self) -> Iterator[str]:
        if self.lost:
            yield f"A worker died, so what these {len(self.lost)} tests read is not known:"
            yield from (f"  {test}" for test in self.lost)
        reasons: Counter[str] = Counter()
        for (reason, _), count in self.not_mutated.items():
            reasons[reason] += count
        if reasons:
            yield "Not mutated, by reason:"
            for reason, count in reasons.most_common():
                yield f"  {count:>4}  {reason}"
