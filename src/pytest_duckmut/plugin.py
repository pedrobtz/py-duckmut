"""What pytest calls. Without the option nothing here touches or imports DuckDB."""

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
    from pytest_duckmut.record import Recorder


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("duckmut", "mutation testing of DuckDB queries")
    group.addoption(
        "--duckmut-record",
        action="store_true",
        help="list the mutants of the queries and views that each test reads; mutates nothing",
    )
    group.addoption(
        "--duckmut-json",
        type=Path,
        metavar="FILE",
        help="also write what --duckmut-record found to FILE",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_load_initial_conftests(early_config: pytest.Config) -> None:
    """Start here, before any conftest.py can run `from duckdb import sql`."""
    options = early_config.known_args_namespace
    out = options.duckmut_json
    if not options.duckmut_record:
        if out:
            raise pytest.UsageError("--duckmut-json needs --duckmut-record")
        return
    if out and not out.absolute().parent.is_dir():
        raise pytest.UsageError(f"--duckmut-json: no directory {out.absolute().parent}")
    if getattr(options, "numprocesses", None):
        raise pytest.UsageError("--duckmut-record does not work with pytest-xdist yet")

    import duckdb

    if int(duckdb.__version__.split(".")[0]) < 2:
        raise pytest.UsageError(
            f"--duckmut-record needs DuckDB 2.0 or newer, this is {duckdb.__version__}"
        )
    from pytest_duckmut.record import Recorder

    recorder = Recorder()
    early_config.add_cleanup(recorder.stop)
    recorder.start()
    early_config.pluginmanager.register(Recording(recorder, out), "duckmut-recording")


class Recording:
    """The hooks that are only there while recording."""

    def __init__(self, recorder: Recorder, out: Path | None) -> None:
        self.recorder, self.out = recorder, out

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

    def pytest_sessionfinish(self) -> None:
        self.recorder.finish()
        if self.out:
            text = json.dumps(self.recorder.as_json(), indent=1, ensure_ascii=False)
            self.out.write_text(text + "\n", encoding="utf-8")

    def pytest_terminal_summary(self, terminalreporter: pytest.TerminalReporter) -> None:
        terminalreporter.section("duckmut: recorded, nothing mutated")
        for line in self.recorder.summary():
            terminalreporter.line(line)
