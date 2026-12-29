"""The file of survivors that somebody has read and accepted.

People commit it and write in it. So it has one order, what they wrote stays, and nothing
is removed from it.
"""

from __future__ import annotations

import errno
import json
import os
import shutil
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from pytest_duckmut.record import Recorded, Recorder

FILE = "duckmut-accepted.json"
KEY = "accepted"


class Accepted:
    def __init__(self, root: Path) -> None:
        self.path = root / FILE
        self.content: dict[str, Any] = {KEY: []}
        self.read()

    @property
    def entries(self) -> list[dict[str, Any]]:
        return self.content[KEY]

    def reason(self, recorded: Recorded, name: str) -> str | None:
        """None if this change is not accepted. Two views with the same text have changes of the
        same name, so an entry says which it is of; one without that is of each."""
        for entry in self.entries:
            if entry["name"] == name and is_of(entry, recorded):
                return entry.get("reason", "")
        return None

    def read(self) -> None:
        """A pytest.UsageError if there is a file that is not as it should be."""
        try:
            text = self.path.read_text("utf-8-sig")
        except FileNotFoundError:
            return
        except (OSError, UnicodeDecodeError) as error:
            raise pytest.UsageError(f"{self.path} cannot be read: {error}") from None
        try:
            content = json.loads(text)
        except (ValueError, RecursionError) as error:
            raise pytest.UsageError(f"{self.path} is not valid JSON: {error}") from None
        entries = content.get(KEY) if isinstance(content, dict) else None
        if not isinstance(entries, list):
            raise pytest.UsageError(f'{self.path} should be an object with a list "{KEY}"')
        for number, entry in enumerate(entries, 1):
            for key, default in (("name", None), ("reason", "")):
                if not isinstance(entry, dict) or not isinstance(entry.get(key, default), str):
                    raise pytest.UsageError(
                        f'{self.path}: entry {number} of "{KEY}" needs a "{key}" that is a text'
                    )
            if not isinstance(entry.get("view"), str | None):
                raise pytest.UsageError(
                    f'{self.path}: "view" of entry {number} of "{KEY}" should be a name or null'
                )
        self.content = content

    def unknown(self, recorder: Recorder) -> list[dict[str, Any]]:
        """The entries that fit no change now, unless their kind is one that is off in this run."""
        known: dict[str, list[Recorded]] = {}
        for recorded in recorder.recorded.values():
            for name in recorded.mutants:
                known.setdefault(name, []).append(recorded)
        return [
            entry
            for entry in self.entries
            if not any(is_of(entry, recorded) for recorded in known.get(entry["name"], ()))
            and entry.get("operator") not in recorder.off
        ]

    def says(self, new: int) -> str:
        """After `add`."""
        if not new:
            return f"No change was added to {FILE}: none survived that is not there yet."
        return f"Added to {FILE}: {new}. Write there why each can stay, and commit the file."

    def add(self, recorder: Recorder, survivors: Iterable[tuple[Recorded, str]]) -> int:
        """Write these to the file as well. How many are new."""
        self.read()  # again, because somebody may have changed it while the tests ran
        new = 0
        without = recorder.passing.without  # the path of a temporary folder has a user's name
        for recorded, name in survivors:
            if self.reason(recorded, name) is not None:
                continue
            mutant = recorded.mutants[name]
            entry = {"name": name, "operator": mutant.operator, "change": without(mutant.change)}
            entry["view"] = recorded.view
            entry["query"] = replace(recorded, sql=without(recorded.sql)).title
            if recorded.file:
                entry["file"] = recorded.file
            self.entries.append(entry | {"reason": ""})
            new += 1
        if new:
            self.entries.sort(
                key=lambda e: [str(e.get(k, "")) for k in ("file", "query", "change", "name")]
            )
            text = json.dumps(self.content, indent=2, ensure_ascii=False)
            try:
                write(self.path, (text + "\n").encode("utf-8"))
            except UnicodeEncodeError as error:
                raise pytest.UsageError(f"{self.path} cannot have this text: {error}") from None
        return new


def is_of(entry: dict[str, Any], recorded: Recorded) -> bool:
    return "view" not in entry or entry["view"] == recorded.view


def write(path: Path, content: bytes) -> None:
    """In place of the file, once all of it is on the disk: people wrote the reasons in it."""
    path = Path(os.path.realpath(path))  # a link stays one
    if path.exists() and not os.access(path, os.W_OK):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(path))
    beside = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        with beside.open("xb") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        if path.exists():
            shutil.copymode(path, beside)
        os.replace(beside, path)
    finally:
        beside.unlink(missing_ok=True)
