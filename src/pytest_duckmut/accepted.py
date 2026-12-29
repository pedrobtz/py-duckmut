"""The file of survivors that somebody has read and accepted.

People commit it and write in it. So it has one order, what they wrote stays, and nothing
is removed from it.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from pytest_duckmut.mutate import OFF_BY_DEFAULT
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

    @property
    def reasons(self) -> dict[str, str]:
        return {entry["name"]: entry.get("reason", "") for entry in self.entries}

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
        self.content = content

    def unknown(self, recorder: Recorder) -> list[dict[str, Any]]:
        """The entries that fit no change now, unless their kind is one that is off."""
        known = {name for r in recorder.recorded.values() for name in r.mutants}
        return [
            entry
            for entry in self.entries
            if entry["name"] not in known and entry.get("operator") not in OFF_BY_DEFAULT
        ]

    def says(self, new: int) -> str:
        """After `add`."""
        if not new:
            return f"No change was added to {FILE}: none survived that is not there yet."
        return f"Added to {FILE}: {new}. Write there why each can stay, and commit the file."

    def add(self, recorder: Recorder, survivors: Iterable[tuple[Recorded, str]]) -> int:
        """Write these to the file as well. How many are new."""
        self.read()  # again, because somebody may have changed it while the tests ran
        known, new = set(self.reasons), 0
        without = recorder.passing.without  # the path of a temporary folder has a user's name
        for recorded, name in survivors:
            if name in known:
                continue
            mutant = recorded.mutants[name]
            entry = {"name": name, "operator": mutant.operator, "change": without(mutant.change)}
            entry["query"] = replace(recorded, sql=without(recorded.sql)).title
            if recorded.file:
                entry["file"] = recorded.file
            self.entries.append(entry | {"reason": ""})
            known.add(name)
            new += 1
        if new:
            self.entries.sort(
                key=lambda e: [str(e.get(k, "")) for k in ("file", "query", "change", "name")]
            )
            text = json.dumps(self.content, indent=2, ensure_ascii=False)
            self.path.write_text(text + "\n", encoding="utf-8", newline="\n")
        return new
