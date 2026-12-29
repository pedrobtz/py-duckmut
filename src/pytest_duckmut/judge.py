"""Rerun the tests that read a query or view, once for each of its mutants."""

from __future__ import annotations

import gc
import shutil
import sys
import time
from collections import Counter
from collections.abc import Callable, Collection, Generator, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from functools import partial
from itertools import zip_longest
from pathlib import Path
from typing import Any, NamedTuple

import duckdb
import pytest
from _pytest.junitxml import xml_key
from _pytest.runner import runtestprotocol
from _pytest.unittest import TestCaseFunction

from pytest_duckmut.change import Change, Check
from pytest_duckmut.fixtures import Reader
from pytest_duckmut.reads import Reads
from pytest_duckmut.record import Recorded, Recorder

# A mutant's verdict
KILLED, ERROR, TIMEOUT, SURVIVED = "killed", "query error", "timeout", "survived"
INVALID, EQUIVALENT = "invalid", "equivalent"
NOT_JUDGED = "not judged"
NOTICED = (KILLED, ERROR, TIMEOUT)
PASSED = "passed"

FAILS = "it does not pass with nothing changed"
FAILS_AGAIN = "it does not pass a second time with nothing changed, on one DuckDB thread"
REWRITTEN = "it fails when duckmut only writes the same query in another way"
NOT_AGAIN = "it did not run the query again, such as when a result is kept between tests"
FIXTURE = "a fixture, setUp or tearDown failed"
# The suite stays green if a test marked xfail fails, so that is not a kill either.
SKIPS = "a test skips or fails as expected (xfail) because of the change, so the suite still passes"
LEFT_BEHIND = "its tests no longer pass with nothing changed, so a change left something behind"
NO_TESTS = "none of its tests can be used"
LOCKED = "another process had its database file open"
LOST = "a worker died before duckmut knew what its tests read, and they might have noticed"
STOPPED = "the run was stopped"

# What DuckDB says of a database file that another process has open. On Windows it repeats
# the system's own words, in the system's language, and then says who has the file.
LOCKS = (
    "Could not set lock on file",
    "being used by another process",
    "File is already open in",
)

# What a rerun must not reach: other plugins' reports, the warnings summary, the debugger.
SILENCED = ("pytest_runtest_logreport", "pytest_warning_recorded", "pytest_exception_interact")


class Outcome(NamedTuple):
    """What one test says of what is in place: a verdict, or PASSED."""

    verdict: str
    reason: str = ""  # of NOT_JUDGED, or why a test that passed may have read the original


@dataclass
class Part:
    """What was found for some of the mutants of one query or view."""

    found: dict[str, Outcome]  # by mutant
    unsure: dict[str, str] = field(default_factory=dict)  # why, by test that is no proof
    left_behind: bool = False  # whether the tests no longer pass with the original


class Stopped(Exception):
    """There is no need to go on."""


def chain(error: BaseException | None) -> Iterator[BaseException]:
    seen: list[BaseException] = []
    while error is not None and error not in seen:
        seen.append(error)
        yield error
        error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)


def named(recorded: Recorded, text: str) -> list[str] | None:
    """The mutants of the view, or the one mutant, of this name; None if it has neither."""
    view = (recorded.view or "").lower()
    if view and text in (view, view.partition(".")[2]):
        return list(recorded.mutants)
    return [text] if text in recorded.mutants else None


def contains(recorded: Recorded, text: str) -> list[str] | None:
    """The mutants of a query that has this text; None if it does not."""
    has = not recorded.view and text in " ".join(recorded.sql.lower().split())
    return list(recorded.mutants) if has else None


class Judge:
    """Also the hooks that are only there while tests run again."""

    def __init__(
        self,
        session: pytest.Session,
        recorder: Recorder,
        passed: dict[str, bool],
        only: Collection[str],
        limit: float,
    ) -> None:
        self.session, self.recorder, self.limit = session, recorder, limit
        self.items = {item.nodeid: item for item in session.items}
        self.catalogs = dict(recorder.catalogs)
        self.verdicts: dict[tuple[int, str], Outcome] = {}  # by entry and mutant
        self.started = 0.0  # when the last test did
        self.took: dict[str, float] = {}  # by each test, unchanged
        self.failures: list[BaseException | None] = []
        self.subtest_failed = self.skipped = False
        self.unmatched: list[str] = []
        self.any_ran = bool(passed)  # whether the suite has run a test
        self.folders = self.temporary()  # those of the suite's own run, which stay
        self.chosen = self.choose(only)
        # Tests that cannot be used for any query or view, and for one.
        self.left_out = {
            test: FAILS for r, _ in self.chosen for test in r.tests if not passed.get(test)
        }
        self.unsure: dict[int, dict[str, str]] = {}
        self.stopped: Callable[[], bool] = lambda: False

    def choose(self, only: Collection[str]) -> list[tuple[Recorded, list[str]]]:
        """The queries and views to judge, each with the names of its mutants."""
        entries = list(self.recorder.recorded.values())
        chosen: dict[int, set[str]] = {i: set() for i in range(len(entries))}
        for text in only:
            for matches in (named, contains):
                found = [matches(r, " ".join(text.lower().split())) for r in entries]
                if any(names is not None for names in found):
                    break
            else:
                self.unmatched.append(text)
            for i, names in enumerate(found):
                chosen[i].update(names or ())
        both = [
            (r, [m for m in r.mutants if not only or m in chosen[i]]) for i, r in enumerate(entries)
        ]
        return [(r, names) for r, names in both if names]

    def starts(self) -> str:
        return f"duckmut: judging {sum(len(names) for _, names in self.chosen)} changes"

    # --- the run ------------------------------------------------------------------------

    def run(self) -> Iterator[str]:
        """Judge everything, and give a line on each query and view when it is done."""
        with self.ready():
            self.leave_out(self.baseline())
            for recorded, names in self.chosen:
                yield self.join(recorded, [self.judge(recorded, names)])

    @contextmanager
    def ready(self) -> Iterator[None]:
        with self.quietly(), self.recorder.threads.only_one():
            yield

    def baseline(self) -> dict[str, str]:
        """Run the tests with nothing changed: those that fail now, and why they are no use."""
        tests = {test for r, _ in self.chosen for test in r.tests} - set(self.left_out)
        return {
            test: LOCKED if outcome.reason == LOCKED else FAILS_AGAIN
            for test, outcome in self.rerun(tests, None).items()
            if outcome.verdict != PASSED
        }

    def leave_out(self, tests: dict[str, str]) -> None:
        self.left_out = {**tests, **self.left_out}

    def verdict(self, recorded: Recorded, name: str) -> Outcome:
        return self.verdicts.get((id(recorded), name), Outcome(NOT_JUDGED, STOPPED))

    def join(self, recorded: Recorded, parts: list[Part]) -> str:
        """Give each mutant of a query or view its verdict, from all that was found for it.

        What one part says of the tests holds for every part.
        """
        unsure = {test: why for part in parts for test, why in part.unsure.items()}
        unsure = {test: unsure[test] for test in recorded.tests if test in unsure} | unsure
        self.unsure[id(recorded)] = unsure
        counts: Counter[str] = Counter()
        for name, outcome in ((n, o) for part in parts for n, o in part.found.items()):
            if outcome.verdict not in (INVALID, EQUIVALENT):
                if any(part.left_behind for part in parts):
                    outcome = Outcome(NOT_JUDGED, LEFT_BEHIND)
                elif outcome.verdict == SURVIVED and unsure:
                    outcome = Outcome(NOT_JUDGED, next(iter(unsure.values())))
            if self.recorder.lost and outcome.verdict not in (*NOTICED, NOT_JUDGED):
                outcome = Outcome(NOT_JUDGED, LOST)
            self.verdicts[id(recorded), name] = outcome
            counts[outcome.verdict] += 1
        found = ", ".join(f"{n} {verdict}" for verdict, n in counts.items())
        return f"  {recorded.title}: {found}"

    def judge(
        self,
        recorded: Recorded,
        names: list[str],
        trying: Callable[[str | None], None] = lambda name: None,
    ) -> Part:
        """Try these mutants, and say before each which it is, or None after the last."""
        tests = [test for test in recorded.tests if test not in self.left_out]
        mutants = [recorded.mutants[name] for name in names]
        self.recorder.catalogs = dict(self.catalogs)
        reads = Reads(self.recorder, recorded.view) if recorded.view else None
        put = partial(Change, self.recorder, recorded, reads.readers if reads else set())
        # All of its mutants, since one that cannot be checked decides for the others too.
        everything = next(all_ for r, all_ in self.chosen if r is recorded)
        check = Check([recorded.mutants[name] for name in everything])
        original = put(recorded.normal, check)
        odd = self.control(tests, original)
        if odd:  # perhaps the check, on the test's connection, is to blame
            original = put(recorded.normal)
            odd = self.control(tests, original)
        unsure = {test: outcome.reason for test, outcome in odd.items()}
        tests = [test for test in tests if test not in odd or odd[test].verdict == PASSED]
        if reads:
            unsure |= {t: why for t, why in reads.unread.items() if t not in self.left_out}
        found: dict[str, Outcome] = {}
        for mutant in mutants:
            if self.stopped():
                raise Stopped
            dropped = check.dropped(mutant.name)
            if dropped:
                found[mutant.name] = Outcome(dropped)
            elif not tests:
                reasons = list(unsure.values()) or [NO_TESTS]
                found[mutant.name] = Outcome(NOT_JUDGED, reasons[0])
            else:
                trying(mutant.name)
                change = put(mutant.sql)
                found[mutant.name] = self.try_(tests, change, check.may_not_bind, original.bound)
        trying(None)
        tried = any(outcome.verdict not in (INVALID, EQUIVALENT) for outcome in found.values())
        after = self.control(tests, put(recorded.normal)) if tests and tried else {}
        return Part(found, unsure, any(o.verdict != PASSED for o in after.values()))

    def control(self, tests: list[str], original: Change) -> dict[str, Outcome]:
        """The tests that cannot judge this query or view, or that only can by failing.

        They run with the original in place of itself, so that a mutant's verdict is about
        its one change and not about how it was put in place.
        """
        outcomes = self.rerun(tests, original)
        return {
            test: outcome if outcome.reason not in ("", SKIPS) else Outcome(NOT_JUDGED, REWRITTEN)
            for test, outcome in outcomes.items()
            if outcome != Outcome(PASSED)
        }

    def try_(
        self, tests: list[str], change: Change, may_not_bind: bool, bound: set[tuple[str, int]]
    ) -> Outcome:
        """`bound` are the calls that DuckDB did not refuse with the original in place."""
        outcomes = self.rerun(tests, change, stop=True).values()
        if may_not_bind and change.refused & bound:
            return Outcome(INVALID)
        found = {outcome.verdict: outcome for outcome in outcomes if outcome.verdict != PASSED}
        for verdict in (KILLED, ERROR, TIMEOUT, NOT_JUDGED):
            if verdict in found:
                return found[verdict]
        missed = [outcome.reason for outcome in outcomes if outcome.reason]
        return Outcome(NOT_JUDGED, missed[0]) if missed else Outcome(SURVIVED)

    # --- one rerun ----------------------------------------------------------------------

    def rerun(
        self, tests: Collection[str], change: Change | None, stop: bool = False
    ) -> dict[str, Outcome]:
        """Each test's outcome, if `stop` then up to the first that kills.

        Everything is torn down at the end, so the next rerun gets new fixtures of every
        scope.
        """
        self.recorder.catalogs = dict(self.catalogs)
        self.recorder.change = change
        items = [item for nodeid, item in self.items.items() if nodeid in tests]
        outcomes = {}
        try:
            for item, following in zip_longest(items, items[1:]):
                outcomes[item.nodeid] = self.one(item, following, change)
                if stop and outcomes[item.nodeid].verdict == KILLED:
                    break
        finally:
            self.recorder.change = None
            try:
                self.session._setupstate.teardown_exact(None)
            except pytest.exit.Exception:
                raise
            except (Exception, pytest.fail.Exception, pytest.skip.Exception):
                pass  # from a fixture, after the verdict
            self.empty_folders()
        return outcomes

    def temporary(self) -> set[Path]:
        """The folders in pytest's temporary folder, if a test has asked for one."""
        factory = getattr(self.session.config, "_tmp_path_factory", None)
        base = factory and factory._basetemp
        if not base or not base.is_dir():
            return set()
        return {path for path in base.iterdir() if path.is_dir() and not path.is_symlink()}

    def empty_folders(self) -> None:
        """Remove the files of the rerun that has ended, or a long run fills the disk.

        The folders stay, so that no later test gets the path of an earlier one: DuckDB
        would give it the earlier database if a connection to that is still open. Windows
        refuses to remove such a file, so it goes after a later rerun.
        """
        for folder in self.temporary() - self.folders:
            shutil.rmtree(folder, ignore_errors=True)
            with suppress(OSError):  # on Windows, if it is still about to go
                folder.mkdir(mode=0o700, exist_ok=True)
            with suppress(OSError):
                if not any(folder.iterdir()):
                    self.folders.add(folder)

    def one(
        self, item: pytest.Item, following: pytest.Item | None, change: Change | None
    ) -> Outcome:
        self.subtest_failed = self.skipped = False
        if change:
            change.begin()
        as_new(item)
        try:
            item.config.hook.pytest_runtest_protocol(item=item, nextitem=following)
        finally:
            if change:
                change.end()
        fixtures = self.recorder.fixtures
        if not change:  # as long as if no fixture had been there from an earlier test
            kept = sum(each.took for each in fixtures.used if each not in fixtures.made)
            self.took[item.nodeid] = time.monotonic() - self.started + kept
        outcome = self.outcome(change, [item.nodeid, *fixtures.used])
        self.forget_errors(change)
        return outcome

    def forget_errors(self, change: Change | None) -> None:
        """An error keeps the test's connections open, and so its database for the next test."""
        if self.failures or self.recorder.broken or self.recorder.raised:
            self.failures.clear()
            self.recorder.broken.clear()
            self.recorder.raised = None
            for name in ("last_exc", "last_type", "last_value", "last_traceback"):
                sys.__dict__.pop(name, None)
            if change and any(con() for con in change.connections):
                gc.collect()

    def outcome(self, change: Change | None, readers: list[Reader]) -> Outcome:
        """`readers` are the test and the fixtures that it used."""
        if change and change.timed_out:
            return Outcome(TIMEOUT)
        if any(locked(error) for error in self.failures):
            return Outcome(NOT_JUDGED, LOCKED)
        verdicts = [self.blame(error) for error in self.failures]
        for verdict in (KILLED, TIMEOUT, ERROR, NOT_JUDGED):
            if verdict in verdicts:
                return Outcome(verdict, FIXTURE if verdict == NOT_JUDGED else "")
        if change is None:
            return Outcome(NOT_JUDGED if self.skipped else PASSED)
        if self.skipped:
            return Outcome(NOT_JUDGED, SKIPS)
        missed = next((change.missed[each] for each in readers if each in change.missed), "")
        if change.applied.isdisjoint(readers):
            return Outcome(NOT_JUDGED, missed or NOT_AGAIN)
        return Outcome(PASSED, missed)

    def blame(self, error: BaseException | None) -> str:
        """The verdict of a failure."""
        causes = list(chain(error))
        in_body = error is None or self.subtest_failed or self.recorder.raised in causes
        if not in_body or any(e in self.recorder.broken for e in causes):
            return NOT_JUDGED
        if isinstance(error, AssertionError | pytest.fail.Exception):
            return KILLED
        for cause in causes:
            if isinstance(cause, duckdb.InterruptException | duckdb.OutOfMemoryException):
                return TIMEOUT
            if isinstance(cause, duckdb.Error):
                return ERROR
        return KILLED

    @contextmanager
    def quietly(self) -> Iterator[None]:
        """Keep the reruns out of the suite's own results."""
        config = self.session.config
        config.pluginmanager.register(self, "duckmut-judge")
        impls = [getattr(config.hook, name)._hookimpls for name in SILENCED]
        before = [list(found) for found in impls]
        for found in impls:
            found[:] = [impl for impl in found if impl.plugin is self]
        properties = {item: list(item.user_properties) for item in self.session.items}
        xml = config.stash.get(xml_key, None)
        config.stash[xml_key] = None  # for the fixtures that write to it
        try:
            yield
        finally:
            config.stash[xml_key] = xml
            for item, own in properties.items():
                item.user_properties[:] = own
            for found, all_ in zip(impls, before, strict=True):
                found[:] = all_
            config.pluginmanager.unregister(self)

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_protocol(self, item: pytest.Item, nextitem: pytest.Item | None) -> bool:
        runtestprotocol(item, nextitem=nextitem, log=False)
        return True

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_setup(self, item: pytest.Item) -> None:
        self.started = time.monotonic()
        change = self.recorder.change
        if change and not change.check:
            change.limit(self.limit + self.took[item.nodeid])

    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_runtest_makereport(self, call: pytest.CallInfo) -> Generator[None, Any, Any]:
        report = yield
        error = call.excinfo.value if call.excinfo else None
        if isinstance(error, KeyboardInterrupt):  # which pytest keeps with --pdb
            raise error
        if report.failed:
            self.failures.append(error)
        self.skipped = self.skipped or report.skipped
        return report

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        """Only a subtest's report gets here."""
        self.subtest_failed = self.subtest_failed or report.failed


def locked(error: BaseException | None) -> bool:
    """Whether a test failed only because another process has its database file open.

    With pytest-xdist that can be another worker, which runs the same test.
    """
    return any(
        isinstance(cause, duckdb.IOException) and any(text in str(cause) for text in LOCKS)
        for cause in chain(error)
    )


def as_new(item: pytest.Item) -> None:
    """Forget what the last run of a test left on it."""
    item._report_sections.clear()
    if isinstance(item.parent, pytest.Class) and not isinstance(item, TestCaseFunction):
        item.__dict__.pop("_instance", None)  # each run of a method gets its own `self`
        item.__dict__.pop("_obj", None)
