"""Which queries, views and changes a run judges."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from pytest_duckmut.record import Recorded, Recorder

if TYPE_CHECKING:
    from pytest_duckmut.accepted import Accepted
    from pytest_duckmut.since import Since


@dataclass
class Choice:
    chosen: list[tuple[Recorded, list[str]]]  # each with the names of its mutants
    unmatched: list[str] = field(default_factory=list)  # what --duckmut-only did not find
    # Those that are not run, each with the reason that a person gave.
    accepted: list[tuple[Recorded, str, str]] = field(default_factory=list)
    out_of_date: list[dict] = field(default_factory=list)  # entries of the file that fit nothing
    in_tests: int = 0  # queries left out because they are written only in the tests
    since: str | None = None  # the REF of --duckmut-since
    changed: bool = True  # whether git shows any change
    before: int = 0  # the queries and views before --duckmut-since
    after: int = 0
    doubtful: int = 0  # those of `after` that perhaps did not change
    lost_tests: bool = False  # whether git shows that a test file was deleted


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


def only_these(recorder: Recorder, only: Collection[str]) -> Choice:
    """What --duckmut-only asks for, or everything."""
    entries = list(recorder.recorded.values())
    chosen: dict[int, set[str]] = {i: set() for i in range(len(entries))}
    unmatched = []
    for text in only:
        for matches in (named, contains):
            found = [matches(r, " ".join(text.lower().split())) for r in entries]
            if any(names is not None for names in found):
                break
        else:
            unmatched.append(text)
        for i, names in enumerate(found):
            chosen[i].update(names or ())
    both = [
        (r, [m for m in r.mutants if not only or m in chosen[i]]) for i, r in enumerate(entries)
    ]
    return Choice([(r, names) for r, names in both if names], unmatched)


def choose(
    recorder: Recorder,
    only: Collection[str],
    since: Since | None,
    accepted: Accepted | None,
    whole: bool,
    test_queries: bool,
) -> Choice:
    """`whole` is whether every test of the project was asked to run, `test_queries` whether to
    judge the queries that are written only in the tests. What `only` names is judged anyway."""
    choice = only_these(recorder, only)
    if not (test_queries or only):
        everything = choice.chosen
        choice.chosen = [(r, names) for r, names in everything if not r.in_tests]
        choice.in_tests = len(everything) - len(choice.chosen)
    if since:
        why = since.judge_these(recorder, [r for r, _ in choice.chosen])
        choice.since, choice.changed = since.ref, bool(since.changed)
        choice.before, choice.after = len(choice.chosen), len(why)
        choice.doubtful, choice.lost_tests = sum(why.values()), since.lost_tests
        choice.chosen = [(r, names) for r, names in choice.chosen if id(r) in why]
    if accepted:
        found = [
            (r, name, accepted.reason(r, name)) for r, names in choice.chosen for name in names
        ]
        choice.accepted = [each for each in found if each[2] is not None]
        known = {(id(r), name) for r, name, _ in choice.accepted}
        left = [(r, [n for n in names if (id(r), n) not in known]) for r, names in choice.chosen]
        choice.chosen = [(r, names) for r, names in left if names]
        if whole and not (only or since or recorder.lost):
            choice.out_of_date = accepted.unknown(recorder)
    return choice
