"""What the user reads after a run, and the same as JSON."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from typing import Any

from pytest_duckmut.judge import (
    EQUIVALENT,
    ERROR,
    INVALID,
    KILLED,
    NOT_JUDGED,
    NOTICED,
    SURVIVED,
    TIMEOUT,
    Judge,
)
from pytest_duckmut.record import Recorded

SHOWN_TESTS = 5
MEANINGS = {
    KILLED: "a test failed",
    ERROR: "a test failed because DuckDB raised an error",
    TIMEOUT: "a test ran for too long, or out of memory",
    SURVIVED: "every test passed",
}


class Report:
    def __init__(self, judge: Judge) -> None:
        self.judge = judge
        self.outcomes = [
            (recorded, name, judge.verdict(recorded, name))
            for recorded, names in judge.chosen
            for name in names
        ]
        self.counts = Counter(outcome.verdict for *_, outcome in self.outcomes)

    @property
    def score(self) -> float | None:
        """The percentage of the judged changes that a test noticed."""
        noticed = sum(self.counts[verdict] for verdict in NOTICED)
        judged = noticed + self.counts[SURVIVED]
        return 100 * noticed / judged if judged else None

    def lines(self, verbose: bool) -> Iterator[str]:
        judge, counts = self.judge, self.counts
        for text in judge.unmatched:
            yield f"--duckmut-only: no recorded view, mutant or query matches {text!r}"
        failed = judge.session.testsfailed
        if failed:
            yield f"THE SUITE FAILS WITH NOTHING CHANGED: {failed} failed, as shown above. The changes"
            yield "were judged only by the tests that pass."
        yield "Each query and view was changed in one place at a time, and the tests that read it"
        yield "were run again. A change that survived is one that no test noticed: give a test"
        yield "rows for which the change matters, or let it check more of the result."
        for recorded, names in judge.chosen:
            survivors = [n for n in names if judge.verdict(recorded, n).verdict == SURVIVED]
            if survivors:
                yield ""
                yield from self.survivors(recorded, survivors, verbose)
        yield ""
        if self.score is None:
            yield "Score: none, because no change was judged"
        else:
            noticed = sum(counts[verdict] for verdict in NOTICED)
            yield (
                f"Score: {self.score:.1f}%, {noticed} of {noticed + counts[SURVIVED]}"
                " changes were noticed"
            )
        for verdict, meaning in MEANINGS.items():
            yield f"  {counts[verdict]:>4}  {verdict:<11}  {meaning}"
        yield (
            f"Dropped before the tests: {counts[INVALID]} that DuckDB refuses,"
            f" {counts[EQUIVALENT]} that it runs just as it runs the original"
        )
        yield from self.not_judged()
        if judge.left_out:
            yield "Tests left out, whose verdict could not be used:"
            for test, reason in judge.left_out.items():
                yield f"  {test}: {reason}"
        yield from judge.recorder.reasons()

    def survivors(self, recorded: Recorded, names: list[str], verbose: bool) -> Iterator[str]:
        yield f"{recorded.title}: {len(names)} survived"
        for name in names:
            mutant = recorded.mutants[name]
            line = recorded.lines.get(name)
            where = f"line {line}" if line else "line unknown"
            if line and recorded.file:
                where = f"{recorded.file}:{line}"
            yield f"  {where}: {mutant.change}  [{name}]"
            if verbose:
                yield f"    {mutant.sql}"
        out = [test for test in recorded.tests if test in self.judge.left_out]
        tests = [test for test in recorded.tests if test not in out]
        shown = tests if verbose else tests[:SHOWN_TESTS]
        yield "  Tests that read it and passed:"
        yield from (f"    {test}" for test in shown)
        if len(tests) > len(shown):
            yield f"    and {len(tests) - len(shown)} more, shown with -v"
        if out:
            yield f"  {len(out)} more read it but were left out, and might have noticed."

    def not_judged(self) -> Iterator[str]:
        """By query or view and reason, with the tests that are the cause."""
        if not self.counts[NOT_JUDGED]:
            return
        yield (
            f"Not judged, and not in the score: {self.counts[NOT_JUDGED]}, by query or view and"
            " reason, with the tests that are the cause"
        )
        for recorded, names in self.judge.chosen:
            outcomes = [self.judge.verdict(recorded, name) for name in names]
            reasons = Counter(o.reason for o in outcomes if o.verdict == NOT_JUDGED)
            for reason, count in reasons.items():
                yield f"  {count:>4}  {recorded.title}: {reason}"
            if reasons:
                for test, reason in self.judge.unsure.get(id(recorded), {}).items():
                    yield f"        {test}" + ("" if reason in reasons else f": {reason}")

    def as_json(self) -> dict[str, Any]:
        """What was recorded, with a verdict for each mutant that was chosen."""
        found = self.judge.recorder.as_json()
        verdicts = {(id(r), name): outcome for r, name, outcome in self.outcomes}
        recorded = self.judge.recorder.recorded.values()
        for r, entry in zip(recorded, found["recorded"], strict=True):
            for mutant in entry["mutants"]:
                outcome = verdicts.get((id(r), mutant["name"]))
                if outcome:
                    mutant["verdict"] = outcome.verdict
                    if outcome.reason:
                        mutant["reason"] = outcome.reason
                    if outcome.verdict == SURVIVED:
                        mutant["sql"] = r.mutants[mutant["name"]].sql
            entry["not_used"] = self.judge.unsure.get(id(r), {})
        return found | {
            "score": self.score,
            "counts": dict(self.counts),
            "left_out": self.judge.left_out,
        }
