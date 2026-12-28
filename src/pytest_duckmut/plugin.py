"""What pytest calls. Without the options nothing here touches or imports DuckDB."""

from __future__ import annotations

import functools
import json
from collections.abc import Generator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from _pytest.compat import is_async_function
from _pytest.unittest import TestCaseFunction

if TYPE_CHECKING:
    from pytest_duckmut.judge import Judge
    from pytest_duckmut.record import Recorder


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
        help="only list the changes that --duckmut would make, and the tests that read each",
    )
    group.addoption(
        "--duckmut-only",
        action="append",
        default=[],
        metavar="NAME",
        help="judge only the view or the mutant of this name, or else the queries that contain"
        " this text; can be given more than once",
    )
    group.addoption(
        "--duckmut-timeout",
        type=seconds,
        metavar="SECONDS",
        help="stop a test that runs this much longer with a change than without (default: 10)",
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
        for name in ("only", "timeout", "fail_under"):
            if getattr(options, f"duckmut_{name}") not in (None, []):
                raise pytest.UsageError(f"--duckmut-{name.replace('_', '-')} needs --duckmut")
    if not (options.duckmut or options.duckmut_record):
        if out:
            raise pytest.UsageError("--duckmut-json needs --duckmut or --duckmut-record")
        return
    used = "--duckmut" if options.duckmut else "--duckmut-record"
    if out and not out.absolute().parent.is_dir():
        raise pytest.UsageError(f"--duckmut-json: no directory {out.absolute().parent}")
    if getattr(options, "numprocesses", None):
        raise pytest.UsageError(f"{used} does not work with pytest-xdist yet")

    import duckdb

    if int(duckdb.__version__.split(".")[0]) < 2:
        raise pytest.UsageError(f"{used} needs DuckDB 2.0 or newer, this is {duckdb.__version__}")
    from pytest_duckmut.record import Passing, Recorder

    def temporary() -> Path | None:
        factory = getattr(early_config, "_tmp_path_factory", None)
        return factory and factory._basetemp

    recorder = Recorder(Passing(temporary))
    early_config.add_cleanup(recorder.stop)
    recorder.start()
    early_config.pluginmanager.register(Recording(recorder), "duckmut-recording")


class Recording:
    """The hooks that are only there with --duckmut or --duckmut-record."""

    def __init__(self, recorder: Recorder) -> None:
        self.recorder = recorder
        self.judge: Judge | None = None
        self.passed: dict[str, bool] = {}

    @pytest.hookimpl(wrapper=True, trylast=True)
    def pytest_runtest_call(self, item: pytest.Item) -> Generator[None, Any, Any]:
        if not isinstance(item, TestCaseFunction):
            with self.recorder.during(item.nodeid):
                return (yield)
        # unittest runs setUp and tearDown in this phase too, so only the method counts.
        method = item.obj
        if is_async_function(method):  # unittest does not call it through `obj`
            return (yield)  # so all its queries are reported as outside a body

        @functools.wraps(method)
        def body(*args: Any, **kwargs: Any) -> Any:
            with self.recorder.during(item.nodeid):
                return method(*args, **kwargs)

        item.obj = body
        try:
            return (yield)
        finally:
            item.obj = method

    @pytest.hookimpl(wrapper=True)
    def pytest_fixture_setup(self) -> Generator[None, Any, Any]:
        """A test can ask for a fixture from its body, with request.getfixturevalue()."""
        with self.recorder.during(None):
            return (yield)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.when == "setup":
            self.passed[report.nodeid] = True
        self.passed[report.nodeid] = self.passed.get(report.nodeid, True) and report.passed

    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_runtestloop(self, session: pytest.Session) -> Generator[None, Any, Any]:
        """Judge the mutants once pytest has run every test, but not if it was stopped."""
        result = yield
        option = session.config.option
        self.list_mutants(session)
        if not option.duckmut or option.collectonly:
            return result
        from pytest_duckmut.judge import Judge

        limit = option.duckmut_timeout or 10
        self.judge = Judge(session, self.recorder, self.passed, option.duckmut_only, limit)
        reporter = session.config.pluginmanager.getplugin("terminalreporter")
        if reporter and reporter.verbosity >= 0:
            total = sum(len(names) for _, names in self.judge.chosen)
            reporter.ensure_newline()
            reporter.write_line(f"duckmut: judging {total} mutants")
        for recorded, counts in self.judge.run():
            if reporter and reporter.verbosity >= 0:
                found = ", ".join(f"{n} {verdict}" for verdict, n in counts.items())
                reporter.write_line(f"  {recorded.title}: {found}")
        return result

    def list_mutants(self, session: pytest.Session) -> None:
        if self.recorder.listing:
            return
        from pytest_duckmut.sources import Files, locate

        self.recorder.finish()
        locate(
            self.recorder, Files(session.config.rootpath, session.config.getini("norecursedirs"))
        )

    @pytest.hookimpl(tryfirst=True)
    def pytest_sessionfinish(self, session: pytest.Session) -> None:
        self.list_mutants(session)  # if pytest was stopped
        option = session.config.option
        found = self.recorder.as_json()
        if self.judge:
            from pytest_duckmut.report import Report

            report = Report(self.judge)
            found = report.as_json()
            least = option.duckmut_fail_under
            self.too_low = least is not None and (report.score is None or report.score < least)
            if self.too_low and session.exitstatus == pytest.ExitCode.OK:
                session.exitstatus = pytest.ExitCode.TESTS_FAILED
        if option.duckmut_json:
            text = json.dumps(found, indent=1, ensure_ascii=False)
            option.duckmut_json.write_text(text + "\n", encoding="utf-8")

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
        if self.judge and self.too_low:
            terminalreporter.line(
                f"FAILED: the score is under --duckmut-fail-under={option.duckmut_fail_under:g}",
                red=True,
            )
