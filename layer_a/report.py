"""Count the results of layer_a.run, and draw the survivors to read.

    uv run python -m layer_a.report --seed 20261229

Uses every set in layer_a/results. Writes report.md there, and a sample-*.md
for each set.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from layer_a.run import RESULTS

VERDICTS = {
    "invalid": "invalid",
    "equivalent": "trivially equivalent",
    "killed": "killed",
    "error": "killed by error only",
    "timeout": "timed out",
    "survived": "survived",
}
SAMPLE_SIZE = 50
ABOUT = """\
- **invalid**: the mutant does not bind, so no test ran.
- **trivially equivalent**: its optimised plan is the original's, so no test ran.
- **killed**: at least one test failed on the rows it got.
- **killed by error only**: no test failed on rows, but the query raised an error.
- **timed out**: neither of these, but the query hit the time or memory limit.
- **survived**: every test passed.
"""


def table(rows: list[dict], *keys: str) -> str:
    """Counts of each verdict for each value of `keys`."""
    groups: dict[tuple, Counter] = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in keys), Counter())[row["verdict"]] += 1
    head = [*keys, "total", *VERDICTS.values()]
    lines = [head, ["---"] * len(keys) + ["---:"] * (len(VERDICTS) + 1)]
    counted = sorted(groups.items())
    if len(counted) > 1:
        counted.append((("**all**", *[""] * (len(keys) - 1)), sum(groups.values(), Counter())))
    for key, counts in counted:
        lines.append([*key, str(counts.total()), *(str(counts[v]) for v in VERDICTS)])
    return "\n".join(f"| {' | '.join(line)} |" for line in lines) + "\n"


def draw(rows: list[dict], seed: int, size: int = SAMPLE_SIZE) -> list[dict]:
    """Survivors, spread evenly over sets, then over queries and operators.

    Each pick comes from the set with the fewest so far, and in it is the first,
    in a shuffled order, whose query and operator have been picked least.
    """
    left = sorted((r for r in rows if r["verdict"] == "survived"), key=lambda r: r["mutant"])
    random.Random(seed).shuffle(left)
    picked: list[dict] = []
    while left and len(picked) < size:
        sets, queries, operators = (
            Counter(r[k] for r in picked) for k in ("set", "at", "operator")
        )
        best = min(
            left, key=lambda r: (sets[r["set"]], queries[r["at"]] + operators[r["operator"]])
        )
        left.remove(best)
        picked.append(best)
    return sorted(picked, key=lambda r: (r["set"], r["query"], r["line"], r["mutant"]))


def code(text: str, language: str = "sql") -> str:
    return f"```{language}\n{text.rstrip()}\n```\n"


def folded(text: str) -> str:
    """`text`, closed until it is clicked if it is long."""
    lines = text.count("\n")
    if lines < 50:
        return text
    return f"<details><summary>{lines} lines</summary>\n\n{text}\n</details>\n"


def numbered(sql: str) -> str:
    return "\n".join(f"{n:>4}  {line}" for n, line in enumerate(sql.splitlines(), 1))


def broken_up(sql: str) -> str:
    """DuckDB writes a query on one line. Start a new one at each clause."""
    words = "FROM|WHERE|GROUP BY|HAVING|QUALIFY|ORDER BY|LIMIT|UNION|(?:INNER|LEFT|RIGHT|FULL) JOIN"
    return re.sub(rf" (?=(?:{words})\b)", "\n", sql)


def survivor(row: dict, query: dict) -> str:
    parts = [
        f"## {row['mutant']}\n",
        f"Set `{row['set']}`, query `{row['query']}`, line {row['line']}: "
        f"{row['operator']}, `{row['change']}`\n",
        "The change, in the query as DuckDB prints it:\n",
        code(row["diff"], "text"),
        "Columns in the changed part, and whether they are known to be `NOT NULL`:\n",
        "\n".join(f"- {c}" for c in row["columns"] or ["none"]) + "\n",
        "Original query:\n",
        code(numbered(query["sql"]), "text"),
        "Mutant, as DuckDB prints it:\n",
        code(broken_up(row["mutant_sql"])),
        "Tables:\n",
        code(query["schema"]),
    ]
    for test in query["tests"]:
        if not test["fixtures"]:  # they are with the tables
            parts += [f"Test `{test['name']}`:\n", code(test["expected"], "python")]
            continue
        parts += [f"Test `{test['name']}`, fixtures:\n", code(test["fixtures"])]
        parts += ["Expected:\n", folded(code(test["expected"], "text"))]
    return "\n".join(parts)


def report(rows: list[dict], sample: list[dict], seed: int, notes: str) -> str:
    survivors = [r for r in rows if r["verdict"] == "survived"]
    drawn = Counter(r["set"] for r in sample)
    parts = [
        "# Stage 0: what the mutants did\n",
        "Written by `layer_a/report.py`. Counts only: whether a survivor is a real hole "
        "is not judged here.\n",
        notes,
        "## Verdicts\n",
        ABOUT,
        "## By set\n",
        table(rows, "set"),
        "## By operator\n",
        table(rows, "family", "operator"),
    ]
    for set_ in sorted({r["set"] for r in rows}):
        mine = [r for r in rows if r["set"] == set_]
        parts += [f"## `{set_}` by operator\n", table(mine, "operator")]
        parts += [f"## `{set_}` by query\n", table(mine, "query")]
    parts += [
        "## The sample\n",
        f"The `sample-*.md` files hold {len(sample)} of the {len(survivors)} survivors, drawn with seed "
        f"{seed}: {', '.join(f'{n} from `{s}`' for s, n in sorted(drawn.items()))}. It is spread "
        "evenly over the sets, and in each over queries and operators, so a share counted in it "
        "is not the share among all survivors.\n",
    ]
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="layer_a.report", description="Count and sample.")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    rows, queries = [], {}
    for path in sorted(args.results.glob("*.jsonl")):
        rows += [json.loads(line) for line in path.read_text("utf-8").splitlines()]
        queries[path.stem] = json.loads(path.with_suffix(".queries.json").read_text("utf-8"))
    for row in rows:
        row["at"] = f"{row['set']}/{row['query']}"
    sample = draw(rows, args.seed)
    notes = args.results / "notes.md"
    text = report(rows, sample, args.seed, notes.read_text("utf-8") if notes.exists() else "")
    (args.results / "report.md").write_text(text, "utf-8")
    for set_ in queries:  # one file each: GitHub does not render Markdown over 512 KB
        mine = [row for row in sample if row["set"] == set_]
        head = f"# {len(mine)} survivors from `{set_}`, seed {args.seed}\n"
        body = [survivor(row, queries[set_][row["query"]]) for row in mine]
        (args.results / f"sample-{set_}.md").write_text("\n".join([head, *body]), "utf-8")
    print(f"{len(rows)} mutants, {len(sample)} survivors drawn, in {args.results}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
