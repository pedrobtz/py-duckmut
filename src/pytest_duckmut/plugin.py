"""What pytest calls. Without the options nothing here touches or imports DuckDB."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from functools import partial
from glob import glob
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from _pytest.compat import is_async_function
from _pytest.unittest import TestCaseFunction

if TYPE_CHECKING:
    from pytest_duckmut.accepted import Accepted
    from pytest_duckmut.choice import Choice
    from pytest_duckmut.fixtures import Setup
    from pytest_duckmut.judge import Judge
    from pytest_duckmut.record import Recorder
    from pytest_duckmut.report import Report
    from pytest_duckmut.since import Since
    from pytest_duckmut.workers import Controller


def percentage(text: str) -> float:
    value = float(text)
    if not 0 <= value <= 100:
        raise ValueError
    return value


def seconds(text: str) -> float:
    value = float(text)
    if not 0 < value < float("inf"):
        raise ValueError
    return value


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("duckmut", "mutation testing of DuckDB queries")
    group.addoption(
        "--duckmut",
        action="store_true",
        help="after the tests, change each query and view they read in one place at a time,"
        " rerun the tests that read it, and list the changes that no test noticed",
    )
    group.addoption(
        "--duckmut-record",
        action="store_true",
        help="only count the changes that --duckmut would make; with --duckmut-json, list them",
    )
    group.addoption(
        "--duckmut-only",
        action="append",
        default=[],
        metavar="NAME",
        help="judge only the view or the change of this name, or else the queries that contain"
        " this text; can be given more than once",
    )
    group.addoption(
        "--duckmut-since",
        metavar="REF",
        help="judge only the queries and views that changed since the last commit that HEAD shares"
        " with REF, such as origin/main",
    )
    group.addoption(
        "--duckmut-test-queries",
        action="store_true",
        default=None,
        help="also judge the queries that are written only in the tests, such as one that a test"
        " uses to check a view",
    )
    group.addoption(
        "--duckmut-accept",
        action="store_true",
        default=None,
        help="add the changes that survive to duckmut-accepted.json, so that later runs leave"
        " them out",
    )
    group.addoption(
        "--duckmut-with",
        action="append",
        default=[],
        metavar="NAME",
        help="also make the changes of this kind, which is off by default, such as ranking;"
        " can be given more than once",
    )
    group.addoption(
        "--duckmut-timeout",
        type=seconds,
        metavar="SECONDS",
        help="stop DuckDB if a test runs this much longer with a change than without (default: 10)",
    )
    group.addoption(
        "--duckmut-fail-under",
        type=percentage,
        metavar="PERCENT",
        help="fail if less than this share of the judged changes was noticed, or none was judged",
    )
    group.addoption(
        "--duckmut-json",
        type=Path,
        metavar="FILE",
        help="also write what --duckmut or --duckmut-record found to FILE",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_load_initial_conftests(early_config: pytest.Config) -> None:
    """Start here, before any conftest.py can run `from duckdb import sql`."""
    options = early_config.known_args_namespace
    out = options.duckmut_json
    if options.duckmut and options.duckmut_record:
        raise pytest.UsageError("--duckmut and --duckmut-record do not go together")
    if not options.duckmut:
        for name in ("only", "since", "test_queries", "accept", "timeout", "fail_under"):
            if getattr(options, f"duckmut_{name}") not in (None, []):
                raise pytest.UsageError(f"--duckmut-{name.replace('_', '-')} needs --duckmut")
    if not (options.duckmut or options.duckmut_record):
        for name, given in (("json", out), ("with", options.duckmut_with)):
            if given:
                raise pytest.UsageError(f"--duckmut-{name} needs --duckmut or --duckmut-record")
        return
    used = "--duckmut" if options.duckmut else "--duckmut-record"
    if out and not out.absolute().parent.is_dir():
        raise pytest.UsageError(f"--duckmut-json: no directory {out.absolute().parent}")
    if out and out.is_dir():
        raise pytest.UsageError(f"--duckmut-json: {out.absolute()} is a directory, not a file")

    from pytest_duckmut.tree import too_old

    if old := too_old():
        raise pytest.UsageError(f"{used} {old}")
    from pytest_duckmut.mutate import NAMES, OFF_BY_DEFAULT
    from pytest_duckmut.record import Passing, Recorder

    for name in options.duckmut_with:
        if name not in NAMES:
            known = ", ".join(OFF_BY_DEFAULT)
            raise pytest.UsageError(f"--duckmut-with: no {name!r}; off by default are {known}")

    def temporary() -> Path | None:
        given = getattr(early_config, "workerinput", {}).get("duckmut")
        if given:  # that of the controller, which has one of each worker
            return given[1] and Path(given[1])
        factory = getattr(early_config, "_tmp_path_factory", None)
        return factory and factory._basetemp

    recorder = Recorder(Passing(temporary), {*OFF_BY_DEFAULT} - {*options.duckmut_with})
    from pytest_duckmut.writers import Writers

    recorder.writers = Writers(recorder.test_files)
    if options.duckmut_since is not None:
        from pytest_duckmut.since import Origins

        recorder.origins = Origins()
        recorder.origins.opened.start()
        early_config.add_cleanup(recorder.origins.opened.stop)
    early_config.add_cleanup(recorder.stop)
    recorder.start()
    early_config.pluginmanager.register(Recording(recorder), "duckmut-recording")


class Recording:
    """The hooks that are only there with --duckmut or --duckmut-record."""

    def __init__(self, recorder: Recorder) -> None:
        self.recorder = recorder
        self.judge: Judge | None = None
        self.passed: dict[str, bool] = {}
        self.controller: Controller | None = None  # with pytest-xdist, but not in a worker
        self.is_worker = False
        self.accepted: Accepted | None = None
        self.since: Since | None = None
        self.partial = False  # whether some of the tests were not asked to run
        self.added: int | None = None  # to the file of accepted changes
        self.failed: list[str] = []  # why the run fails although the tests pass

    @pytest.hookimpl(tryfirst=True)
    def pytest_sessionstart(self, session: pytest.Session) -> None:
        """Before pytest-xdist starts its workers."""
        self.is_worker = hasattr(session.config, "workerinput")
        controls = session.config.pluginmanager.hasplugin("dsession")
        self.recorder.passing.workers = self.is_worker or controls
        if session.config.option.duckmut:
            self.prepare(session.config)
        if controls:
            from pytest_duckmut.workers import Controller

            self.controller = Controller(
                session,
                self.recorder,
                partial(self.list_mutants, session),
                partial(self.choose, session.config),
                partial(self.say, session),
                session.config.option.duckmut_timeout or 10,
            )
            session.config.pluginmanager.register(self.controller, "duckmut-controller")

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_setup(self, item: pytest.Item) -> None:
        self.recorder.fixtures.begin(item)

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_teardown(self) -> None:
        self.recorder.fixtures.end()

    def prepare(self, config: pytest.Config) -> None:
        """Raises a pytest.UsageError before the first test, if there is reason for one."""
        option, root = config.option, config.rootpath
        if option.duckmut_since is not None:
            from pytest_duckmut.since import Since

            config.pluginmanager.register(self.recorder.origins, "duckmut-origins")
            if not self.is_worker:  # the controller decides
                skip, out = config.getini("norecursedirs"), option.duckmut_json
                self.since = Since(
                    option.duckmut_since,
                    root,
                    skip,
                    [out.absolute()] if out else [],
                    config.getini("python_files"),
                )
        if not self.is_worker:
            from pytest_duckmut.accepted import Accepted

            self.accepted = Accepted(root)

    def choose(self, config: pytest.Config, partial: bool) -> Choice:
        from pytest_duckmut.choice import choose

        root = config.rootpath
        tests = [each for path in config.getini("testpaths") for each in glob(str(root / path))]
        given = [Path(config.invocation_params.dir, path).resolve() for path in config.args]
        everything = all(
            any(Path(each).resolve().is_relative_to(path) for path in given)
            for each in tests or [root]
        )
        option = config.option
        less = partial or config.getoption("lf", False) or option.ignore or option.ignore_glob
        return choose(
            self.recorder,
            option.duckmut_only,
            self.since,
            self.accepted,
            whole=everything and not less,
            test_queries=bool(option.duckmut_test_queries),
        )

    def pytest_itemcollected(self, item: pytest.Item) -> None:
        if isinstance(item, pytest.Function):  # and not a doctest, which can be in any file
            self.recorder.test_files.add(str(item.path))

    def pytest_deselected(self) -> None:
        self.partial = True

    @pytest.hookimpl(wrapper=True, trylast=True)
    def pytest_runtest_call(self, item: pytest.Item) -> Generator[None, Any, Any]:
        if not isinstance(item, TestCaseFunction):
            with self.recorder.during(item.nodeid):
                return (yield)
        # unittest runs setUp and tearDown in this phase too, so each part counts for itself.
        case, method = getattr(item, "_testcase", None) or item.instance, item.obj
        parts = {item.name: self.part(method, lambda: self.recorder.during(item.nodeid))}
        for name in ("setUp", "asyncSetUp"):
            if hasattr(case, name):
                before = partial(self.setting_up, f"{item.nodeid}/{name}")
                parts[name] = self.part(getattr(case, name), before)
        own = {name: vars(case)[name] for name in parts if name in vars(case)}
        vars(case).update(parts)
        item.obj = parts[item.name]  # pytest puts this in the test case, unless it is async
        try:
            return (yield)
        finally:
            item.obj = method
            for name in parts:
                vars(case).pop(name, None)
            vars(case).update(own)

    def part(self, method: Callable, during: Callable[[], AbstractContextManager]) -> Callable:
        """A method of a test case that runs in this context. Both kinds stay what they are,
        because unittest treats an async one differently."""
        if is_async_function(method):

            @functools.wraps(method)
            async def run(*args: Any, **kwargs: Any) -> Any:
                with during():
                    return await method(*args, **kwargs)

        else:

            @functools.wraps(method)
            def run(*args: Any, **kwargs: Any) -> Any:
                with during():
                    return method(*args, **kwargs)

        return run

    @contextmanager
    def setting_up(self, name: str) -> Generator[Setup, None, None]:
        with self.recorder.fixtures.set_up(name) as setup, self.recorder.during(setup):
            yield setup

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(self, fixturedef: Any, request: Any) -> Generator[None, Any, Any]:
        """Also in the body of a test, which can use request.getfixturevalue()."""
        name = (request.node.nodeid, fixturedef.baseid, fixturedef.argname, request.param_index)
        with (
            self.setting_up("/".join(map(str, name))) as setup,
            self.recorder.fixtures.follow(setup, fixturedef, request),
        ):
            return (yield)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.when == "setup":
            self.passed[report.nodeid] = True
        self.passed[report.nodeid] = self.passed.get(report.nodeid, True) and report.passed

    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_runtestloop(self, session: pytest.Session) -> Generator[None, Any, Any]:
        """Judge the mutants once pytest has run every test, but not if it was stopped."""
        if self.controller:
            self.controller.start()
            try:
                return (yield)
            finally:
                self.controller.close()
                self.judge = self.controller.judge
        broken = session.testsfailed
        result = yield
        option = session.config.option
        if self.is_worker:
            self.work(session, broken)
            return result
        self.list_mutants(session)
        if not option.duckmut or option.collectonly:
            return result
        from pytest_duckmut.judge import Judge

        limit = option.duckmut_timeout or 10
        choice = self.choose(session.config, self.partial or bool(broken))
        self.judge = Judge(session, self.recorder, self.passed, choice, limit)
        self.say(session, self.judge.starts())
        for line in self.judge.run():
            self.say(session, line)
        return result

    def work(self, session: pytest.Session, broken: int) -> None:
        """In a worker of pytest-xdist: send what was recorded, then judge what it is told to."""
        from pytest_duckmut.workers import Recording, Suite, Worker

        option = session.config.option
        worker = Worker(session)
        stopped = bool(session.shouldstop or session.shouldfail)
        if self.recorder.origins:
            self.recorder.origins.opened.stop()
        self.recorder.settle([])  # the controller puts them in order
        recording = Recording.of(self.recorder)
        some = self.partial or bool(broken)
        suite = Suite(recording, self.passed, session.testsfailed, broken, stopped, some)
        worker.send("suite", suite)
        if option.duckmut and not option.collectonly:
            worker.judge(self.recorder, option.duckmut_timeout or 10)

    def say(self, session: pytest.Session, line: str) -> None:
        reporter = session.config.pluginmanager.getplugin("terminalreporter")
        if reporter and reporter.verbosity >= 0:
            reporter.ensure_newline()
            reporter.write_line(line)

    def list_mutants(self, session: pytest.Session) -> None:
        if self.recorder.listing:
            return
        if self.recorder.origins:
            self.recorder.origins.opened.stop()  # from here on it is duckmut that reads files
        from pytest_duckmut.sources import Files, locate
        from pytest_duckmut.texts import find_those_of_tests

        items = getattr(session, "items", [])
        self.recorder.settle(
            self.controller.tests if self.controller else [item.nodeid for item in items]
        )
        self.recorder.finish()
        locate(
            self.recorder, Files(session.config.rootpath, session.config.getini("norecursedirs"))
        )

        find_those_of_tests(self.recorder, session.config.rootpath)

    @pytest.hookimpl(tryfirst=True)
    def pytest_sessionfinish(self, session: pytest.Session) -> None:
        if self.is_worker:
            return
        self.list_mutants(session)  # if pytest was stopped
        option = session.config.option
        found = self.recorder.as_json()
        if self.judge:
            from pytest_duckmut.report import Report

            report = Report(self.judge)
            found = report.as_json()
            least = option.duckmut_fail_under
            if least is not None and report.score is None and not report.nothing_to_do:
                self.failed.append(
                    f"no score for --duckmut-fail-under={least:g}: no change was judged"
                )
            elif least is not None and report.score is not None and report.score < least:
                self.failed.append(f"the score is under --duckmut-fail-under={least:g}")
            if option.duckmut_accept and session.exitstatus in (0, 1):
                self.accept(report)
        if option.duckmut_json:
            text = json.dumps(found, indent=1, ensure_ascii=False)
            try:
                option.duckmut_json.write_text(text + "\n", encoding="utf-8")
            except OSError as error:
                self.failed.append(f"--duckmut-json could not be written: {error}")
        if self.failed and session.exitstatus == pytest.ExitCode.OK:
            session.exitstatus = pytest.ExitCode.TESTS_FAILED

    def accept(self, report: Report) -> None:
        try:
            self.added = self.accepted.add(self.recorder, report.survived)
        except (OSError, pytest.UsageError) as error:
            self.failed.append(f"--duckmut-accept added nothing: {error}")

    def pytest_terminal_summary(self, terminalreporter: pytest.TerminalReporter) -> None:
        option = terminalreporter.config.option
        if not self.judge:
            terminalreporter.section("duckmut: recorded, nothing mutated")
            if option.duckmut:
                terminalreporter.line("No change was judged, because the tests were not all run.")
            lines = self.recorder.summary()
        else:
            from pytest_duckmut.report import Report

            terminalreporter.section("duckmut")
            lines = Report(self.judge).lines(verbose=terminalreporter.verbosity > 0)
        for line in lines:
            terminalreporter.line(line)
        if self.added is not None:
            terminalreporter.line(self.accepted.says(self.added))
        for why in self.failed:
            terminalreporter.line(f"FAILED: {why}", red=True)
