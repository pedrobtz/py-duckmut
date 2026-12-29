"""`--duckmut-since REF`: judge the queries and views that changed since a commit.

Git says which files changed. A query belongs to its .sql file, to the files of the tests
that read it and of their fixtures, and to the files whose code ran it, which are noted
from Python's call stack. If it is not known where its text was written, any change may
have changed it, so then it is judged.
"""

from __future__ import annotations

import inspect
import os
import subprocess
import sys
import sysconfig
from collections.abc import Collection, Iterable
from fnmatch import fnmatch
from functools import cache
from pathlib import Path

import pytest

from pytest_duckmut.accepted import FILE as ACCEPTED
from pytest_duckmut.record import CREATES_VIEW, Recorded, Recorder, split_name
from pytest_duckmut.sources import VIEW_NAME, Files
from pytest_duckmut.texts import one_name, one_space, pieces

OPTION = "--duckmut-since"
SHALLOW = (
    "This clone has only a part of the history. Get all of it first: with `git fetch --unshallow`,"
    " or in GitHub Actions with `fetch-depth: 0` for actions/checkout"
)
PROSE = (".md", ".rst", ".pyc")  # what no query is made from


class Origins:
    """The files that had a part in each query and test. A worker sends its own."""

    def __init__(self) -> None:
        self.stacks: dict[str, set[frozenset[str]]] = {}  # by the text of a query
        self.tests: dict[str, set[str]] = {}

    def note(self, texts: Iterable[str]) -> None:
        """Called by what a wrapper asks, so the code that called DuckDB is three frames up."""
        frame, files = sys._getframe(3), set()
        while frame:
            files.add(frame.f_code.co_filename)
            frame = frame.f_back
        stack = frozenset(files)
        for text in texts:
            self.stacks.setdefault(text, set()).add(stack)

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_teardown(self, item: pytest.Item) -> None:
        """The test's own file, each conftest.py that it can have, and those of its fixtures."""
        if item.nodeid in self.tests:
            return
        found = {str(item.path), *(str(p / "conftest.py") for p in item.path.parents)}
        request = getattr(item, "_request", None)
        for fixture in getattr(request, "_fixture_defs", {}).values():
            for function in (fixture.func, inspect.unwrap(fixture.func)):
                if code := getattr(function, "__code__", None):
                    found.add(code.co_filename)
        self.tests[item.nodeid] = found

    def add(self, other: Origins) -> None:
        for text, stacks in other.stacks.items():
            self.stacks.setdefault(text, set()).update(stacks)
        self.tests |= other.tests


def git(folder: Path | str, *arguments: str) -> tuple[int, str]:
    """The exit status, and what git wrote: if that is not 0, the first line of its error."""
    environment = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}  # it only reads
    try:
        done = subprocess.run(
            ["git", "-C", str(folder), *arguments], capture_output=True, env=environment
        )
    except OSError as error:
        raise pytest.UsageError(f"{OPTION} needs git, which could not be run: {error}") from None
    out = (done.stderr if done.returncode else done.stdout).decode("utf-8", "surrogateescape")
    return done.returncode, out.strip().partition("\n")[0] if done.returncode else out


class Since:
    """What changed in the project since the last commit that REF and HEAD share."""

    def __init__(
        self,
        ref: str,
        root: Path,
        skip: Collection[str],
        ours: Iterable[Path],
        test_files: Collection[str] = ("test_*.py", "*_test.py"),  # as pytest has them
    ) -> None:
        self.ref, self.root, self.skip = ref, root, skip
        failed, up = git(root, "rev-parse", "--show-cdup")
        if failed:
            raise pytest.UsageError(f"{OPTION} needs a git repository, and {root} is in none: {up}")
        self.folder = root / up.strip()
        self.top = f"{self.real(self.folder)}/"
        base = self.base()
        diff = ("-c", "diff.relative=false", "diff", "--name-only", "--no-renames", "-z")
        new = self.ask("ls-files", "--others", "--exclude-standard", "-z")
        self.known = self.ask("ls-files", "-z") | new  # to git: what it ignores can change unseen
        # A virtual environment can be in the project. Or the project is in /usr, the prefix.
        prefixes = [p for p in (sys.prefix, sys.base_prefix) if self.real(p).startswith(self.top)]
        installed = (sysconfig.get_path("stdlib"), Path(__file__).parent, *prefixes)
        self.installed = tuple(f"{self.real(p)}/" for p in installed)
        self.within, self.copied = cache(self.within), cache(self.copied)
        ours = {self.within(path) for path in (*ours, root / ACCEPTED)}
        self.changed = (self.ask(*diff, base, "--") | new) - ours
        gone = self.ask(*diff[:-2], "--find-renames", "--diff-filter=D", "-z", base, "--")
        self.lost_tests = any(self.is_test(name, test_files) for name in gone)
        self.any_source = any(
            not name.endswith(PROSE) and "/__pycache__/" not in f"/{name}" for name in self.changed
        )

    def base(self) -> str:
        shallow = git(self.root, "rev-parse", "--is-shallow-repository")[1].strip() == "true"
        hint = f". {SHALLOW}" if shallow else ""
        if not self.ref or self.ref.startswith("-"):  # git would take it for an option
            raise pytest.UsageError(f"{OPTION}: {self.ref!r} is not the name of a commit")
        failed, commit = git(
            self.root, "rev-parse", "--verify", "--quiet", f"{self.ref}^{{commit}}"
        )
        if failed:
            raise pytest.UsageError(f"{OPTION}: git knows no commit {self.ref!r}{hint}")
        failed, base = git(self.root, "merge-base", commit.strip(), "HEAD")
        if failed:
            why = base or f"{self.ref!r} and HEAD have no commit in common"
            raise pytest.UsageError(f"{OPTION}: {why}{hint}")
        return base.strip()

    def ask(self, *arguments: str) -> set[str]:
        """The files that git lists, from the top of the repository."""
        failed, out = git(self.folder, *arguments)
        if failed:
            raise pytest.UsageError(f"{OPTION}: {out}")
        return {one_name(name).rstrip("/") for name in out.split("\0") if name}

    def real(self, path: str | Path) -> str:
        return one_name(os.path.realpath(self.root / path))

    def within(self, path: str | Path) -> str | None:
        """The name that git has for a file of the project; None if it is not one."""
        real = self.real(path)
        if (
            str(path).startswith("<")  # such as <string>
            or not real.startswith(self.top)
            or real.startswith(self.installed)
            or {"site-packages", "dist-packages"} & {*real.split("/")}
        ):
            return None
        return real.removeprefix(self.top)

    def is_test(self, name: str, patterns: Collection[str]) -> bool:
        """Whether pytest would have collected this file, or it is a conftest.py."""
        file = f"{self.top}{name}"
        return file.startswith(f"{self.real(self.root).rstrip('/')}/") and any(
            fnmatch(file, f"*/{pattern}") if "/" in pattern else fnmatch(Path(file).name, pattern)
            for pattern in map(one_name, (*patterns, "conftest.py"))
        )

    def files_of(self, paths: Iterable[str]) -> tuple[set[str], bool]:
        """The files of the project among these, and whether that is certain. Of an installed copy
        it is not known which version it is, nor that it is one."""
        found, sure = set(), True
        for path in paths:
            if name := self.within(path):
                found.add(name)
            elif copied := self.copied(path):
                found |= copied
                sure = False
        return found, sure

    def copied(self, path: str) -> set[str]:
        """The files that an installed one can be a copy of."""
        for folder in ("/site-packages/", "/dist-packages/"):
            _, found, name = one_name(path).rpartition(folder)
            if found:
                return {each for each in self.known if f"/{each}".endswith(f"/{name}")}
        return set()

    def did_change(self, name: str) -> bool:
        """Also if it is in a folder that git shows as one, such as a submodule."""
        parts = name.split("/")
        return any("/".join(parts[:i]) in self.changed for i in range(1, len(parts) + 1))

    def judge_these(self, recorder: Recorder, entries: list[Recorded]) -> dict[int, bool]:
        """By the id of each query and view to judge, whether that is only in doubt."""
        if not self.changed:
            return {}
        self.written: dict[str, set[str]] = {}  # the files that have a text
        for suffix in (".py", ".sql"):
            for name, text in Files(self.root, self.skip, suffix).texts.items():
                name = self.within(self.root / name)
                if name in self.known:
                    try:
                        for piece in pieces(name, text):
                            self.written.setdefault(piece, set()).add(name)
                    except (SyntaxError, ValueError, RecursionError):
                        continue
        views: dict[str, list[str]] = {}  # the texts that create one, by its name
        for text in recorder.creating:
            for create in CREATES_VIEW.finditer(text):
                if name := VIEW_NAME.match(text, create.end()):
                    views.setdefault(split_name(name[1])[-1].lower(), []).append(text)
        found = {}
        for entry in entries:
            files, sure = self.files(recorder.origins, entry, views)
            changed = any(map(self.did_change, files))
            if changed or (self.any_source and not sure):
                found[id(entry)] = not changed
        return found

    def files(
        self, origins: Origins, entry: Recorded, views: dict[str, list[str]]
    ) -> tuple[set[str], bool]:
        """The files that a query or view belongs to, and whether these are all."""
        file = self.within(self.root / entry.file) if entry.file else None
        found, sure = {file} - {None}, True
        texts = list(entry.texts)
        if entry.view:
            texts = views.get(entry.view.partition(".")[2].lower(), [])
            sure = bool(texts)
        for text in texts:
            places = self.written.get(one_space(text), set())
            found |= places
            sure = sure and bool(
                places or (file in self.known and (entry.view or text == entry.sql))
            )
        for text in {*entry.texts, *texts}:
            for stack in origins.stacks.get(text, [()]):
                ran, certain = self.files_of(stack)
                found |= ran
                sure = sure and certain and bool(ran) and ran <= self.known
        for test in entry.tests:
            theirs = origins.tests.get(test, set())
            used, certain = self.files_of(theirs)
            found |= used
            sure = sure and certain and bool(theirs)
        return found, sure and not self.lost_tests
