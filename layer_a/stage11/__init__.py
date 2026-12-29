"""Stage 11's sample: 75 survivors of three later operators, with their labels."""

import json
import re
from functools import cache
from pathlib import Path

import duckdb

FOLDER = Path(__file__).parent
# One view measures a distance with the `spatial` extension, which needs a download. A flat
# distance does as well here: no label is about it.
FLAT = """
CREATE MACRO st_point(x, y) AS [x, y];
CREATE MACRO st_distance_sphere(a, b) AS 111000 * sqrt((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2);
"""


@cache
def changes() -> dict[str, dict]:
    return {m["id"]: m for m in json.loads((FOLDER / "sample.json").read_text("utf-8"))}


@cache
def schema(project: str) -> str:
    name = {"sydney-bus-reliability": "sydney"}.get(project, project)
    text = (FOLDER / f"schema-{name}.sql").read_text("utf-8")
    spatial = r"^(?:LOAD spatial|SET geometry_always_xy = false);\n"
    without, found = re.subn(spatial, "", text, flags=re.M)
    return FLAT * bool(found) + without


@cache
def database(project: str) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET threads = 1")
    con.execute(schema(project))
    return con


def differs(label: dict) -> bool:
    """Whether the label's example data tells the changed query from the original."""
    change, found = changes()[label["id"]], []
    con = database(change["project"])
    con.begin()  # the views take long to make, so only the rows go away again
    try:
        con.execute(label["witness"])
        for sql in (change["original"], change["mutant"]):
            given = {str(i): value for i, value in enumerate(label["params"] or [], 1)}
            wanted = con.extract_statements(sql)[0].named_parameters
            rows = con.execute(sql, {k: v for k, v in given.items() if k in wanted}).fetchall()
            # The order of the rows says something only where a query of its own was turned.
            ordered = change["operator"] == "order_reverse" and not change["view"]
            found.append(rows if ordered else sorted(map(repr, rows)))
    finally:
        con.rollback()
    return found[0] != found[1]
