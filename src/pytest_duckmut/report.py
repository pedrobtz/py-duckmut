"""What the user reads after a run, and the same as JSON."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from typing import Any

from pytest_duckmut.accepted import FILE
from pytest_duckmut.judge import (
    ACCEPTED,
    EQUIVALENT,
    ERROR,
    INVALID,
    KILLED,
    NOT_JUDGED,
    NOTICED,
    SURVIVED,
    TIMEOUT,
    Judge,
    Outcome,
)
from pytest_duckmut.record import IN_WRITE, NOT_SELECT, OUTSIDE, Recorded

SHOWN_TESTS = 5
MEANINGS = {
    KILLED: "a test failed",
    ERROR: "a test failed because DuckDB raised an error",
    TIMEOUT: "a test ran for too long, or out of memory",
    SURVIVED: "every test passed",
}
UNCHECKED = (
    "duckmut does not check a SELECT in a statement that writes, such as CREATE TABLE ... AS or",
    "INSERT. It can check the same SELECT in a view that a test reads, or if a test runs it alone.",
)


class Report:
    def __init__(self, judge: Judge) -> None:
        self.judge = judge
        self.outcomes = [
            (recorded, name, judge.verdict(recorded, name))
            for recorded, names in judge.chosen
            for name in names
        ]
        self.outcomes += [(r, n, Outcome(ACCEPTED, why)) for r, n, why in judge.choice.accepted]
        self.counts = Counter(outcome.verdict for *_, outcome in self.outcomes)

    @property
    def score(self) -> float | None:
        """The percentage of the judged changes that a test noticed."""
        noticed = sum(self.counts[verdict] for verdict in NOTICED)
        judged = noticed + self.counts[SURVIVED]
        return 100 * noticed / judged if judged else None

    @property
    def survived(self) -> list[tuple[Recorded, str]]:
        return [(r, name) for r, name, outcome in self.outcomes if outcome.verdict == SURVIVED]

    @property
    def nothing_to_do(self) -> bool:
        """Whether there is no score only because of what the user has set aside."""
        choice, recorder = self.judge.choice, self.judge.recorder
        # What is left out because it is written in the tests, the user did not set aside.
        others = recorder.recorded and (choice.before or not choice.in_tests)
        none_changed = choice.since and (others or not choice.changed)
        return bool(
            self.score is None
            and (choice.accepted or none_changed)
            and not (choice.unmatched or recorder.lost or self.counts[NOT_JUDGED])
        )

    def lines(self, verbose: bool) -> Iterator[str]:
        judge, counts = self.judge, self.counts
        for text in judge.choice.unmatched:
            yield f"--duckmut-only: no view, change or query matches {text!r}. It takes the name"
            yield "of a view, the code of a change or a part of a query's text, but not the name of a file."
        if not judge.chosen:
            yield from self.nothing()
            yield from self.set_aside()
            yield from judge.recorder.reasons()
            return
        failed = judge.session.testsfailed
        if failed:
            yield f"THE SUITE FAILS WITH NOTHING CHANGED: {failed} failed, as shown above. The changes"
            yield "were judged only by the tests that pass."
        if self.score is None:
            yield "Queries or views can be changed here, but no change could be judged. So this run"
            yield "does not say how good the tests are. What became of the changes is below."
        else:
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
        yield from self.set_aside()
        yield from self.not_judged()
        if judge.left_out:
            yield "Tests left out, whose verdict could not be used:"
            for test, reason in judge.left_out.items():
                yield f"  {test}: {reason}"
        yield from judge.recorder.reasons()

    def nothing(self) -> Iterator[str]:
        """Why there was no change to judge, and what to do."""
        judge, recorder, choice = self.judge, self.judge.recorder, self.judge.choice
        reasons = {reason for reason, _ in recorder.not_mutated}
        if choice.accepted:
            yield f"Nothing was judged, because every change that could be is accepted in {FILE}."
        elif choice.since and not choice.changed:
            yield f"Nothing was judged, because git shows no change since {choice.since}."
        elif choice.before:
            yield "Nothing was judged, because no query or view that the tests read has changed since"
            yield f"{choice.since}."
        elif choice.in_tests and not recorder.lost:
            yield "Nothing was judged, because each query that duckmut can change here is written in the"
            yield "tests. Let a test run a query or read a view of your project. Or use"
            yield "--duckmut-test-queries, which judges the queries of the tests too."
            if IN_WRITE in reasons:
                yield from UNCHECKED
        elif not choice.in_tests and any(r.mutants for r in recorder.recorded.values()):
            yield "Nothing was changed, because --duckmut-only leaves nothing to change."
        elif recorder.lost:
            yield "Nothing was changed, because a worker died before it said what its tests ran."
            yield "Find out why it died, or run without -n."
        elif not judge.passed:
            yield "Nothing was changed, because no test ran. Check which tests pytest was told to run."
        elif recorder.recorded:
            yield "Nothing was changed, because the queries in the tests have nothing that duckmut"
            yield "changes, such as a join, a condition or a sum."
            if reasons:
                yield "Others were left out, for the reasons below. Run the query that you want to check in"
                yield "a test or a fixture."
            if IN_WRITE in reasons:
                yield from UNCHECKED
        elif not reasons:
            yield "Nothing was changed, because the tests ran no query with Python's duckdb. duckmut"
            yield "does not see the queries of another process: run them in the test itself."
        elif reasons == {OUTSIDE}:
            yield "Nothing was changed, because all queries ran outside the tests and their fixtures, such"
            yield "as on import. Run the query that you want to check in a test or a fixture."
        elif IN_WRITE in reasons and reasons <= {IN_WRITE, NOT_SELECT}:
            yield "Nothing was changed, because every SELECT that ran is in a statement that writes."
            yield from UNCHECKED
        else:
            yield "Nothing was changed, because no test ran a SELECT that duckmut can change. The"
            yield "reasons are below. Run the query that you want to check in a test or a fixture."

    def set_aside(self) -> Iterator[str]:
        """What was not judged because the user said so."""
        choice = self.judge.choice
        if choice.in_tests:
            yield (
                f"Queries left out because they are written in the tests: {choice.in_tests}"
                " (--duckmut-test-queries judges them too)"
            )
        if self.counts[ACCEPTED]:
            yield f"Accepted in {FILE}, so not run and not in the score: {self.counts[ACCEPTED]}"
        if choice.after:
            yield (
                f"Only what changed since {choice.since} was judged: {choice.after} of"
                f" {choice.before} queries and views"
            )
            if choice.doubtful:
                why = "duckmut does not know where their text is written"
                if choice.lost_tests:
                    why = "a test file was deleted, and duckmut does not know what its tests read"
                yield f"  {choice.doubtful} of these may be the same as before: {why}"
        if choice.out_of_date:
            yield f"Out of date in {FILE}, because no change has this name any more:"
            for entry in choice.out_of_date:
                what = f"{entry.get('change', '')} in {entry.get('query', '')}"
                yield f"  [{entry['name']}] {what}"
            yield "  Their queries have changed or are gone. Delete these entries from the file."
            if missed := sum(not passed for passed in self.judge.passed.values()):
                yield f"  But {missed} tests were skipped or failed. Keep an entry that belongs to one of them."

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
            "out_of_date": [entry["name"] for entry in self.judge.choice.out_of_date],
        }
