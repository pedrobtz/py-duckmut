"""Run a changed query or view in place of the original, while tests run again.

A view is changed in the text of each statement that reads it: its name there becomes
its changed SELECT in brackets, also where it is read through other views. A temporary
view in its place would need no such rewriting, but the tests could see it in the
catalog, it needs a write in the test's transaction, and a relation, which DuckDB runs
each time it is read, could still be read after the view was gone.
"""

from __future__ import annotations

import threading
import weakref
from collections.abc import Callable
from contextlib import suppress
from dataclasses import replace
from functools import partial
from types import SimpleNamespace
from typing import Any

import duckdb

from pytest_duckmut.columns import Table
from pytest_duckmut.files import Files
from pytest_duckmut.mutate import Mutant, classify, optimised_plan
from pytest_duckmut.record import (
    QUERIES,
    RUNS_NOW,
    SELECTS,
    Call,
    Catalog,
    Home,
    Parsed,
    Recorded,
    Recorder,
    View,
    in_turn,
    unrecorded,
    write_out,
)
from pytest_duckmut.tree import get, parse, unparse

NOT_BOUND = (duckdb.BinderException, duckdb.CatalogException, duckdb.ParserException)


class Check:
    """Which mutants do not bind, or get the plan of the original, in each database seen."""

    def __init__(self, mutants: list[Mutant]) -> None:
        self.mutants = mutants
        self.plans: set[str | None] = set()
        self.found: dict[str, set[str]] = {m.name: set() for m in mutants}
        self.failed = False
        self.may_not_bind = False  # whether only running a mutant can tell if it is invalid

    def run(
        self,
        con: Any,
        original: str,
        text_of: Callable[[str], str],
        files: Callable[[], Files],
    ) -> None:
        try:
            try:
                plan = optimised_plan(con, original)
            except RuntimeError:  # it may read a file, whose plan DuckDB does not write out
                self.may_not_bind = True
                self.without_files(original, text_of, files())
                return
            if plan in self.plans:
                return
            self.plans.add(plan)
            here = [replace(m, sql=text_of(m.sql)) for m in self.mutants]
            for name, verdict in classify(con, original, here).items():
                self.found[name].add(verdict)
        except (ValueError, RuntimeError, duckdb.Error):  # such as a query on a Python variable
            self.failed = self.may_not_bind = True

    def without_files(self, original: str, text_of: Callable[[str], str], files: Files) -> None:
        """Find those with the original's plan when empty tables take the place of files."""
        try:
            plan = optimised_plan(files.con, files.text(original))
            if plan is None:
                raise ValueError("it does not bind without its files")
            if plan in self.plans:
                return
            self.plans.add(plan)
            for mutant in self.mutants:
                same = optimised_plan(files.con, files.text(text_of(mutant.sql))) == plan
                self.found[mutant.name].add("equivalent" if same else "run")
        finally:
            files.close()

    def dropped(self, name: str) -> str | None:
        """`invalid` or `equivalent`, if it is one of them wherever the query ran."""
        found = self.found[name]
        if self.failed or not found or "run" in found:
            return None
        return "equivalent" if "equivalent" in found else "invalid"


class Change:
    """One query or view, and the SELECT that takes its place."""

    def __init__(
        self,
        recorder: Recorder,
        entry: Recorded,
        readers: set[str],  # the names of the view and of the views that read it
        sql: str,
        check: Check | None = None,
    ) -> None:
        self.recorder, self.entry, self.readers = recorder, entry, readers
        self.sql, self.check = sql, check
        self.key = recorder.passing.without(entry.normal)
        self.rewritten: dict[tuple[int, str], str | None] = {}
        self.bodies: dict[tuple[int, Table], tuple[dict, View] | None] = {}
        self.not_bound = False  # whether DuckDB refused it, in any test
        self.begin()

    def begin(self) -> None:
        """Forget what the last test did."""
        self.applied = self.timed_out = False
        self.missed = ""  # why the test may have read the original
        self.connections: list[weakref.ref] = []
        self.over = threading.Event()
        self.watcher: threading.Thread | None = None

    # --- one call -----------------------------------------------------------------------

    def look(self, call: Call) -> tuple[Callable | None, Callable[[Exception | None], None]]:
        run, missed = None, ""
        try:
            if call.name in QUERIES or call.name in ("table", "view"):
                self.connections.append(weakref.ref(call.connection))
                if isinstance(call.text, str):
                    run = self.changed(call)
        except Exception as error:
            missed = unrecorded(error)
        self.applied = self.applied or run is not None
        return run, partial(self.done, run is not None, missed)

    def done(self, applied: bool, missed: str, error: Exception | None) -> None:
        if error is None:
            self.missed = self.missed or missed
        elif applied and isinstance(error, NOT_BOUND):
            self.not_bound = True

    def changed(self, call: Call) -> Callable | None:
        """What to call instead, if anything."""
        relation = call.name not in QUERIES
        text = f"FROM {call.text}" if relation else call.text
        statements = self.recorder.statements(text)
        new: list[str | None] = [None] * len(statements)
        if self.entry.view is None:
            last = statements[-1] if statements and not relation else None
            if last and last.kind in SELECTS and last.start is not None:
                normal = self.recorder.without_layout(last.text)
                if self.recorder.passing.without(normal) == self.key:
                    new[-1] = self.moved(self.sql, normal)
                    if self.check:
                        text_of = partial(self.moved, normal=normal)
                        self.check.run(self.asking(call), last.text, text_of, self.files(call))
        elif any(name[-1].lower() in self.readers for s in statements for name in s.names):
            catalog = self.recorder.catalog(call.connection, call.name in RUNS_NOW)
            for i, (statement, sure) in enumerate(in_turn(statements)):
                if sure and statement.start is not None:
                    new[i] = self.with_view(statement, catalog, call)
        if not any(new):
            return None
        texts = [n or s.text.rstrip().rstrip(";") for n, s in zip(new, statements, strict=True)]
        if relation:
            alias = statements[0].names[0][-1]
            return partial(self.recorder.sql, call.connection, texts[0], alias=alias)
        return self.call_with(call, ";".join(texts))

    def moved(self, sql: str, normal: str) -> str:
        """`sql` with the temporary folders of this run instead of those it was listed with."""
        if normal == self.entry.normal:
            return sql
        return self.recorder.passing.moved(sql, self.entry.normal, normal)

    def call_with(self, call: Call, text: str) -> Callable:
        """The call with another text, and without the values of parameters that are gone."""
        args, kwargs, at = list(call.args), dict(call.kwargs), int(not call.of_module)
        if len(args) > at:
            args[at] = text
        else:
            kwargs["query"] = text
        before, after = self.parameters(call.text), self.parameters(text)
        if before != after:

            def fewer(values: Any) -> dict:
                named = values if isinstance(values, dict) else dict(enumerate(values, 1))
                return {str(k): v for k, v in named.items() if str(k) in after}

            place, key = args, at + 1
            for name in ("parameters", "params"):
                if name in kwargs:
                    place, key = kwargs, name
            values = place[key]
            place[key] = [fewer(v) for v in values] if call.name == "executemany" else fewer(values)
        return partial(call.original, *args, **kwargs)

    def parameters(self, text: str) -> set[str]:
        found = self.recorder.connection.extract_statements(text)
        return {name for statement in found for name in statement.named_parameters}

    # --- views --------------------------------------------------------------------------

    def with_view(self, statement: Parsed, catalog: Catalog, call: Call) -> str | None:
        key = id(catalog), statement.text
        if key not in self.rewritten:
            before, text = statement.text[: statement.start], statement.text[statement.start :]
            tree = parse(self.recorder.own, text)
            new = None
            if self.write_out(tree, catalog):
                new = unparse(self.recorder.own, tree)
                if text[:4].lower() == "from":  # as in DELETE FROM t WHERE x IN (FROM v)
                    new = new.removeprefix("SELECT * ")
            self.rewritten[key] = new and before + new
        if self.check:
            for place, view in catalog.views.items():
                if self.is_changed(view):
                    text_of = partial(self.alone, catalog=catalog, home=place[:2], view=view)
                    normal = text_of(self.entry.normal)
                    self.check.run(self.asking(call), normal, text_of, self.files(call))
        return self.rewritten[key]

    def is_changed(self, view: View) -> bool:
        if view.name != self.entry.view:
            return False
        return self.recorder.passing.without(self.recorder.without_layout(view.sql)) == self.key

    def alone(self, sql: str, catalog: Catalog, home: Home, view: View) -> str:
        """The view's SELECT as it reads outside its schema."""
        moved = self.moved(sql, self.recorder.without_layout(view.sql))
        tree = parse(self.recorder.own, moved)
        self.write_out(tree, catalog, home)
        return unparse(self.recorder.own, tree)

    def write_out(self, tree: dict, catalog: Catalog, home: Home | None = None) -> bool:
        """Put SELECTs in place of the views that must change. Whether there were any."""
        body = partial(self.body, catalog=catalog)
        return write_out(self.recorder.own, tree, catalog, home, body)

    def body(self, key: Table, catalog: Catalog) -> tuple[dict, View] | None:
        """A view's SELECT if it is the view to change, or reads it."""
        if key[-1] not in self.readers:
            return None
        if (id(catalog), key) not in self.bodies:
            view = catalog.views[key]
            changes = self.is_changed(view)
            sql = view.sql
            if changes:
                sql = self.moved(self.sql, self.recorder.without_layout(sql))
            tree = parse(self.recorder.own, sql)
            changes = self.write_out(tree, catalog, key[:2]) or changes
            select = get(tree, ("statements", 0, "node"))
            self.bodies[id(catalog), key] = (select, view) if changes else None
        return self.bodies[id(catalog), key]

    # --- the test's connection ----------------------------------------------------------

    def asking(self, call: Call) -> SimpleNamespace:
        """The test's connection, read as Recorder.catalog reads it."""

        def execute(query: str, values: Any = None) -> SimpleNamespace:
            runs_now = call.name in RUNS_NOW
            rows = self.recorder.ask(call.connection, runs_now, query, values)
            return SimpleNamespace(fetchone=lambda: rows[0], fetchall=lambda: rows)

        return SimpleNamespace(execute=execute)

    def files(self, call: Call) -> Callable[[], Files]:
        def connect() -> Files:
            catalog = self.recorder.catalog(call.connection, call.name in RUNS_NOW)
            files = Files(self.recorder, call.connection)
            try:
                files.match(self.asking(call), catalog)
            except Exception:
                files.close()
                raise
            return files

        return connect

    def limit(self, seconds: float) -> None:
        """Interrupt whatever the test's connections run, from then until `end`.

        Not only once: a test may go on, and pytest reads a relation again to show it.
        """

        def watch() -> None:
            if self.over.wait(seconds):
                return
            self.timed_out = True
            while not self.over.wait(0.05):
                for reference in list(self.connections):
                    con = reference()
                    with suppress(duckdb.Error):
                        if con is not None:
                            con.interrupt()

        self.watcher = threading.Thread(target=watch, daemon=True)
        self.watcher.start()

    def end(self) -> None:
        self.over.set()
        if self.watcher:
            self.watcher.join()
