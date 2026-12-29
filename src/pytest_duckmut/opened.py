"""Which files the tests opened, for `--duckmut-since`.

If it is not known where the text of a query was written, it can only be in a file that the run
used. Python tells of each file that it opens, also of modules and of those that are not there.
"""

from __future__ import annotations

import os
import sys
import sysconfig
from functools import cache
from importlib.util import find_spec
from pathlib import Path
from types import FrameType

LISTS = ("os.listdir", "os.scandir")
STARTS = {  # another program, which can read what it wants
    "subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork",
    "os.forkpty", "os.startfile", "pty.spawn", "_winapi.CreateProcess",
}  # fmt: skip
PROCESSES = ("popen_spawn_posix", "popen_forkserver")  # of multiprocessing, which tells of none


def folder(path: str) -> str:
    """Homebrew's Python has links to its library, so its files have two names."""
    return os.path.realpath(path) + os.sep


STDLIB = tuple({folder(sysconfig.get_path(name)) for name in ("stdlib", "platstdlib")})
INSTALLED = tuple(f"{os.sep}{name}{os.sep}" for name in ("site-packages", "dist-packages"))
TOOLS = tuple(
    folder(str(Path(spec.origin).parent))
    for spec in map(find_spec, ("_pytest", "pluggy", "pytest_duckmut", "xdist", "execnet"))
    if spec and spec.origin
)


class Opened:
    """What this process opened from start() to stop()."""

    now: Opened | None = None  # the one that listens
    hooked = False  # Python cannot take a hook away, so there is one for all

    def __init__(self) -> None:
        self.paths: set[str] = set()  # also the folders that were listed
        self.unclear = False  # whether it may have used files that Python does not tell of
        self.before: set[str] = set()  # the modules that had been imported by then

    def start(self) -> None:
        self.before = {
            file for module in [*sys.modules.values()] if (file := vars_file(module)) is not None
        }
        Opened.now = self
        if not Opened.hooked:
            Opened.hooked = True
            sys.addaudithook(heard)

    def stop(self) -> None:
        if Opened.now is not self:
            return
        Opened.now = None
        self.paths |= {
            file for module in [*sys.modules.values()] if (file := vars_file(module)) is not None
        } - self.before
        if any(f"multiprocessing.{name}" in sys.modules for name in PROCESSES):
            self.unclear = True

    def note(self, event: str, path: object) -> None:
        if event in STARTS:
            self.unclear = self.unclear or by_the_project(sys._getframe(2))
            return
        if event in LISTS:
            path = "." if path is None else path
            if not by_the_project(sys._getframe(2)):
                return
        if isinstance(path, str | bytes | os.PathLike):  # and not the number of an open file
            self.paths.add(os.path.abspath(os.fsdecode(path)))

    def add(self, other: Opened) -> None:
        self.paths |= other.paths
        self.before |= other.before
        self.unclear = self.unclear or other.unclear


def heard(event: str, given: tuple) -> None:
    """For each event of the whole process, so it does as little as it can."""
    if Opened.now and (event == "open" or event in LISTS or event in STARTS or event == CONNECT):
        Opened.now.note(event, given[0] if given else None)


CONNECT = "sqlite3.connect"


def vars_file(module: object) -> str | None:
    file = getattr(module, "__dict__", {}).get("__file__")  # some modules import more if asked
    return file if isinstance(file, str) else None


@cache
def whose(file: str) -> str:
    """Of the file of some code: whether a tool, a library or the project has it."""
    if file.startswith("<frozen importlib._bootstrap"):
        return "tool"  # an import
    if file.startswith("<frozen"):
        return "library"
    real = os.path.realpath(file)
    if real.startswith(TOOLS):
        return "tool"
    library = real.startswith(STDLIB) or any(name in f"{file}\n{real}" for name in INSTALLED)
    return "library" if library else "project"


def by_the_project(frame: FrameType | None) -> bool:
    """Whether the project's code does this, and not pytest or an import."""
    while frame and (found := whose(frame.f_code.co_filename)) == "library":
        frame = frame.f_back
    return bool(frame) and found == "project"
