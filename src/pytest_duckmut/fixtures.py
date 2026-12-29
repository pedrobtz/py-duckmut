"""Which tests use what ran while a fixture was set up.

A fixture of a wide scope is set up for one test and kept for the next ones, and can itself
use other fixtures. pytest tells only when it sets one up, so the rest is noted here.
"""

from __future__ import annotations

import time
import weakref
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest


class Setup:
    """One time that a fixture or a setUp() ran, up to its `yield` if it has one."""

    def __init__(self, name: str) -> None:
        self.name = name  # the same in each rerun, and of no other in the same rerun
        self.uses: list[Setup] = []
        self.tests: dict[str, None] = {}  # that use it, also through other fixtures
        self.took = 0.0  # seconds


Reader = str | Setup  # what runs a query: the body of a test, by its name, or a fixture


class Fixtures:
    def __init__(self) -> None:
        self.last: dict[Any, Setup] = {}  # when each of pytest's fixtures was last set up
        self.item: pytest.Item | None = None
        self.made: list[Setup] = []  # for this test
        self.used: list[Setup] = []  # by this test, once its body is done
        self.asked: list[Setup] = []  # for by this test, through a fixture's `request`
        self.running: list[Setup] = []  # each set up for the one before it

    def begin(self, item: pytest.Item) -> None:
        self.item, self.made, self.used, self.asked = item, [], [], []

    def end(self) -> None:
        """Before the fixtures are torn down, as pytest then forgets which there were."""
        self.used = self.so_far()
        for setup in self.used:
            setup.tests[self.item.nodeid] = None

    def so_far(self) -> list[Setup]:
        """What the test has used until now, also what was set up for an earlier test."""
        active = getattr(getattr(self.item, "_request", None), "_fixture_defs", {})
        found: dict[Setup, None] = {}
        more = [self.last[each] for each in active.values() if each in self.last]
        more += [*self.made, *self.asked]
        while more:
            setup = more.pop()
            if setup not in found:
                found[setup] = None
                more += setup.uses
        return list(found)

    @contextmanager
    def set_up(self, name: str) -> Iterator[Setup]:
        setup = Setup(name)
        self.made.append(setup)
        self.running.append(setup)
        started = time.monotonic()
        try:
            yield setup
        finally:
            setup.took = time.monotonic() - started
            self.running.remove(setup)

    def follow(self, setup: Setup, fixture: Any, request: Any) -> None:
        """Note which fixtures this one uses: its arguments, and what it asks for by name.

        It can keep its `request` and give it to a test, also to a later one than it was set
        up for. pytest does not tell that test's own request, so what is asked for then is
        noted for the test, or for the fixture that is being set up for it.
        """
        self.last[fixture] = setup
        ask, kept = type(request)._get_active_fixturedef, weakref.ref(request)

        def asked(name: str) -> Any:
            found = ask(kept(), name)
            if name != "request" and found in self.last:
                users = self.running[-1].uses if self.running else self.asked
                users.append(self.last[found])
            return found

        request._get_active_fixturedef = asked
