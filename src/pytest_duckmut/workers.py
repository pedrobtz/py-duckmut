"""`--duckmut` with pytest-xdist: share the mutants among its workers, join what they find.

Each worker runs its share of the suite and sends what it recorded. The controller joins
that, lists the mutants and sends them back. Every worker then runs the tests once with
nothing changed, and what fails in one of them is left out in all. After that, each takes
one piece of work at a time: some of the mutants of one query or view, with runs of the
original before and after them, as `Judge.judge` does it.

A worker does all this at the end of its own test loop, so xdist waits for it, and starts
another if it dies. They talk over a channel of their own, because xdist refuses events
that it does not know.
"""

from __future__ import annotations

import math
import pickle
import queue
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterable
from contextlib import suppress
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, NamedTuple

import pytest

from pytest_duckmut.choice import Choice
from pytest_duckmut.judge import NOT_JUDGED, Judge, Outcome, Part, Stopped
from pytest_duckmut.record import Catalog, Recorded, Recorder, Seen

if TYPE_CHECKING:
    from pytest_duckmut.since import Origins

INPUT = "duckmut"  # the key of what a worker gets, in xdist's `workerinput`
GONE = b""  # what comes from a channel when its other end is gone
CRASHED = "the worker that ran its tests died"

FEWEST = 8  # mutants in a piece; each piece also runs the original, before and after
PIECES = 3  # for each worker, if they were all as long
LAST = 2  # seconds for a worker to send what it recorded, if xdist stops the run


class Recording(NamedTuple):
    """What one process recorded."""

    seen: dict[Seen, None]
    ran: dict[tuple[str, str], str]
    creating: dict[str, None]
    not_mutated: Counter[tuple[str, str]]
    catalogs: dict[str, Catalog]
    origins: Origins | None

    @classmethod
    def of(cls, recorder: Recorder) -> Recording:
        return cls(*(getattr(recorder, name) for name in cls._fields))


class Suite(NamedTuple):
    """What a worker knows when it has run its share of the suite."""

    recording: Recording
    passed: dict[str, bool]
    failed: int
    broken: int  # test files that could not be collected
    stopped: bool
    partial: bool = False  # whether some of the tests were not asked to run


class Listed(NamedTuple):
    """What every worker needs to judge: the same for all, whatever each has recorded."""

    recorded: dict[tuple[str | None, str], Recorded]
    ran: dict[tuple[str, str], str]
    creating: dict[str, None]
    catalogs: dict[str, Catalog]
    passed: dict[str, bool]
    choice: Choice


def join(recorder: Recorder, recordings: Iterable[Recording], tests: Iterable[str]) -> None:
    """Add what the workers recorded, in the order in which one process runs the tests."""
    place = {test: i for i, test in enumerate(tests)}
    seen: dict[Seen, None] = {}
    ran: dict[tuple[str, str], str] = {}
    for each in recordings:
        same = {id(c): recorder.catalogs.setdefault(key, c) for key, c in each.catalogs.items()}
        for one in each.seen:
            seen[replace(one, catalog=one.catalog and same[id(one.catalog)])] = None
        ran |= each.ran
        recorder.creating |= each.creating
        recorder.not_mutated.update(each.not_mutated)
        if recorder.origins:
            recorder.origins.add(each.origins)
    last = len(place)
    recorder.seen |= dict.fromkeys(sorted(seen, key=lambda one: place.get(one.test, last)))
    recorder.ran |= dict(sorted(ran.items(), key=lambda entry: place.get(entry[0][0], last)))


# --- in a worker ------------------------------------------------------------------------


class Worker:
    """The worker's end of the channel."""

    def __init__(self, session: pytest.Session) -> None:
        self.session = session
        self.channel = session.config.workerinput[INPUT][0]
        self.inbox: queue.SimpleQueue[bytes] = queue.SimpleQueue()
        self.stopped = threading.Event()
        self.channel.setcallback(self.receive, endmarker=GONE)

    def receive(self, message: bytes) -> None:
        if message == GONE:
            self.stopped.set()
        self.inbox.put(message)

    def send(self, *message: Any) -> None:
        self.channel.send(pickle.dumps(message))

    def next(self) -> tuple | None:
        """What to do now, or None if there is no more."""
        message = self.inbox.get()
        return None if self.stopped.is_set() else pickle.loads(message)

    def judge(self, recorder: Recorder, limit: float) -> None:
        """Do what the controller asks, until it closes the channel."""
        message = self.next()
        if message is None:
            return
        (listed,) = message
        for name in ("recorded", "ran", "creating", "catalogs"):
            setattr(recorder, name, getattr(listed, name))
        recorder.listing = True
        judge = Judge(self.session, recorder, listed.passed, listed.choice, limit)
        judge.stopped = self.stopped.is_set
        with judge.ready():
            try:
                while message := self.next():
                    what, *given = message
                    if what == "baseline":
                        self.send("baseline", judge.baseline(), judge.took)
                    elif what == "left out":
                        judge.left_out, judge.took = given
                    else:
                        entry, names = given
                        recorded, _ = judge.chosen[entry]
                        self.send("part", judge.judge(recorded, names, self.trying))
            except Stopped:
                return

    def trying(self, mutant: str | None) -> None:
        self.send("trying", mutant)


# --- in the controller ------------------------------------------------------------------


@dataclass
class Piece:
    entry: int  # in Judge.chosen
    names: list[str]


@dataclass
class Node:
    """What the controller knows of one worker."""

    channel: Any
    suite: Suite | None = None
    asked: bool = False  # for its run with nothing changed
    baseline: tuple[dict[str, str], dict[str, float]] | None = None
    piece: Piece | None = None
    trying: str | None = None
    gone: bool = False

    def send(self, *message: Any) -> None:
        if not self.gone:
            with suppress(OSError):  # it died, and GONE is on its way
                self.channel.send(pickle.dumps(message))

    def close(self) -> None:
        self.gone = True
        with suppress(OSError):
            self.channel.close()


@dataclass
class Entry:
    """The pieces of one query or view."""

    left: int
    parts: list[Part] = field(default_factory=list)


class Controller:
    """Hears the workers in a thread, because xdist's loop has the main one."""

    def __init__(
        self,
        session: pytest.Session,
        recorder: Recorder,
        finish: Callable[[], None],  # lists the mutants
        choose: Callable[[bool], Choice],
        say: Callable[[str], None],
        limit: float,
    ) -> None:
        self.session, self.recorder, self.finish = session, recorder, finish
        self.choice = choose
        self.say, self.limit = say, limit
        self.option = session.config.option
        self.xdist = session.config.pluginmanager.getplugin("dsession")
        self.nodes: dict[Any, Node] = {}  # by xdist's object for it
        self.tests: list[str] = []
        self.inbox: queue.SimpleQueue[tuple[Any, bytes]] = queue.SimpleQueue()
        self.judge: Judge | None = None
        self.listed = b""
        self.pieces: list[Piece] = []
        self.entries: dict[int, Entry] = {}
        self.judging = self.done = False
        self.over = threading.Event()
        self.error: BaseException | None = None
        self.thread = threading.Thread(target=self.follow, name="duckmut", daemon=True)

    @pytest.hookimpl
    def pytest_configure_node(self, node: Any) -> None:
        """Before a worker starts, also one that takes the place of another."""
        channel = node.gateway.newchannel()
        factory = getattr(self.session.config, "_tmp_path_factory", None)
        node.workerinput[INPUT] = (channel, factory and str(factory.getbasetemp()))
        self.nodes[node] = Node(channel)
        channel.setcallback(lambda message: self.inbox.put((node, message)), endmarker=GONE)

    @pytest.hookimpl
    def pytest_xdist_node_collection_finished(self, ids: list[str]) -> None:
        self.tests = self.tests or list(ids)

    def start(self) -> None:
        if self.option.duckmut and not self.option.collectonly:
            self.thread.start()

    def close(self) -> None:
        """When xdist's loop has ended, for whatever reason."""
        self.over.set()
        if self.thread.ident:
            self.thread.join()
        if not (self.error or self.recorder.listing):  # nothing to judge, or not all was run
            self.hear_the_last()
        for node in self.nodes.values():
            node.close()
        if self.error:
            raise self.error
        if not self.recorder.listing:
            self.list(stopped=self.stopped())

    def hear_the_last(self) -> None:
        """Take what the workers have sent.

        After `-x`, xdist stops as soon as it hears of a failure, and the worker is still
        about to send what it recorded.
        """
        end = time.monotonic() + (LAST if getattr(self.xdist, "shouldstop", False) else 0)
        while any(not (node.suite or node.gone) for node in self.nodes.values()):
            try:
                node, message = self.inbox.get(timeout=max(0, end - time.monotonic()))
            except queue.Empty:
                return
            self.hear(self.nodes[node], message)

    # --- the thread ---------------------------------------------------------------------

    def follow(self) -> None:
        while not self.over.is_set():
            try:
                node, message = self.inbox.get(timeout=0.2)
            except queue.Empty:
                node = None
            try:
                if node:
                    self.hear(self.nodes[node], message)
                if not self.done:
                    self.advance()
            except BaseException as error:
                self.error, self.done = error, True
            if self.done:  # also for a worker that starts only now
                for each in list(self.nodes.values()):
                    if each.suite and not each.gone:
                        each.close()

    def hear(self, node: Node, message: bytes) -> None:
        if message == GONE:
            node.gone = True
            if node.piece and not self.done:
                self.died(node, node.piece)
            return
        what, *given = pickle.loads(message)
        if what == "suite":
            (node.suite,) = given
            if self.listed and not self.done:  # it took the place of one that died
                self.begin(node)
        elif what == "baseline":
            node.baseline = tuple(given)
        elif what == "trying":
            (node.trying,) = given
        elif what == "part":
            piece, node.piece, node.trying = node.piece, None, None
            self.add(piece, *given)

    def advance(self) -> None:
        if not self.listed:
            # xdist adds a worker's replacement before it removes the worker, so these are
            # all that can still run a test.
            active = [self.nodes[node] for node in list(self.xdist._active_nodes)]
            if not active or not all(node.suite for node in active):
                return
            stopped = self.stopped()
            self.list(stopped)
            if stopped:
                self.done = True
                return
            self.choose()
            for node in active:
                self.begin(node)
        if getattr(self.xdist, "shouldstop", False):
            self.done = True
            return
        if not self.judging:
            asked = [node for node in self.nodes.values() if node.asked]
            if not any(n.baseline for n in asked) or any(
                not n.gone and not n.baseline for n in asked
            ):
                return
            self.judging = True
            self.share([node.baseline for node in asked if node.baseline])
            for node in asked:
                node.send("left out", self.judge.left_out, self.judge.took)
        for node in self.nodes.values():
            if self.pieces and node.asked and not node.gone and not node.piece:
                node.piece = self.pieces.pop(0)
                node.send("judge", node.piece.entry, node.piece.names)
        self.done = not self.entries

    def stopped(self) -> bool:
        """Whether pytest was told to stop before the last test, so nothing is judged."""
        suites = [node.suite for node in self.nodes.values() if node.suite]
        broken = max((suite.broken for suite in suites), default=0)
        failed = broken + sum(suite.failed - suite.broken for suite in suites)
        most = self.option.maxfail
        return bool(
            getattr(self.xdist, "shouldstop", False)
            or any(suite.stopped for suite in suites)
            or (most and failed >= most)
            or (broken and not self.option.continue_on_collection_errors)
        )

    def list(self, stopped: bool) -> None:
        suites = [node.suite for node in self.nodes.values() if node.suite]
        join(self.recorder, [suite.recording for suite in suites], self.tests)
        self.passed: dict[str, bool] = {}
        for suite in suites:
            for test, passed in suite.passed.items():
                self.passed[test] = passed and self.passed.get(test, True)
        if not stopped:
            self.recorder.lost = [test for test in self.tests if test not in self.passed]
        self.finish()

    def choose(self) -> None:
        recorder, suites = self.recorder, [node.suite for node in self.nodes.values() if node.suite]
        choice = self.choice(any(suite.partial for suite in suites))
        self.judge = Judge(self.session, recorder, self.passed, choice, self.limit)
        self.say(self.judge.starts())
        self.entries = {i: Entry(0) for i in range(len(self.judge.chosen))}
        self.listed = pickle.dumps(
            (
                Listed(
                    recorder.recorded,
                    recorder.ran,
                    recorder.creating,
                    recorder.catalogs,
                    self.passed,
                    choice,
                ),
            )
        )

    def begin(self, node: Node) -> None:
        """Send a worker what it needs, and ask for its run with nothing changed."""
        if node.gone:
            return
        try:
            node.channel.send(self.listed)
        except OSError:
            return
        node.asked = True
        if self.judging:
            node.send("left out", self.judge.left_out, self.judge.took)
        else:
            node.send("baseline")

    def share(self, baselines: list[tuple[dict[str, str], dict[str, float]]]) -> None:
        """Cut the work in pieces, the longest first, so that no worker ends long after others."""
        judge = self.judge
        for left_out, took in baselines:
            judge.leave_out(left_out)
            for test, seconds in took.items():
                judge.took[test] = max(seconds, judge.took.get(test, 0))
        workers = sum(node.asked and not node.gone for node in self.nodes.values()) or 1
        costs = []
        for recorded, names in judge.chosen:
            once = sum(judge.took.get(t, 0) for t in recorded.tests if t not in judge.left_out)
            costs.append((len(names) + 2) * once)
        share = sum(costs) / workers / PIECES or 1
        sized = []
        for i, (_, names) in enumerate(judge.chosen):
            many = min(workers, math.ceil(costs[i] / share), len(names) // FEWEST) or 1
            self.entries[i].left = many
            sized += [(costs[i] / many, Piece(i, names[at::many])) for at in range(many)]
        if workers > 1:  # one worker keeps the order of a run without any
            sized.sort(key=lambda each: -each[0])
        self.pieces = [piece for _, piece in sized]

    def add(self, piece: Piece, part: Part, again: Piece | None = None) -> None:
        """Take what was found for a piece, and join the query or view if it was the last."""
        entry = self.entries[piece.entry]
        entry.parts.append(part)
        if again:
            self.pieces.insert(0, again)
            return
        entry.left -= 1
        if not entry.left:
            recorded, _ = self.judge.chosen[piece.entry]
            self.say(self.judge.join(recorded, entry.parts))
            del self.entries[piece.entry]

    def died(self, node: Node, piece: Piece) -> None:
        """Blame the mutant that was being tried, and give the others to another worker.

        What the worker had found for those is not known to hold: the original did not run
        after them.
        """
        node.piece = None
        blamed = [node.trying] if node.trying else piece.names
        rest = [name for name in piece.names if name not in blamed]
        part = Part({name: Outcome(NOT_JUDGED, CRASHED) for name in blamed})
        self.add(piece, part, Piece(piece.entry, rest) if rest else None)
