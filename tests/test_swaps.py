"""Another column, another text and another direction: which one, and when it cannot matter."""

import random
from collections import Counter
from functools import partial

import duckdb
import pytest

from pytest_duckmut.mutate import NAMES, mutants

swapped = partial(mutants, off={*NAMES} - {"column_swap"})
rejoined = partial(mutants, off={*NAMES} - {"join_swap"})
retexted = partial(mutants, off={*NAMES} - {"text"})
turned = partial(mutants, off={*NAMES} - {"order_reverse", "query_order_reverse"})

TABLES = """
CREATE TABLE trip (
    trip_id INTEGER PRIMARY KEY, stop_id INTEGER NOT NULL, Trip_Day DATE, start_s INTEGER,
    trip_start_s INTEGER, status VARCHAR NOT NULL, final_status VARCHAR, note VARCHAR NOT NULL,
    note_2 VARCHAR NOT NULL
);
CREATE TABLE stop (stop_id INTEGER, trip_id INTEGER, zone INTEGER, name VARCHAR);
CREATE VIEW late AS SELECT trip_id AS id, stop_id, status FROM trip WHERE start_s > 9;
"""


@pytest.fixture
def con():
    with duckdb.connect(config={"threads": 1}) as con:
        con.execute(TABLES)
        yield con


def changes(found):
    return [m.change for m in found]


# --- which column -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        # The most words in common, then the most similar spelling.
        ("SELECT max(start_s) FROM trip", ["start_s -> trip_start_s"]),
        ("SELECT max(status) FROM trip", ["status -> final_status"]),
        ("SELECT max(zone) FROM stop", ["zone -> stop_id"]),
        # Two for each side of an `=` in a join, and one for any other condition of it.
        (
            "SELECT count(*) FROM trip t JOIN stop s ON t.trip_id = s.trip_id",
            [
                "t.trip_id -> t.stop_id",
                "t.trip_id -> t.trip_start_s",
                "s.trip_id -> s.stop_id",
                "s.trip_id -> s.zone",
            ],
        ),
        (
            "SELECT count(*) FROM trip t JOIN stop s ON t.trip_id < s.trip_id AND s.zone = 1",
            ["t.trip_id -> t.stop_id", "s.trip_id -> s.stop_id", "s.zone -> s.stop_id"],
        ),
        # Not the column that it is compared or counted with already.
        ("SELECT count(*) FROM late WHERE id < stop_id", []),
        # A name that two tables have gets its table.
        (
            "SELECT count(*) FROM stop s, trip WHERE start_s = 1 AND zone = 2",
            ["start_s -> trip_start_s", "zone -> s.stop_id"],
        ),
        # A view, a subquery and a CTE, by the types that are plain from the query.
        ("SELECT max(id) FROM late", ["id -> stop_id"]),
        (
            "SELECT max(n) FROM (SELECT count(*) AS n, 1::BIGINT AS m, 2 AS i FROM trip)",
            ["n -> m"],
        ),
        (
            "WITH c(a, b) AS (SELECT upper('x') p, coalesce(NULL, 'y') q) SELECT max(b) FROM c",
            ["b -> a"],
        ),
        ("WITH c AS (SELECT * FROM late) SELECT max(c.id) FROM c", ["c.id -> c.stop_id"]),
        # A key and what repeats it change to another key, or not at all.
        (
            "SELECT trip_id, stop_id FROM trip GROUP BY trip_id, stop_id",
            ["trip_id -> stop_id", "stop_id -> trip_id"],
        ),
        ("SELECT start_s, max(status) FROM trip GROUP BY start_s", ["status -> final_status"]),
        ("SELECT count(*) FROM trip GROUP BY start_s", ["start_s -> trip_start_s"]),
        # Not known: a table that nobody declared, and where a name can mean something else.
        ("SELECT x FROM elsewhere", []),
        ("SELECT 1 FROM trip ORDER BY start_s", []),
    ],
)
def test_the_other_column(con, sql, expected):
    found = swapped(con, sql)
    assert changes(found) == expected
    for mutant in found:
        con.execute(mutant.sql)


@pytest.mark.parametrize(
    ("join", "expected"),
    [
        ("t.trip_id = s.trip_id", "t.trip_id = s.trip_id -> t.stop_id = s.stop_id"),
        # Of another type than before, and with another word around the one that they share.
        ("t.stop_id = p.stop_id", "t.stop_id = p.stop_id -> t.Trip_Day = p.day"),
        # A name that both tables have gets its table.
        ("start_s = zone", "start_s = zone -> t.trip_id = s.trip_id"),
        # Beside another condition, `filter_drop` says as much.
        ("t.trip_id = s.trip_id AND s.zone > 1", None),
        ("t.trip_id < s.trip_id", None),
        ("t.trip_id = s.trip_id + 1", None),
        ("t.trip_id = t.stop_id", None),
        # They only share `id`, or their types differ.
        ("t.trip_id = o.driver_id", None),
    ],
)
def test_the_two_other_columns_of_a_join(con, join, expected):
    con.execute("CREATE TABLE plan (stop_id INTEGER, day DATE, start_s VARCHAR)")
    con.execute("CREATE TABLE other (driver_id INTEGER, bus_id INTEGER, status INTEGER)")
    table = {"p.": "plan p", "o.": "other o"}.get(join.split(" = ")[-1][:2], "stop s")
    found = rejoined(con, f"SELECT count(*) FROM trip t JOIN {table} ON {join}")
    assert changes(found) == [expected] * bool(expected)
    for mutant in found:
        con.execute(mutant.sql)


def test_only_the_on_of_a_join_gets_two_other_columns(con):
    assert rejoined(con, "SELECT 1 FROM trip t, stop s WHERE t.trip_id = s.trip_id") == []
    assert rejoined(con, "SELECT 1 FROM trip JOIN stop USING (trip_id)") == []
    assert rejoined(con, "SELECT 1 FROM trip t JOIN elsewhere e ON t.trip_id = e.trip_id") == []


@pytest.mark.parametrize(
    ("item", "name"),
    [("trip_day", "Trip_Day"), ("trip_day AS d", "d"), ("t.TRIP_ID", "trip_id")],
)
def test_the_result_keeps_the_name_that_duckdb_gave_it(con, item, name):
    con.execute("ALTER TABLE trip ADD COLUMN other_day DATE")
    for sql in (f"SELECT {item} FROM trip t", f"SELECT * FROM (SELECT {item} FROM trip t)"):
        assert con.execute(sql).description[0][0] == name
        (mutant,) = swapped(con, sql)
        assert con.execute(mutant.sql).description[0][0] == name


def test_shared_words_count_before_spelling_and_spelling_before_the_place(con):
    con.execute("CREATE TABLE pay (duedate INTEGER, amount INTEGER, dueday INTEGER, i_due INTEGER)")
    assert changes(swapped(con, "SELECT max(duedate) FROM pay")) == ["duedate -> dueday"]
    con.execute("CREATE TABLE owe (due_date INTEGER, duerdate INTEGER, date_due INTEGER)")
    assert changes(swapped(con, "SELECT max(due_date) FROM owe")) == ["due_date -> date_due"]


def test_a_column_is_in_the_message_as_it_was_declared(con):
    assert changes(swapped(con, 'SELECT max(o) FROM trip t(a, O, day, "O P")')) == ["o -> O P"]


# --- which text ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("sql", "texts"),
    [
        ("SELECT count(*) FROM stop WHERE name = 'a'", ["a"]),
        ("SELECT count(*) FROM stop WHERE name IN ('a', 'b') OR name BETWEEN 'c' AND 'd'", "abcd"),
        ("SELECT count(*) FROM stop WHERE name NOT IN ('a', 'b')", "ab"),
        ("SELECT name <> 'a' FROM stop", ["a"]),
        ("SELECT CASE name WHEN 'a' THEN 'b' ELSE 'c' END FROM stop", "abc"),
        ("SELECT coalesce(name, 'a') || 'b', nullif(name, 'c') FROM stop", "abc"),
        ("SELECT string_agg(name, ', ') FROM stop", [", "]),
        # Digits are a text where it is known that a text is asked for.
        ("SELECT count(*) FROM stop WHERE name = '1'", ["1"]),
        ("SELECT count(*) FROM stop WHERE zone = '1'", []),
        ("SELECT count(*) FROM trip WHERE trip_day = '2020-01-01'", []),
        ("SELECT count(*) FROM elsewhere WHERE '1' IN (SELECT zone FROM stop)", []),
        ("SELECT count(*) FROM elsewhere WHERE x = '1' OR y = 'true' OR z = 'a'", ["a"]),
        ("SELECT coalesce(trip_day, '2020-01-01') FROM trip", []),
        ("SELECT (coalesce(name, '2020') || '-01-01')::DATE FROM stop", []),
        ("SELECT my_macro('a') FROM stop", []),
    ],
)
def test_the_texts_that_are_values(con, sql, texts):
    assert changes(retexted(con, sql)) == [f"'{t}' -> '{t}_duckmut'" for t in texts]


# --- which direction ----------------------------------------------------------------------


@pytest.mark.parametrize("nulls", ["", " NULLS FIRST", " NULLS LAST"])
@pytest.mark.parametrize("direction", ["", " ASC", " DESC"])
@pytest.mark.parametrize("default", ["NULLS_LAST", "NULLS_FIRST"])
def test_only_the_direction_of_a_key_changes(con, direction, nulls, default):
    con.execute(f"SET default_null_order = '{default}'")
    con.execute("INSERT INTO stop (zone) VALUES (1), (NULL), (2)")
    sql = f"SELECT zone FROM stop ORDER BY zone{direction}{nulls}"
    (mutant,) = turned(con, sql)
    before, after = ([z for (z,) in con.execute(q).fetchall()] for q in (sql, mutant.sql))
    assert after.index(None) == before.index(None)
    assert [z for z in after if z] == [z for z in before if z][::-1]


@pytest.mark.parametrize(
    ("sql", "keys"),
    [
        (
            "SELECT zone FROM stop ORDER BY zone,\nname DESC",
            [("1: ASC -> DESC", 1), ("2: DESC -> ASC", 2)],
        ),
        ("SELECT zone FROM stop UNION SELECT 1 ORDER BY 1", [("1: ASC -> DESC", 1)]),
        ("FROM (SELECT zone FROM stop ORDER BY zone LIMIT 1)", [("1: ASC -> DESC", 1)]),
        ("FROM (SELECT zone FROM stop ORDER BY zone)", []),
        # A named window counts at each function that uses it.
        (
            "SELECT sum(zone) OVER w, rank() OVER w FROM stop\nWINDOW w AS (ORDER BY zone)",
            [("1: ASC -> DESC", 2)] * 2,
        ),
        ("SELECT list(zone ORDER BY name) FROM stop", [("1: ASC -> DESC", 1)]),
        ("SELECT first_value(zone ORDER BY name) OVER () FROM stop", [("1: ASC -> DESC", 1)]),
        ("SELECT zone FROM stop ORDER BY ALL", [("1: ASC -> DESC", 1)]),
    ],
)
def test_each_key_that_can_be_seen_is_turned(con, sql, keys):
    found = turned(con, sql)
    assert [(m.change, m.line) for m in found] == [(f"ORDER BY key {k}", n) for k, n in keys]
    for mutant in found:
        con.execute(mutant.sql)


WHOLE = "ORDER BY zone ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING"


@pytest.mark.parametrize(
    ("refused", "kept"),
    [
        (f"sum(stop_id) OVER ({WHOLE})", f"sum(stop_id::DOUBLE) OVER ({WHOLE})"),
        (f"max(stop_id) OVER ({WHOLE})", f"max(name) OVER ({WHOLE})"),
        (f"count(*) OVER ({WHOLE})", f"first_value(name) OVER ({WHOLE})"),
        (f"count(*) OVER ({WHOLE})", "count(*) OVER (ORDER BY zone)"),
        ("count(name ORDER BY zone)", "list(name ORDER BY zone)"),
        ("rank() OVER (ORDER BY 1)", "rank() OVER (ORDER BY zone)"),
    ],
)
def test_a_direction_that_cannot_matter_is_refused(con, refused, kept):
    assert turned(con, f"SELECT {refused} FROM stop") == []
    assert len(turned(con, f"SELECT {refused} FROM stop", rules=False)) == 1
    assert len(turned(con, f"SELECT {kept} FROM stop")) == 1


@pytest.mark.parametrize(
    "item",
    [
        "rank() OVER (PARTITION BY trip_id ORDER BY upper(note))",  # one row in each partition
        "sum(start_s) OVER (PARTITION BY trip_id ORDER BY start_s)",
        "lag(note) OVER (PARTITION BY stop_id ORDER BY trip_id)",  # what `lead` gives
    ],
)
def test_the_primary_key_makes_a_direction_pointless(con, item):
    assert turned(con, f"SELECT {item} FROM trip") == []
    con.execute("CREATE OR REPLACE TABLE trip AS SELECT * FROM trip")  # without its key
    assert len(turned(con, f"SELECT {item} FROM trip")) == 1


@pytest.mark.parametrize(
    ("sql", "keys"),
    [
        # Rows of one trip tie in what follows from its key, and not in the stop's name.
        (
            "rank() OVER (PARTITION BY t.trip_id ORDER BY start_s, name)"
            " FROM trip t JOIN stop s ON s.zone >= t.stop_id",
            [2],
        ),
        ("row_number() OVER (ORDER BY trip_id, start_s) FROM trip", [1]),
        # Only `lag` and `lead` with one key are the other of the two when it is turned.
        ("lag(note) OVER (ORDER BY start_s, trip_id) FROM trip", [1, 2]),
        ("rank() OVER (ORDER BY trip_id) FROM trip", [1]),
    ],
)
def test_only_the_keys_that_matter_are_turned(con, sql, keys):
    found = turned(con, f"SELECT {sql}")
    assert [int(m.change[len("ORDER BY key ")]) for m in found] == keys


def test_a_key_without_a_direction_means_what_the_setting_says(con):
    con.execute("INSERT INTO stop (zone) VALUES (1), (2)")
    sql = "SELECT zone, rank() OVER (ORDER BY zone) FROM stop ORDER BY zone"
    for setting, change in (("DESC", "DESC -> ASC"), ("ASC", "ASC -> DESC")):
        con.execute(f"SET default_order = '{setting}'")
        before = con.execute(sql).fetchall()
        found = turned(con, sql)
        assert [m.change for m in found] == [f"ORDER BY key 1: {change}"] * 2
        assert all(con.execute(m.sql).fetchall() != before for m in found)


@pytest.mark.parametrize(
    ("group", "keys", "refused"),
    [
        ("zone", "PARTITION BY zone ORDER BY zone", True),
        ("z", "PARTITION BY z ORDER BY z", True),  # an alias means the same in both
        ("1", "PARTITION BY 1 ORDER BY zone", False),  # the first column, and a constant
        ("1, 2", "PARTITION BY 1, 2 ORDER BY zone", False),
    ],
)
@pytest.mark.parametrize("operator", ["order_reverse", "frame_mode"])
def test_a_position_in_group_by_is_not_a_constant(con, group, keys, refused, operator):
    con.execute("INSERT INTO stop (zone, name) VALUES (1, 'a'), (2, 'b'), (3, 'c')")
    sql = f"SELECT zone AS z, name, sum(count(*)) OVER ({keys}) FROM stop GROUP BY {group}"
    sql = sql if "," in group else sql.replace("name", "min(name)")
    off = {*NAMES} - {operator}
    (mutant,) = mutants(con, sql, off=off, rules=False)
    assert (mutants(con, sql, off=off) == []) == refused
    same = Counter(con.execute(mutant.sql).fetchall()) == Counter(con.execute(sql).fetchall())
    assert same or not refused
    assert refused or not same or operator == "frame_mode"  # no rows tie here


def test_a_direction_stays_where_a_frame_counts_from_the_key(con):
    """At the largest integer, `key + 1` is an error in one direction only."""
    sql = "SELECT count(*) OVER (PARTITION BY trip_id ORDER BY start_s{}) FROM trip"
    assert turned(con, sql.format("")) == []
    assert len(turned(con, sql.format(" RANGE 1 PRECEDING"))) == 1


# --- rules --------------------------------------------------------------------------------

# Operator, a query whose change is refused, and a near twin whose change is kept.
RULES = [
    ("column_swap", "SELECT count(note) FROM trip", "SELECT count(final_status) FROM trip"),
    ("column_swap", "SELECT count(note) FROM trip", "SELECT count(DISTINCT note) FROM trip"),
    ("column_swap", "SELECT note IS NULL FROM trip", "SELECT final_status IS NULL FROM trip"),
    (
        "column_swap",
        "SELECT count(CASE WHEN true THEN note END) FROM trip",
        "SELECT max(CASE WHEN true THEN note END) FROM trip",
    ),
    (
        "column_swap",
        "SELECT count(*) FROM stop WHERE EXISTS (SELECT stop_id FROM trip)",
        "SELECT count(*) FROM stop WHERE 1 IN (SELECT stop_id FROM trip)",
    ),
    (
        "column_swap",
        "SELECT count(*) FROM stop WHERE EXISTS (SELECT stop_id FROM trip)",
        "SELECT count(*) FROM stop WHERE EXISTS (SELECT stop_id FROM trip OFFSET 1)",
    ),
    ("column_swap", "SELECT coalesce(1, zone) FROM stop", "SELECT coalesce(NULL, zone) FROM stop"),
    ("text", "SELECT coalesce(status, 'a') FROM trip", "SELECT coalesce(name, 'a') FROM stop"),
    (
        "text",
        "SELECT count(CASE WHEN zone > 1 THEN 'a' END) FROM stop",
        "SELECT count(DISTINCT CASE WHEN zone > 1 THEN 'a' ELSE name END) FROM stop",
    ),
]


@pytest.mark.parametrize(("operator", "refused", "kept"), RULES)
def test_a_change_that_cannot_matter_is_refused(con, operator, refused, kept):
    only = {*NAMES} - {operator}
    assert len(mutants(con, refused, off=only, rules=False)) == 1
    assert mutants(con, refused, off=only) == []
    assert len(mutants(con, kept, off=only)) == 1


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT count(*) FROM trip GROUP BY trip_id, start_s",
        "SELECT count(*) OVER (PARTITION BY trip_id, start_s) FROM trip",
        "SELECT count(*) OVER (ORDER BY trip_id, start_s) FROM trip",
    ],
)
def test_a_key_beside_the_primary_key_says_nothing(con, sql):
    def of_start_s():
        return [c for c in changes(swapped(con, sql)) if c.startswith("start_s")]

    assert of_start_s() == []
    con.execute("CREATE OR REPLACE TABLE trip AS SELECT * FROM trip")  # without its key
    assert of_start_s() == ["start_s -> trip_start_s"]


def test_a_key_that_a_number_is_added_to_is_kept(con):
    """In a RANGE with an offset, a large value of one column can fail where another does not."""
    sql = "SELECT sum(1) OVER (PARTITION BY trip_id ORDER BY start_s RANGE 1 PRECEDING) FROM trip"
    assert "start_s -> trip_start_s" in changes(swapped(con, sql))
    assert "start_s" not in str(changes(swapped(con, sql.replace("RANGE 1", "RANGE UNBOUNDED"))))


# Each with places for columns and texts, so that a rule meets what it was not written for.
TEMPLATES = [
    "SELECT count({any}), count(DISTINCT {any}) FROM {from} GROUP BY {col}, {col}",
    "SELECT {any} IS NULL, {any} IS NOT NULL FROM {from}",
    "SELECT coalesce({col}, {col}, {col}), coalesce({txt}, {txt}, 'x') FROM {from}",
    "SELECT count(CASE WHEN {col} > 1 THEN {txt} ELSE {txt} END) FROM {from}",
    "SELECT count({any}) OVER (PARTITION BY {col}, {col} ORDER BY {col}, {txt}) FROM {from}",
    "SELECT rank() OVER (PARTITION BY {txt}, {col} ORDER BY {col}) FROM {from}",
    "SELECT rank() OVER (PARTITION BY p.k ORDER BY {col}, {txt}) FROM {from}",
    "SELECT row_number() OVER (PARTITION BY {col} ORDER BY p.k, {col}, 1) FROM {from} WHERE p.k > 0",
    "SELECT count({any}) OVER (ORDER BY {col}, {txt} {whole}), max({col}) OVER"
    " (PARTITION BY {col} ORDER BY {any} {whole}), max({txt}) OVER (ORDER BY {col} {whole}) FROM {from}",
    "SELECT sum({col} ORDER BY {col}, {txt}), min({col} ORDER BY {txt}) FROM {from} GROUP BY {col}",
    "SELECT sum({col}) OVER (PARTITION BY {col}, {col} ORDER BY {col} ROWS 1 PRECEDING) FROM {from}",
    "SELECT {any} FROM {from} WHERE {not} EXISTS (SELECT {end} WHERE z.k = {col} {limit})",
    "WITH c AS (SELECT k, p1, p2, n FROM p WHERE n > 0 OR p1 > 0)"
    " SELECT count(c.p1), count(c.p2), {col} FROM {from} LEFT JOIN c ON c.k = {col} GROUP BY ALL",
]
RANDOM = """
CREATE TABLE p (
    k INTEGER PRIMARY KEY, p1 INTEGER NOT NULL, p2 INTEGER NOT NULL, n INTEGER,
    s VARCHAR NOT NULL, s2 VARCHAR NOT NULL, m VARCHAR
);
CREATE TABLE q (k INTEGER NOT NULL, q1 INTEGER NOT NULL, q2 INTEGER, t VARCHAR, t2 VARCHAR);
"""


def filled(chance, template):
    source = chance.choice(["p", *["q"] * ("p.k" not in template), *(f"p {kind} JOIN q ON p.k = q.q1"
                                        for kind in ("LEFT", "RIGHT", "FULL"))])  # fmt: skip
    numbers = ["p.k", "p.p1", "p.p2", "p.n"] * (source != "q")
    numbers += ["q.k", "q.q1", "q.q2"] * (source != "p")
    texts = ["p.s", "p.s2", "p.m"] * (source != "q") + ["q.t", "q.t2"] * (source != "p")
    choices = {
        "{from}": [source],
        "{col}": numbers,
        "{txt}": texts,
        "{whole}": ["ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING"],
        "{any}": [*numbers, *texts, "'x'"],
        "{not}": ["", "NOT"],
        "{end}": ["p1 FROM p z", "q1 FROM q z", "DISTINCT q1 FROM q z", "max(q1) FROM q z"],
        "{limit}": ["", "LIMIT 1", "OFFSET 1", "GROUP BY ALL HAVING count(*) > 1"],
    }
    for place, values in choices.items():
        while place in template:
            template = template.replace(place, chance.choice(values), 1)
    return template


def fill(con, chance):
    def number(null=0.0):
        return None if chance.random() < null else chance.randint(0, 2)

    def word(null=0.0):
        return None if chance.random() < null else chance.choice(["x", "y", ""])

    con.execute("DELETE FROM p; DELETE FROM q")
    for k in chance.sample(range(5), chance.randint(0, 5)):
        row = [k, number(), number(), number(0.4), word(), word(), word(0.4)]
        con.execute("INSERT INTO p VALUES (?, ?, ?, ?, ?, ?, ?)", row)
    for _ in range(chance.choice([0, 1, 3, 6])):
        row = [number(), number(), number(0.4), word(0.4), word(0.4)]
        con.execute("INSERT INTO q VALUES (?, ?, ?, ?, ?)", row)


@pytest.mark.parametrize("template", TEMPLATES)
def test_what_a_rule_refuses_gives_the_same_rows_on_random_data(template):
    """With NULLs, rows that repeat and empty tables."""

    def rows(sql):
        try:
            return Counter(map(repr, con.execute(sql).fetchall()))
        except duckdb.InvalidInputException as error:
            return type(error)

    chance, off = random.Random(template), {*NAMES} - {"column_swap", "text", "order_reverse"}
    with duckdb.connect(config={"threads": 1}) as con:
        con.execute(RANDOM)
        refused = {}
        for _ in range(25):
            sql = filled(chance, template)
            kept = {m.name for m in mutants(con, sql, off=off)}
            every = mutants(con, sql, off=off, rules=False)
            refused |= {(sql, m.sql): None for m in every if m.name not in kept}
        assert refused
        for _ in range(10):
            fill(con, chance)
            for sql, changed in refused:
                assert rows(sql) == rows(changed), (sql, changed)
