"""Run each query set's tests against every mutant of its queries.

    uv run python -m layer_a.run tpch            # writes layer_a/results/tpch.*
    uv run python -m layer_a.run tpch --check    # runs again and compares

`<set>.jsonl` has one row per mutant. `<set>.queries.json` has what the rows of
one query share: its SQL, its tables and its tests' fixtures and expected rows.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from functools import cache
from pathlib import Path

from layer_a.nullness import columns_involved
from layer_a.queries import Query, every_mutant, verdict
from pytest_duckmut.mutate import classify
from pytest_duckmut.tree import parse, unparse

# A set is a module whose load() returns its queries. Add one here, unless its tests
# need another program to run them, as those of public_set.py do.
SETS = {"dbt": "layer_a.dbt_set", "tpch": "layer_a.tpch"}
RESULTS = Path(__file__).parent / "results"
WORKERS = 4


def shared_start(a: list[str], b: list[str]) -> int:
    """How many words the two begin with in common."""
    differ = (i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y)
    return next(differ, min(len(a), len(b)))


def changed_text(before: str, after: str) -> str:
    """The words that differ, with a few words around them."""
    old, new = before.split(" "), after.split(" ")
    start = shared_start(old, new)
    end = shared_start(old[start:][::-1], new[start:][::-1])
    lead, tail = old[max(0, start - 6) : start], old[len(old) - end :][:6]
    was, now = " ".join(old[start : len(old) - end]), " ".join(new[start : len(new) - end])
    return " ".join([*lead, f"[-{was}-]", f"{{+{now}+}}", *tail])


def run_query(query: Query) -> list[dict]:
    """One row per mutant. ValueError if a test fails with nothing mutated."""
    tree = parse(query.con, query.sql)
    original = unparse(query.con, tree)
    for sql in (query.sql, original):
        failed = {k: v for k, v in query.judge(sql).items() if v != "passed"}
        if failed:
            raise ValueError(f"{query.set}/{query.name} fails unmutated: {failed}")
    found = every_mutant(query.con, query.sql)
    verdicts = classify(query.con, query.sql, found)
    rows = []
    for m in found:
        result = verdicts[m.name]
        if result == "run":
            result = verdict(query.judge(m.sql))
        row = {
            "set": query.set,
            "query": query.name,
            "tests": [t.name for t in query.tests],
            "mutant": m.name,
            "operator": m.operator,
            "family": m.family,
            "line": m.line,
            "change": m.change,
            "verdict": result,
        }
        if result == "survived":
            row |= {
                "columns": columns_involved(tree, m, query.known),
                "diff": changed_text(original, m.sql),
                "mutant_sql": m.sql,
            }
        rows.append(row)
    return rows


@cache
def load(set_: str) -> dict[str, Query]:
    return {q.name: q for q in importlib.import_module(SETS[set_]).load()}


def run_one(set_: str, name: str) -> list[dict]:
    return run_query(load(set_)[name])


def shared(query: Query) -> dict:
    """What the rows of one query share."""
    tests = [asdict(t) for t in query.tests]
    return {"sql": query.sql, "schema": query.schema, "tests": tests}


def run_set(set_: str) -> tuple[list[dict], dict[str, dict]]:
    queries = load(set_)
    with ProcessPoolExecutor(WORKERS) as pool:
        jobs = [pool.submit(run_one, set_, name) for name in queries]
        rows = [row for job in jobs for row in job.result()]
    return rows, {name: shared(q) for name, q in queries.items()}


def finish(set_: str, rows: list[dict], queries: dict[str, dict], out: Path, check: bool) -> bool:
    """Write the set's two files, or compare with them. False if they differ."""
    counts = Counter(row["verdict"] for row in rows)
    print(f"{set_}: {len(rows)} mutants, {dict(sorted(counts.items()))}")
    paths = (out / f"{set_}.jsonl", out / f"{set_}.queries.json")
    texts = (
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        json.dumps(queries, ensure_ascii=False, indent=1) + "\n",
    )
    if check:
        same = all(p.read_text("utf-8") == t for p, t in zip(paths, texts, strict=True))
        print(f"{set_}: {'the same as' if same else 'DIFFERS FROM'} {out}")
        return same
    out.mkdir(parents=True, exist_ok=True)
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text, "utf-8")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="layer_a.run", description="Judge every mutant.")
    parser.add_argument("sets", nargs="+", choices=SETS)
    parser.add_argument("--out", type=Path, default=RESULTS)
    parser.add_argument("--check", action="store_true", help="compare with --out, write nothing")
    args = parser.parse_args(argv)
    same = [finish(set_, *run_set(set_), args.out, args.check) for set_ in args.sets]
    return int(not all(same))


if __name__ == "__main__":
    sys.exit(main())
