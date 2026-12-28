"""The DuckDB functions that Layer A (design §5) is built on."""

import duckdb


def test_a_select_survives_the_json_round_trip():
    sql = "SELECT a.x FROM (VALUES (1), (2)) a(x) LEFT JOIN (VALUES (1)) b(x) ON a.x = b.x"
    with duckdb.connect() as con:
        tree = con.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()[0]
        back = con.execute("SELECT json_deserialize_sql(?::JSON)", [tree]).fetchone()[0]
        assert sorted(con.execute(back).fetchall()) == [(1,), (2,)]


def test_editing_the_tree_changes_the_join():
    sql = "SELECT a.x FROM (VALUES (1), (2)) a(x) LEFT JOIN (VALUES (1)) b(x) ON a.x = b.x"
    with duckdb.connect() as con:
        tree = con.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()[0]
        assert tree.count('"join_type":"LEFT"') == 1
        mutant = tree.replace('"join_type":"LEFT"', '"join_type":"INNER"')
        back = con.execute("SELECT json_deserialize_sql(?::JSON)", [mutant]).fetchone()[0]
        assert con.execute(back).fetchall() == [(1,)]
