import duckdb
import pytest

SCHEMA = """
CREATE TABLE a (x INTEGER, y INTEGER);
INSERT INTO a VALUES (1, 10), (2, 20), (2, 20), (3, NULL);
CREATE TABLE b (x INTEGER, z VARCHAR);
INSERT INTO b VALUES (2, 'two'), (4, 'four');
"""

# One query per construct the mutator must carry through DuckDB's JSON unharmed.
CORPUS = [
    "SELECT * FROM a",
    "SELECT DISTINCT x AS n FROM a WHERE y IS NOT NULL ORDER BY n DESC LIMIT 2",
    "SELECT DISTINCT ON (x) x, y FROM a ORDER BY x, y",
    "SELECT a.x, z FROM a LEFT JOIN b ON a.x = b.x AND b.x > 1 WHERE a.x BETWEEN 1 AND 2",
    "SELECT * FROM a NATURAL JOIN b",
    "SELECT * FROM a JOIN b USING (x)",
    "SELECT * FROM a ASOF JOIN b ON a.x >= b.x",
    "SELECT * FROM a, b WHERE a.x = b.x OR a.x + 1 < b.x",
    "SELECT x FROM a UNION ALL SELECT x FROM b UNION ALL SELECT 9",
    "SELECT x FROM a UNION SELECT x FROM b EXCEPT SELECT 1 ORDER BY x",
    "SELECT x, sum(y), count(DISTINCT y), count(*) FROM a GROUP BY x HAVING count(*) > 1",
    "SELECT x, y, count(*) FROM a GROUP BY ROLLUP (x, y)",
    "SELECT x, max(y) FILTER (WHERE y > 10) FROM a GROUP BY ALL ORDER BY ALL",
    "WITH t AS (SELECT x, coalesce(y, 0) AS y FROM a) SELECT t.x - 1, t.y FROM t",
    "SELECT x FROM a WHERE x IN (SELECT x FROM b) AND NOT EXISTS (SELECT 1 FROM b WHERE b.x = y)",
    "SELECT x FROM (SELECT x FROM a WHERE x <> 1) s WHERE x > (SELECT min(x) FROM a)",
    "SELECT z FROM b WHERE z LIKE '%o%' AND z NOT LIKE 'x%' OR z ILIKE 'T%'",
    "SELECT x, rank() OVER (PARTITION BY y ORDER BY x) FROM a QUALIFY row_number() OVER () > 1",
    "SELECT sum(x) OVER w, lag(x, 2) OVER w AS l FROM a WINDOW w AS (PARTITION BY x, y ORDER BY y)",
    "SELECT max(y) OVER (ORDER BY x ROWS BETWEEN 1 PRECEDING AND 2 FOLLOWING) FROM a LIMIT 3",
    "SELECT a.x + 1 FROM a ASOF LEFT JOIN b ON a.y * 0 = b.x * 0 AND a.x >= b.x",
    "SELECT CASE WHEN x > 1 AND y > 1 THEN 'é' ELSE NULL END, x::VARCHAR, -x FROM a",
    "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r WHERE n < 4) SELECT n FROM r",
]


@pytest.fixture
def con():
    if int(duckdb.__version__.split(".")[0]) < 2:
        pytest.skip("Layer A reads DuckDB 2.x's tree; Python 3.10 only gets DuckDB 1.x")
    with duckdb.connect() as con:
        con.execute(SCHEMA)
        yield con
