"""Stage 4's sample: 50 survivors from the public project wowperf, with their labels."""

import json
from functools import cache
from pathlib import Path

import duckdb

FOLDER = Path(__file__).parent


@cache
def changes() -> dict[str, dict]:
    return {m["id"]: m for m in json.loads((FOLDER / "sample.json").read_text("utf-8"))}


def differs(label: dict) -> bool:
    """Whether the label's example data tells the changed query from the original."""
    change, found = changes()[label["id"]], []
    with duckdb.connect() as con:
        con.execute("SET threads = 1")
        con.execute((FOLDER / "schema.sql").read_text("utf-8"))
        con.execute(label["witness"])
        for sql in (change["original"], change["mutant"]):
            given = {str(i): value for i, value in enumerate(label["params"] or [], 1)}
            wanted = con.extract_statements(sql)[0].named_parameters
            rows = con.execute(sql, {k: v for k, v in given.items() if k in wanted}).fetchall()
            found.append(rows if change["operator"] == "order_drop" else sorted(map(repr, rows)))
    return found[0] != found[1]
