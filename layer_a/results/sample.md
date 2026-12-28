# 50 survivors, seed 20261228

## 9b2c6d82cba6

Set `tpch`, query `q01`, line 20: order_drop, `drop ORDER BY key 1`

The change, in the query as DuckDB prints it:

```text
GROUP BY l_returnflag, l_linestatus ORDER BY [-l_returnflag,-] {++} l_linestatus
```

Original query:

```text
   1  SELECT
   2      l_returnflag,
   3      l_linestatus,
   4      sum(l_quantity) AS sum_qty,
   5      sum(l_extendedprice) AS sum_base_price,
   6      sum(l_extendedprice * (1 - l_discount)) AS sum_disc_price,
   7      sum(l_extendedprice * (1 - l_discount) * (1 + l_tax)) AS sum_charge,
   8      avg(l_quantity) AS avg_qty,
   9      avg(l_extendedprice) AS avg_price,
  10      avg(l_discount) AS avg_disc,
  11      count(*) AS count_order
  12  FROM
  13      lineitem
  14  WHERE
  15      l_shipdate <= CAST('1998-09-02' AS date)
  16  GROUP BY
  17      l_returnflag,
  18      l_linestatus
  19  ORDER BY
  20      l_returnflag,
  21      l_linestatus
```

Mutant, as DuckDB prints it:

```sql
SELECT l_returnflag, l_linestatus, sum(l_quantity) AS sum_qty, sum(l_extendedprice) AS sum_base_price, sum((l_extendedprice * (1 - l_discount))) AS sum_disc_price, sum(((l_extendedprice * (1 - l_discount)) * (1 + l_tax))) AS sum_charge, avg(l_quantity) AS avg_qty, avg(l_extendedprice) AS avg_price, avg(l_discount) AS avg_disc, count_star() AS count_order
FROM lineitem
WHERE (l_shipdate <= CAST('1998-09-02' AS date))
GROUP BY l_returnflag, l_linestatus
ORDER BY l_linestatus
```

Tables:

```sql
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q01`, fixtures:

```sql
INSERT INTO lineitem (l_orderkey, l_linenumber, l_quantity, l_extendedprice, l_discount, l_tax,
                      l_returnflag, l_linestatus, l_shipdate) VALUES
    (1, 1, 10, 100, 0.10, 0.05, 'A', 'F', '1998-01-01'),
    (1, 2, 30, 300, 0.00, 0.10, 'A', 'F', '1998-09-02'),
    (2, 1, 5, 50, 0.00, 0.00, 'N', 'O', '1998-08-01'),
    (2, 2, 99, 990, 0.00, 0.00, 'N', 'O', '1998-09-03');
```

Expected:

```text
('A', 'F', 40, 400, 390, 424.5, 20, 200, 0.05, 2)
('N', 'O', 5, 50, 50, 50, 5, 50, 0, 1)
-- compared in this order
```

## df88ab9d4a37

Set `tpch`, query `q01`, line 21: order_drop, `drop ORDER BY key 2`

The change, in the query as DuckDB prints it:

```text
GROUP BY l_returnflag, l_linestatus ORDER BY [-l_returnflag, l_linestatus-] {+l_returnflag+}
```

Original query:

```text
   1  SELECT
   2      l_returnflag,
   3      l_linestatus,
   4      sum(l_quantity) AS sum_qty,
   5      sum(l_extendedprice) AS sum_base_price,
   6      sum(l_extendedprice * (1 - l_discount)) AS sum_disc_price,
   7      sum(l_extendedprice * (1 - l_discount) * (1 + l_tax)) AS sum_charge,
   8      avg(l_quantity) AS avg_qty,
   9      avg(l_extendedprice) AS avg_price,
  10      avg(l_discount) AS avg_disc,
  11      count(*) AS count_order
  12  FROM
  13      lineitem
  14  WHERE
  15      l_shipdate <= CAST('1998-09-02' AS date)
  16  GROUP BY
  17      l_returnflag,
  18      l_linestatus
  19  ORDER BY
  20      l_returnflag,
  21      l_linestatus
```

Mutant, as DuckDB prints it:

```sql
SELECT l_returnflag, l_linestatus, sum(l_quantity) AS sum_qty, sum(l_extendedprice) AS sum_base_price, sum((l_extendedprice * (1 - l_discount))) AS sum_disc_price, sum(((l_extendedprice * (1 - l_discount)) * (1 + l_tax))) AS sum_charge, avg(l_quantity) AS avg_qty, avg(l_extendedprice) AS avg_price, avg(l_discount) AS avg_disc, count_star() AS count_order
FROM lineitem
WHERE (l_shipdate <= CAST('1998-09-02' AS date))
GROUP BY l_returnflag, l_linestatus
ORDER BY l_returnflag
```

Tables:

```sql
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q01`, fixtures:

```sql
INSERT INTO lineitem (l_orderkey, l_linenumber, l_quantity, l_extendedprice, l_discount, l_tax,
                      l_returnflag, l_linestatus, l_shipdate) VALUES
    (1, 1, 10, 100, 0.10, 0.05, 'A', 'F', '1998-01-01'),
    (1, 2, 30, 300, 0.00, 0.10, 'A', 'F', '1998-09-02'),
    (2, 1, 5, 50, 0.00, 0.00, 'N', 'O', '1998-08-01'),
    (2, 2, 99, 990, 0.00, 0.00, 'N', 'O', '1998-09-03');
```

Expected:

```text
('A', 'F', 40, 400, 390, 424.5, 20, 200, 0.05, 2)
('N', 'O', 5, 50, 50, 50, 5, 50, 0, 1)
-- compared in this order
```

## cf8125dc8d64

Set `tpch`, query `q02`, line 17: comparison, `= -> >=`

The change, in the query as DuckDB prints it:

```text
, nation , region WHERE ((p_partkey [-=-] {+>=+} ps_partkey) AND (s_suppkey = ps_suppkey) AND
```

Original query:

```text
   1  SELECT
   2      s_acctbal,
   3      s_name,
   4      n_name,
   5      p_partkey,
   6      p_mfgr,
   7      s_address,
   8      s_phone,
   9      s_comment
  10  FROM
  11      part,
  12      supplier,
  13      partsupp,
  14      nation,
  15      region
  16  WHERE
  17      p_partkey = ps_partkey
  18      AND s_suppkey = ps_suppkey
  19      AND p_size = 15
  20      AND p_type LIKE '%BRASS'
  21      AND s_nationkey = n_nationkey
  22      AND n_regionkey = r_regionkey
  23      AND r_name = 'EUROPE'
  24      AND ps_supplycost = (
  25          SELECT
  26              min(ps_supplycost)
  27          FROM
  28              partsupp,
  29              supplier,
  30              nation,
  31              region
  32          WHERE
  33              p_partkey = ps_partkey
  34              AND s_suppkey = ps_suppkey
  35              AND s_nationkey = n_nationkey
  36              AND n_regionkey = r_regionkey
  37              AND r_name = 'EUROPE')
  38  ORDER BY
  39      s_acctbal DESC,
  40      n_name,
  41      s_name,
  42      p_partkey
  43  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT s_acctbal, s_name, n_name, p_partkey, p_mfgr, s_address, s_phone, s_comment
FROM part , supplier , partsupp , nation , region
WHERE ((p_partkey >= ps_partkey) AND (s_suppkey = ps_suppkey) AND (p_size = 15) AND (p_type ~~ '%BRASS') AND (s_nationkey = n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'EUROPE') AND (ps_supplycost = (SELECT min(ps_supplycost)
FROM partsupp , supplier , nation , region
WHERE ((p_partkey = ps_partkey) AND (s_suppkey = ps_suppkey) AND (s_nationkey = n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'EUROPE')))))
ORDER BY s_acctbal DESC, n_name, s_name, p_partkey
LIMIT 100
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q02`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'EUROPE'), (2, 'ASIA');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'FRANCE', 1), (2, 'GERMANY', 1), (3, 'JAPAN', 2);
INSERT INTO supplier (s_suppkey, s_name, s_address, s_nationkey, s_phone, s_acctbal, s_comment)
VALUES
    (1, 'Supplier 1', 'Rue 1', 1, '16-1', 100, 'first'),
    (2, 'Supplier 2', 'Weg 2', 2, '17-2', 200, 'second'),
    (3, 'Supplier 3', 'Dori 3', 3, '22-3', 300, 'third');
INSERT INTO part (p_partkey, p_mfgr, p_type, p_size) VALUES
    (1, 'Maker 1', 'SMALL PLATED BRASS', 15),
    (2, 'Maker 2', 'LARGE BURNISHED BRASS', 15),
    (3, 'Maker 1', 'SMALL PLATED STEEL', 15),
    (4, 'Maker 1', 'SMALL PLATED BRASS', 16);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_supplycost) VALUES
    (1, 1, 10), (1, 2, 12), (1, 3, 5), (2, 1, 9), (2, 2, 8), (3, 1, 1), (4, 1, 1);
```

Expected:

```text
(200, 'Supplier 2', 'GERMANY', 2, 'Maker 2', 'Weg 2', '17-2', 'second')
(100, 'Supplier 1', 'FRANCE', 1, 'Maker 1', 'Rue 1', '16-1', 'first')
-- compared in this order
```

## c7689c06f04c

Set `tpch`, query `q02`, line 35: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
AND (s_suppkey = ps_suppkey) AND (s_nationkey [-=-] {+IS NOT DISTINCT FROM+} n_nationkey) AND (n_regionkey = r_regionkey) AND
```

Original query:

```text
   1  SELECT
   2      s_acctbal,
   3      s_name,
   4      n_name,
   5      p_partkey,
   6      p_mfgr,
   7      s_address,
   8      s_phone,
   9      s_comment
  10  FROM
  11      part,
  12      supplier,
  13      partsupp,
  14      nation,
  15      region
  16  WHERE
  17      p_partkey = ps_partkey
  18      AND s_suppkey = ps_suppkey
  19      AND p_size = 15
  20      AND p_type LIKE '%BRASS'
  21      AND s_nationkey = n_nationkey
  22      AND n_regionkey = r_regionkey
  23      AND r_name = 'EUROPE'
  24      AND ps_supplycost = (
  25          SELECT
  26              min(ps_supplycost)
  27          FROM
  28              partsupp,
  29              supplier,
  30              nation,
  31              region
  32          WHERE
  33              p_partkey = ps_partkey
  34              AND s_suppkey = ps_suppkey
  35              AND s_nationkey = n_nationkey
  36              AND n_regionkey = r_regionkey
  37              AND r_name = 'EUROPE')
  38  ORDER BY
  39      s_acctbal DESC,
  40      n_name,
  41      s_name,
  42      p_partkey
  43  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT s_acctbal, s_name, n_name, p_partkey, p_mfgr, s_address, s_phone, s_comment
FROM part , supplier , partsupp , nation , region
WHERE ((p_partkey = ps_partkey) AND (s_suppkey = ps_suppkey) AND (p_size = 15) AND (p_type ~~ '%BRASS') AND (s_nationkey = n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'EUROPE') AND (ps_supplycost = (SELECT min(ps_supplycost)
FROM partsupp , supplier , nation , region
WHERE ((p_partkey = ps_partkey) AND (s_suppkey = ps_suppkey) AND (s_nationkey IS NOT DISTINCT
FROM n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'EUROPE')))))
ORDER BY s_acctbal DESC, n_name, s_name, p_partkey
LIMIT 100
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q02`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'EUROPE'), (2, 'ASIA');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'FRANCE', 1), (2, 'GERMANY', 1), (3, 'JAPAN', 2);
INSERT INTO supplier (s_suppkey, s_name, s_address, s_nationkey, s_phone, s_acctbal, s_comment)
VALUES
    (1, 'Supplier 1', 'Rue 1', 1, '16-1', 100, 'first'),
    (2, 'Supplier 2', 'Weg 2', 2, '17-2', 200, 'second'),
    (3, 'Supplier 3', 'Dori 3', 3, '22-3', 300, 'third');
INSERT INTO part (p_partkey, p_mfgr, p_type, p_size) VALUES
    (1, 'Maker 1', 'SMALL PLATED BRASS', 15),
    (2, 'Maker 2', 'LARGE BURNISHED BRASS', 15),
    (3, 'Maker 1', 'SMALL PLATED STEEL', 15),
    (4, 'Maker 1', 'SMALL PLATED BRASS', 16);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_supplycost) VALUES
    (1, 1, 10), (1, 2, 12), (1, 3, 5), (2, 1, 9), (2, 2, 8), (3, 1, 1), (4, 1, 1);
```

Expected:

```text
(200, 'Supplier 2', 'GERMANY', 2, 'Maker 2', 'Weg 2', '17-2', 'second')
(100, 'Supplier 1', 'FRANCE', 1, 'Maker 1', 'Rue 1', '16-1', 'first')
-- compared in this order
```

## 8931d17146c2

Set `tpch`, query `q02`, line 39: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
SELECT [--] {+DISTINCT+} s_acctbal, s_name, n_name, p_partkey, p_mfgr, s_address,
```

Original query:

```text
   1  SELECT
   2      s_acctbal,
   3      s_name,
   4      n_name,
   5      p_partkey,
   6      p_mfgr,
   7      s_address,
   8      s_phone,
   9      s_comment
  10  FROM
  11      part,
  12      supplier,
  13      partsupp,
  14      nation,
  15      region
  16  WHERE
  17      p_partkey = ps_partkey
  18      AND s_suppkey = ps_suppkey
  19      AND p_size = 15
  20      AND p_type LIKE '%BRASS'
  21      AND s_nationkey = n_nationkey
  22      AND n_regionkey = r_regionkey
  23      AND r_name = 'EUROPE'
  24      AND ps_supplycost = (
  25          SELECT
  26              min(ps_supplycost)
  27          FROM
  28              partsupp,
  29              supplier,
  30              nation,
  31              region
  32          WHERE
  33              p_partkey = ps_partkey
  34              AND s_suppkey = ps_suppkey
  35              AND s_nationkey = n_nationkey
  36              AND n_regionkey = r_regionkey
  37              AND r_name = 'EUROPE')
  38  ORDER BY
  39      s_acctbal DESC,
  40      n_name,
  41      s_name,
  42      p_partkey
  43  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT DISTINCT s_acctbal, s_name, n_name, p_partkey, p_mfgr, s_address, s_phone, s_comment
FROM part , supplier , partsupp , nation , region
WHERE ((p_partkey = ps_partkey) AND (s_suppkey = ps_suppkey) AND (p_size = 15) AND (p_type ~~ '%BRASS') AND (s_nationkey = n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'EUROPE') AND (ps_supplycost = (SELECT min(ps_supplycost)
FROM partsupp , supplier , nation , region
WHERE ((p_partkey = ps_partkey) AND (s_suppkey = ps_suppkey) AND (s_nationkey = n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'EUROPE')))))
ORDER BY s_acctbal DESC, n_name, s_name, p_partkey
LIMIT 100
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q02`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'EUROPE'), (2, 'ASIA');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'FRANCE', 1), (2, 'GERMANY', 1), (3, 'JAPAN', 2);
INSERT INTO supplier (s_suppkey, s_name, s_address, s_nationkey, s_phone, s_acctbal, s_comment)
VALUES
    (1, 'Supplier 1', 'Rue 1', 1, '16-1', 100, 'first'),
    (2, 'Supplier 2', 'Weg 2', 2, '17-2', 200, 'second'),
    (3, 'Supplier 3', 'Dori 3', 3, '22-3', 300, 'third');
INSERT INTO part (p_partkey, p_mfgr, p_type, p_size) VALUES
    (1, 'Maker 1', 'SMALL PLATED BRASS', 15),
    (2, 'Maker 2', 'LARGE BURNISHED BRASS', 15),
    (3, 'Maker 1', 'SMALL PLATED STEEL', 15),
    (4, 'Maker 1', 'SMALL PLATED BRASS', 16);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_supplycost) VALUES
    (1, 1, 10), (1, 2, 12), (1, 3, 5), (2, 1, 9), (2, 2, 8), (3, 1, 1), (4, 1, 1);
```

Expected:

```text
(200, 'Supplier 2', 'GERMANY', 2, 'Maker 2', 'Weg 2', '17-2', 'second')
(100, 'Supplier 1', 'FRANCE', 1, 'Maker 1', 'Rue 1', '16-1', 'first')
-- compared in this order
```

## 14a05417b3f4

Set `tpch`, query `q03`, line 11: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
, orders , lineitem WHERE ((c_mktsegment [-=-] {+IS NOT DISTINCT FROM+} 'BUILDING') AND (c_custkey = o_custkey) AND
```

Original query:

```text
   1  SELECT
   2      l_orderkey,
   3      sum(l_extendedprice * (1 - l_discount)) AS revenue,
   4      o_orderdate,
   5      o_shippriority
   6  FROM
   7      customer,
   8      orders,
   9      lineitem
  10  WHERE
  11      c_mktsegment = 'BUILDING'
  12      AND c_custkey = o_custkey
  13      AND l_orderkey = o_orderkey
  14      AND o_orderdate < CAST('1995-03-15' AS date)
  15      AND l_shipdate > CAST('1995-03-15' AS date)
  16  GROUP BY
  17      l_orderkey,
  18      o_orderdate,
  19      o_shippriority
  20  ORDER BY
  21      revenue DESC,
  22      o_orderdate
  23  LIMIT 10
```

Mutant, as DuckDB prints it:

```sql
SELECT l_orderkey, sum((l_extendedprice * (1 - l_discount))) AS revenue, o_orderdate, o_shippriority
FROM customer , orders , lineitem
WHERE ((c_mktsegment IS NOT DISTINCT
FROM 'BUILDING') AND (c_custkey = o_custkey) AND (l_orderkey = o_orderkey) AND (o_orderdate < CAST('1995-03-15' AS date)) AND (l_shipdate > CAST('1995-03-15' AS date)))
GROUP BY l_orderkey, o_orderdate, o_shippriority
ORDER BY revenue DESC, o_orderdate
LIMIT 10
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q03`, fixtures:

```sql
INSERT INTO customer (c_custkey, c_mktsegment) VALUES (1, 'BUILDING'), (2, 'AUTOMOBILE');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (10, 1, '1995-03-01'), (11, 1, '1995-03-10'), (12, 1, '1995-03-20'), (13, 2, '1995-03-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_extendedprice, l_discount, l_shipdate) VALUES
    (10, 1, 100, 0.10, '1995-03-20'),
    (10, 2, 200, 0.00, '1995-03-25'),
    (10, 3, 999, 0.00, '1995-03-10'),
    (11, 1, 1000, 0.50, '1995-04-01'),
    (12, 1, 700, 0.00, '1995-04-01'),
    (13, 1, 800, 0.00, '1995-04-01');
```

Expected:

```text
(11, 500, '1995-03-10', 0)
(10, 290, '1995-03-01', 0)
-- compared in this order
```

## 48f28ea28b34

Set `tpch`, query `q03`, line 11: comparison, `= -> >=`

The change, in the query as DuckDB prints it:

```text
, orders , lineitem WHERE ((c_mktsegment [-=-] {+>=+} 'BUILDING') AND (c_custkey = o_custkey) AND
```

Original query:

```text
   1  SELECT
   2      l_orderkey,
   3      sum(l_extendedprice * (1 - l_discount)) AS revenue,
   4      o_orderdate,
   5      o_shippriority
   6  FROM
   7      customer,
   8      orders,
   9      lineitem
  10  WHERE
  11      c_mktsegment = 'BUILDING'
  12      AND c_custkey = o_custkey
  13      AND l_orderkey = o_orderkey
  14      AND o_orderdate < CAST('1995-03-15' AS date)
  15      AND l_shipdate > CAST('1995-03-15' AS date)
  16  GROUP BY
  17      l_orderkey,
  18      o_orderdate,
  19      o_shippriority
  20  ORDER BY
  21      revenue DESC,
  22      o_orderdate
  23  LIMIT 10
```

Mutant, as DuckDB prints it:

```sql
SELECT l_orderkey, sum((l_extendedprice * (1 - l_discount))) AS revenue, o_orderdate, o_shippriority
FROM customer , orders , lineitem
WHERE ((c_mktsegment >= 'BUILDING') AND (c_custkey = o_custkey) AND (l_orderkey = o_orderkey) AND (o_orderdate < CAST('1995-03-15' AS date)) AND (l_shipdate > CAST('1995-03-15' AS date)))
GROUP BY l_orderkey, o_orderdate, o_shippriority
ORDER BY revenue DESC, o_orderdate
LIMIT 10
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q03`, fixtures:

```sql
INSERT INTO customer (c_custkey, c_mktsegment) VALUES (1, 'BUILDING'), (2, 'AUTOMOBILE');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (10, 1, '1995-03-01'), (11, 1, '1995-03-10'), (12, 1, '1995-03-20'), (13, 2, '1995-03-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_extendedprice, l_discount, l_shipdate) VALUES
    (10, 1, 100, 0.10, '1995-03-20'),
    (10, 2, 200, 0.00, '1995-03-25'),
    (10, 3, 999, 0.00, '1995-03-10'),
    (11, 1, 1000, 0.50, '1995-04-01'),
    (12, 1, 700, 0.00, '1995-04-01'),
    (13, 1, 800, 0.00, '1995-04-01');
```

Expected:

```text
(11, 500, '1995-03-10', 0)
(10, 290, '1995-03-01', 0)
-- compared in this order
```

## f18d5ac2f0b9

Set `tpch`, query `q04`, line 7: filter_drop, `drop condition 1 of 3`

The change, in the query as DuckDB prints it:

```text
AS order_count FROM orders WHERE ((o_orderdate [->= CAST('1993-07-01' AS date)) AND (o_orderdate-] {++} < CAST('1993-10-01' AS date)) AND EXISTS(SELECT
```

Original query:

```text
   1  SELECT
   2      o_orderpriority,
   3      count(*) AS order_count
   4  FROM
   5      orders
   6  WHERE
   7      o_orderdate >= CAST('1993-07-01' AS date)
   8      AND o_orderdate < CAST('1993-10-01' AS date)
   9      AND EXISTS (
  10          SELECT
  11              *
  12          FROM
  13              lineitem
  14          WHERE
  15              l_orderkey = o_orderkey
  16              AND l_commitdate < l_receiptdate)
  17  GROUP BY
  18      o_orderpriority
  19  ORDER BY
  20      o_orderpriority
```

Mutant, as DuckDB prints it:

```sql
SELECT o_orderpriority, count_star() AS order_count
FROM orders
WHERE ((o_orderdate < CAST('1993-10-01' AS date)) AND EXISTS(SELECT *
FROM lineitem
WHERE ((l_orderkey = o_orderkey) AND (l_commitdate < l_receiptdate))))
GROUP BY o_orderpriority
ORDER BY o_orderpriority
```

Tables:

```sql
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q04`, fixtures:

```sql
INSERT INTO orders (o_orderkey, o_orderdate, o_orderpriority) VALUES
    (1, '1993-07-15', '1-URGENT'),
    (2, '1993-08-01', '1-URGENT'),
    (3, '1993-09-01', '2-HIGH'),
    (4, '1993-09-01', '2-HIGH'),
    (5, '1993-10-01', '1-URGENT');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_commitdate, l_receiptdate) VALUES
    (1, 1, '1993-08-01', '1993-08-05'),
    (2, 1, '1993-08-10', '1993-08-12'),
    (2, 2, '1993-08-10', '1993-08-15'),
    (3, 1, '1993-09-10', '1993-09-20'),
    (4, 1, '1993-09-20', '1993-09-10'),
    (5, 1, '1993-10-10', '1993-10-20');
```

Expected:

```text
('1-URGENT', 2)
('2-HIGH', 1)
-- compared in this order
```

## 8937e4b95ae0

Set `tpch`, query `q04`, line 16: comparison, `< -> <=`

The change, in the query as DuckDB prints it:

```text
WHERE ((l_orderkey = o_orderkey) AND (l_commitdate [-<-] {+<=+} l_receiptdate)))) GROUP BY o_orderpriority ORDER BY
```

Original query:

```text
   1  SELECT
   2      o_orderpriority,
   3      count(*) AS order_count
   4  FROM
   5      orders
   6  WHERE
   7      o_orderdate >= CAST('1993-07-01' AS date)
   8      AND o_orderdate < CAST('1993-10-01' AS date)
   9      AND EXISTS (
  10          SELECT
  11              *
  12          FROM
  13              lineitem
  14          WHERE
  15              l_orderkey = o_orderkey
  16              AND l_commitdate < l_receiptdate)
  17  GROUP BY
  18      o_orderpriority
  19  ORDER BY
  20      o_orderpriority
```

Mutant, as DuckDB prints it:

```sql
SELECT o_orderpriority, count_star() AS order_count
FROM orders
WHERE ((o_orderdate >= CAST('1993-07-01' AS date)) AND (o_orderdate < CAST('1993-10-01' AS date)) AND EXISTS(SELECT *
FROM lineitem
WHERE ((l_orderkey = o_orderkey) AND (l_commitdate <= l_receiptdate))))
GROUP BY o_orderpriority
ORDER BY o_orderpriority
```

Tables:

```sql
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q04`, fixtures:

```sql
INSERT INTO orders (o_orderkey, o_orderdate, o_orderpriority) VALUES
    (1, '1993-07-15', '1-URGENT'),
    (2, '1993-08-01', '1-URGENT'),
    (3, '1993-09-01', '2-HIGH'),
    (4, '1993-09-01', '2-HIGH'),
    (5, '1993-10-01', '1-URGENT');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_commitdate, l_receiptdate) VALUES
    (1, 1, '1993-08-01', '1993-08-05'),
    (2, 1, '1993-08-10', '1993-08-12'),
    (2, 2, '1993-08-10', '1993-08-15'),
    (3, 1, '1993-09-10', '1993-09-20'),
    (4, 1, '1993-09-20', '1993-09-10'),
    (5, 1, '1993-10-10', '1993-10-20');
```

Expected:

```text
('1-URGENT', 2)
('2-HIGH', 1)
-- compared in this order
```

## ec891c13fc41

Set `tpch`, query `q05`, line 3: aggregate, `sum() -> avg()`

The change, in the query as DuckDB prints it:

```text
SELECT n_name, [-sum((l_extendedprice-] {+avg((l_extendedprice+} * (1 - l_discount))) AS revenue
```

Original query:

```text
   1  SELECT
   2      n_name,
   3      sum(l_extendedprice * (1 - l_discount)) AS revenue
   4  FROM
   5      customer,
   6      orders,
   7      lineitem,
   8      supplier,
   9      nation,
  10      region
  11  WHERE
  12      c_custkey = o_custkey
  13      AND l_orderkey = o_orderkey
  14      AND l_suppkey = s_suppkey
  15      AND c_nationkey = s_nationkey
  16      AND s_nationkey = n_nationkey
  17      AND n_regionkey = r_regionkey
  18      AND r_name = 'ASIA'
  19      AND o_orderdate >= CAST('1994-01-01' AS date)
  20      AND o_orderdate < CAST('1995-01-01' AS date)
  21  GROUP BY
  22      n_name
  23  ORDER BY
  24      revenue DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT n_name, avg((l_extendedprice * (1 - l_discount))) AS revenue
FROM customer , orders , lineitem , supplier , nation , region
WHERE ((c_custkey = o_custkey) AND (l_orderkey = o_orderkey) AND (l_suppkey = s_suppkey) AND (c_nationkey = s_nationkey) AND (s_nationkey = n_nationkey) AND (n_regionkey = r_regionkey) AND (r_name = 'ASIA') AND (o_orderdate >= CAST('1994-01-01' AS date)) AND (o_orderdate < CAST('1995-01-01' AS date)))
GROUP BY n_name
ORDER BY revenue DESC
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q05`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'ASIA'), (2, 'EUROPE');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'JAPAN', 1), (2, 'CHINA', 1), (3, 'FRANCE', 2);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1994-03-01'), (2, 2, '1994-06-01'), (3, 3, '1994-06-01'), (4, 1, '1995-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount) VALUES
    (1, 1, 1, 100, 0.10),
    (1, 2, 2, 500, 0.00),
    (2, 1, 2, 200, 0.00),
    (3, 1, 3, 300, 0.00),
    (4, 1, 1, 400, 0.00);
```

Expected:

```text
('CHINA', 200)
('JAPAN', 90)
-- compared in this order
```

## 6e0e1ff7dca2

Set `tpch`, query `q05`, line 17: comparison, `= -> <=`

The change, in the query as DuckDB prints it:

```text
AND (s_nationkey = n_nationkey) AND (n_regionkey [-=-] {+<=+} r_regionkey) AND (r_name = 'ASIA') AND
```

Original query:

```text
   1  SELECT
   2      n_name,
   3      sum(l_extendedprice * (1 - l_discount)) AS revenue
   4  FROM
   5      customer,
   6      orders,
   7      lineitem,
   8      supplier,
   9      nation,
  10      region
  11  WHERE
  12      c_custkey = o_custkey
  13      AND l_orderkey = o_orderkey
  14      AND l_suppkey = s_suppkey
  15      AND c_nationkey = s_nationkey
  16      AND s_nationkey = n_nationkey
  17      AND n_regionkey = r_regionkey
  18      AND r_name = 'ASIA'
  19      AND o_orderdate >= CAST('1994-01-01' AS date)
  20      AND o_orderdate < CAST('1995-01-01' AS date)
  21  GROUP BY
  22      n_name
  23  ORDER BY
  24      revenue DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT n_name, sum((l_extendedprice * (1 - l_discount))) AS revenue
FROM customer , orders , lineitem , supplier , nation , region
WHERE ((c_custkey = o_custkey) AND (l_orderkey = o_orderkey) AND (l_suppkey = s_suppkey) AND (c_nationkey = s_nationkey) AND (s_nationkey = n_nationkey) AND (n_regionkey <= r_regionkey) AND (r_name = 'ASIA') AND (o_orderdate >= CAST('1994-01-01' AS date)) AND (o_orderdate < CAST('1995-01-01' AS date)))
GROUP BY n_name
ORDER BY revenue DESC
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q05`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'ASIA'), (2, 'EUROPE');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'JAPAN', 1), (2, 'CHINA', 1), (3, 'FRANCE', 2);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1994-03-01'), (2, 2, '1994-06-01'), (3, 3, '1994-06-01'), (4, 1, '1995-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount) VALUES
    (1, 1, 1, 100, 0.10),
    (1, 2, 2, 500, 0.00),
    (2, 1, 2, 200, 0.00),
    (3, 1, 3, 300, 0.00),
    (4, 1, 1, 400, 0.00);
```

Expected:

```text
('CHINA', 200)
('JAPAN', 90)
-- compared in this order
```

## 5b53690a1a33

Set `tpch`, query `q07`, line 8: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
l_year, sum(volume) AS revenue FROM (SELECT [--] {+DISTINCT+} n1.n_name AS supp_nation, n2.n_name AS cust_nation,
```

Original query:

```text
   1  SELECT
   2      supp_nation,
   3      cust_nation,
   4      l_year,
   5      sum(volume) AS revenue
   6  FROM (
   7      SELECT
   8          n1.n_name AS supp_nation,
   9          n2.n_name AS cust_nation,
  10          extract(year FROM l_shipdate) AS l_year,
  11          l_extendedprice * (1 - l_discount) AS volume
  12      FROM
  13          supplier,
  14          lineitem,
  15          orders,
  16          customer,
  17          nation n1,
  18          nation n2
  19      WHERE
  20          s_suppkey = l_suppkey
  21          AND o_orderkey = l_orderkey
  22          AND c_custkey = o_custkey
  23          AND s_nationkey = n1.n_nationkey
  24          AND c_nationkey = n2.n_nationkey
  25          AND ((n1.n_name = 'FRANCE'
  26                  AND n2.n_name = 'GERMANY')
  27              OR (n1.n_name = 'GERMANY'
  28                  AND n2.n_name = 'FRANCE'))
  29          AND l_shipdate BETWEEN CAST('1995-01-01' AS date)
  30          AND CAST('1996-12-31' AS date)) AS shipping
  31  GROUP BY
  32      supp_nation,
  33      cust_nation,
  34      l_year
  35  ORDER BY
  36      supp_nation,
  37      cust_nation,
  38      l_year
```

Mutant, as DuckDB prints it:

```sql
SELECT supp_nation, cust_nation, l_year, sum(volume) AS revenue
FROM (SELECT DISTINCT n1.n_name AS supp_nation, n2.n_name AS cust_nation, date_part('YEAR', l_shipdate) AS l_year, (l_extendedprice * (1 - l_discount)) AS volume
FROM supplier , lineitem , orders , customer , nation AS n1 , nation AS n2
WHERE ((s_suppkey = l_suppkey) AND (o_orderkey = l_orderkey) AND (c_custkey = o_custkey) AND (s_nationkey = n1.n_nationkey) AND (c_nationkey = n2.n_nationkey) AND (((n1.n_name = 'FRANCE') AND (n2.n_name = 'GERMANY')) OR ((n1.n_name = 'GERMANY') AND (n2.n_name = 'FRANCE'))) AND (l_shipdate BETWEEN CAST('1995-01-01' AS date) AND CAST('1996-12-31' AS date)))) AS shipping
GROUP BY supp_nation, cust_nation, l_year
ORDER BY supp_nation, cust_nation, l_year
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q07`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'GERMANY'), (3, 'SPAIN');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO orders (o_orderkey, o_custkey) VALUES (1, 2), (2, 1);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.10, '1995-05-01'),
    (1, 2, 1, 10, 0.00, '1995-07-01'),
    (1, 3, 1, 200, 0.00, '1996-05-01'),
    (1, 4, 2, 500, 0.00, '1995-05-01'),
    (1, 5, 3, 600, 0.00, '1995-05-01'),
    (2, 1, 2, 300, 0.50, '1995-06-01'),
    (2, 2, 2, 700, 0.00, '1997-01-01');
```

Expected:

```text
('FRANCE', 'GERMANY', 1995, 100)
('FRANCE', 'GERMANY', 1996, 200)
('GERMANY', 'FRANCE', 1995, 150)
-- compared in this order
```

## ff2f81b03c05

Set `tpch`, query `q07`, line 29: between, `BETWEEN excludes its lower bound`

The change, in the query as DuckDB prints it:

```text
'GERMANY') AND (n2.n_name = 'FRANCE'))) AND [-(l_shipdate BETWEEN CAST('1995-01-01' AS date) AND CAST('1996-12-31' AS date))))-] {+((l_shipdate > CAST('1995-01-01' AS date)) AND (l_shipdate <= CAST('1996-12-31' AS date)))))+} AS shipping GROUP BY supp_nation, cust_nation,
```

Original query:

```text
   1  SELECT
   2      supp_nation,
   3      cust_nation,
   4      l_year,
   5      sum(volume) AS revenue
   6  FROM (
   7      SELECT
   8          n1.n_name AS supp_nation,
   9          n2.n_name AS cust_nation,
  10          extract(year FROM l_shipdate) AS l_year,
  11          l_extendedprice * (1 - l_discount) AS volume
  12      FROM
  13          supplier,
  14          lineitem,
  15          orders,
  16          customer,
  17          nation n1,
  18          nation n2
  19      WHERE
  20          s_suppkey = l_suppkey
  21          AND o_orderkey = l_orderkey
  22          AND c_custkey = o_custkey
  23          AND s_nationkey = n1.n_nationkey
  24          AND c_nationkey = n2.n_nationkey
  25          AND ((n1.n_name = 'FRANCE'
  26                  AND n2.n_name = 'GERMANY')
  27              OR (n1.n_name = 'GERMANY'
  28                  AND n2.n_name = 'FRANCE'))
  29          AND l_shipdate BETWEEN CAST('1995-01-01' AS date)
  30          AND CAST('1996-12-31' AS date)) AS shipping
  31  GROUP BY
  32      supp_nation,
  33      cust_nation,
  34      l_year
  35  ORDER BY
  36      supp_nation,
  37      cust_nation,
  38      l_year
```

Mutant, as DuckDB prints it:

```sql
SELECT supp_nation, cust_nation, l_year, sum(volume) AS revenue
FROM (SELECT n1.n_name AS supp_nation, n2.n_name AS cust_nation, date_part('YEAR', l_shipdate) AS l_year, (l_extendedprice * (1 - l_discount)) AS volume
FROM supplier , lineitem , orders , customer , nation AS n1 , nation AS n2
WHERE ((s_suppkey = l_suppkey) AND (o_orderkey = l_orderkey) AND (c_custkey = o_custkey) AND (s_nationkey = n1.n_nationkey) AND (c_nationkey = n2.n_nationkey) AND (((n1.n_name = 'FRANCE') AND (n2.n_name = 'GERMANY')) OR ((n1.n_name = 'GERMANY') AND (n2.n_name = 'FRANCE'))) AND ((l_shipdate > CAST('1995-01-01' AS date)) AND (l_shipdate <= CAST('1996-12-31' AS date))))) AS shipping
GROUP BY supp_nation, cust_nation, l_year
ORDER BY supp_nation, cust_nation, l_year
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q07`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'GERMANY'), (3, 'SPAIN');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO orders (o_orderkey, o_custkey) VALUES (1, 2), (2, 1);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.10, '1995-05-01'),
    (1, 2, 1, 10, 0.00, '1995-07-01'),
    (1, 3, 1, 200, 0.00, '1996-05-01'),
    (1, 4, 2, 500, 0.00, '1995-05-01'),
    (1, 5, 3, 600, 0.00, '1995-05-01'),
    (2, 1, 2, 300, 0.50, '1995-06-01'),
    (2, 2, 2, 700, 0.00, '1997-01-01');
```

Expected:

```text
('FRANCE', 'GERMANY', 1995, 100)
('FRANCE', 'GERMANY', 1996, 200)
('GERMANY', 'FRANCE', 1995, 150)
-- compared in this order
```

## 12668f8b919b

Set `tpch`, query `q07`, line 37: order_drop, `drop ORDER BY key 2`

The change, in the query as DuckDB prints it:

```text
supp_nation, cust_nation, l_year ORDER BY supp_nation, [-cust_nation,-] {++} l_year
```

Original query:

```text
   1  SELECT
   2      supp_nation,
   3      cust_nation,
   4      l_year,
   5      sum(volume) AS revenue
   6  FROM (
   7      SELECT
   8          n1.n_name AS supp_nation,
   9          n2.n_name AS cust_nation,
  10          extract(year FROM l_shipdate) AS l_year,
  11          l_extendedprice * (1 - l_discount) AS volume
  12      FROM
  13          supplier,
  14          lineitem,
  15          orders,
  16          customer,
  17          nation n1,
  18          nation n2
  19      WHERE
  20          s_suppkey = l_suppkey
  21          AND o_orderkey = l_orderkey
  22          AND c_custkey = o_custkey
  23          AND s_nationkey = n1.n_nationkey
  24          AND c_nationkey = n2.n_nationkey
  25          AND ((n1.n_name = 'FRANCE'
  26                  AND n2.n_name = 'GERMANY')
  27              OR (n1.n_name = 'GERMANY'
  28                  AND n2.n_name = 'FRANCE'))
  29          AND l_shipdate BETWEEN CAST('1995-01-01' AS date)
  30          AND CAST('1996-12-31' AS date)) AS shipping
  31  GROUP BY
  32      supp_nation,
  33      cust_nation,
  34      l_year
  35  ORDER BY
  36      supp_nation,
  37      cust_nation,
  38      l_year
```

Mutant, as DuckDB prints it:

```sql
SELECT supp_nation, cust_nation, l_year, sum(volume) AS revenue
FROM (SELECT n1.n_name AS supp_nation, n2.n_name AS cust_nation, date_part('YEAR', l_shipdate) AS l_year, (l_extendedprice * (1 - l_discount)) AS volume
FROM supplier , lineitem , orders , customer , nation AS n1 , nation AS n2
WHERE ((s_suppkey = l_suppkey) AND (o_orderkey = l_orderkey) AND (c_custkey = o_custkey) AND (s_nationkey = n1.n_nationkey) AND (c_nationkey = n2.n_nationkey) AND (((n1.n_name = 'FRANCE') AND (n2.n_name = 'GERMANY')) OR ((n1.n_name = 'GERMANY') AND (n2.n_name = 'FRANCE'))) AND (l_shipdate BETWEEN CAST('1995-01-01' AS date) AND CAST('1996-12-31' AS date)))) AS shipping
GROUP BY supp_nation, cust_nation, l_year
ORDER BY supp_nation, l_year
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q07`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'GERMANY'), (3, 'SPAIN');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2), (3, 3);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO orders (o_orderkey, o_custkey) VALUES (1, 2), (2, 1);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.10, '1995-05-01'),
    (1, 2, 1, 10, 0.00, '1995-07-01'),
    (1, 3, 1, 200, 0.00, '1996-05-01'),
    (1, 4, 2, 500, 0.00, '1995-05-01'),
    (1, 5, 3, 600, 0.00, '1995-05-01'),
    (2, 1, 2, 300, 0.50, '1995-06-01'),
    (2, 2, 2, 700, 0.00, '1997-01-01');
```

Expected:

```text
('FRANCE', 'GERMANY', 1995, 100)
('FRANCE', 'GERMANY', 1996, 200)
('GERMANY', 'FRANCE', 1995, 150)
-- compared in this order
```

## 98a39e4a5199

Set `tpch`, query `q08`, line 11: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
/ sum(volume)) AS mkt_share FROM (SELECT [--] {+DISTINCT+} date_part('YEAR', o_orderdate) AS o_year, (l_extendedprice *
```

Original query:

```text
   1  SELECT
   2      o_year,
   3      sum(
   4          CASE WHEN nation = 'BRAZIL' THEN
   5              volume
   6          ELSE
   7              0
   8          END) / sum(volume) AS mkt_share
   9  FROM (
  10      SELECT
  11          extract(year FROM o_orderdate) AS o_year,
  12          l_extendedprice * (1 - l_discount) AS volume,
  13          n2.n_name AS nation
  14      FROM
  15          part,
  16          supplier,
  17          lineitem,
  18          orders,
  19          customer,
  20          nation n1,
  21          nation n2,
  22          region
  23      WHERE
  24          p_partkey = l_partkey
  25          AND s_suppkey = l_suppkey
  26          AND l_orderkey = o_orderkey
  27          AND o_custkey = c_custkey
  28          AND c_nationkey = n1.n_nationkey
  29          AND n1.n_regionkey = r_regionkey
  30          AND r_name = 'AMERICA'
  31          AND s_nationkey = n2.n_nationkey
  32          AND o_orderdate BETWEEN CAST('1995-01-01' AS date)
  33          AND CAST('1996-12-31' AS date)
  34          AND p_type = 'ECONOMY ANODIZED STEEL') AS all_nations
  35  GROUP BY
  36      o_year
  37  ORDER BY
  38      o_year
```

Mutant, as DuckDB prints it:

```sql
SELECT o_year, (sum(CASE  WHEN ((nation = 'BRAZIL')) THEN (volume) ELSE 0 END) / sum(volume)) AS mkt_share
FROM (SELECT DISTINCT date_part('YEAR', o_orderdate) AS o_year, (l_extendedprice * (1 - l_discount)) AS volume, n2.n_name AS nation
FROM part , supplier , lineitem , orders , customer , nation AS n1 , nation AS n2 , region
WHERE ((p_partkey = l_partkey) AND (s_suppkey = l_suppkey) AND (l_orderkey = o_orderkey) AND (o_custkey = c_custkey) AND (c_nationkey = n1.n_nationkey) AND (n1.n_regionkey = r_regionkey) AND (r_name = 'AMERICA') AND (s_nationkey = n2.n_nationkey) AND (o_orderdate BETWEEN CAST('1995-01-01' AS date) AND CAST('1996-12-31' AS date)) AND (p_type = 'ECONOMY ANODIZED STEEL'))) AS all_nations
GROUP BY o_year
ORDER BY o_year
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q08`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'AMERICA'), (2, 'EUROPE');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'BRAZIL', 1), (2, 'CANADA', 1), (3, 'FRANCE', 2);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 2), (2, 3);
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO part (p_partkey, p_type) VALUES
    (1, 'ECONOMY ANODIZED STEEL'), (2, 'ECONOMY ANODIZED TIN');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1995-06-01'), (2, 1, '1996-06-01'), (3, 2, '1995-06-01'), (4, 1, '1997-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_extendedprice, l_discount)
VALUES
    (1, 1, 1, 1, 100, 0.00),
    (1, 2, 1, 2, 300, 0.00),
    (1, 3, 2, 1, 999, 0.00),
    (2, 1, 1, 1, 200, 0.50),
    (2, 2, 1, 2, 100, 0.00),
    (3, 1, 1, 1, 500, 0.00),
    (4, 1, 1, 1, 500, 0.00);
```

Expected:

```text
(1995, 0.25)
(1996, 0.5)
-- compared in this order
```

## 60cff90db272

Set `tpch`, query `q08`, line 32: between, `BETWEEN excludes its lower bound`

The change, in the query as DuckDB prints it:

```text
'AMERICA') AND (s_nationkey = n2.n_nationkey) AND [-(o_orderdate BETWEEN CAST('1995-01-01' AS date) AND CAST('1996-12-31' AS date))-] {+((o_orderdate > CAST('1995-01-01' AS date)) AND (o_orderdate <= CAST('1996-12-31' AS date)))+} AND (p_type = 'ECONOMY ANODIZED STEEL')))
```

Original query:

```text
   1  SELECT
   2      o_year,
   3      sum(
   4          CASE WHEN nation = 'BRAZIL' THEN
   5              volume
   6          ELSE
   7              0
   8          END) / sum(volume) AS mkt_share
   9  FROM (
  10      SELECT
  11          extract(year FROM o_orderdate) AS o_year,
  12          l_extendedprice * (1 - l_discount) AS volume,
  13          n2.n_name AS nation
  14      FROM
  15          part,
  16          supplier,
  17          lineitem,
  18          orders,
  19          customer,
  20          nation n1,
  21          nation n2,
  22          region
  23      WHERE
  24          p_partkey = l_partkey
  25          AND s_suppkey = l_suppkey
  26          AND l_orderkey = o_orderkey
  27          AND o_custkey = c_custkey
  28          AND c_nationkey = n1.n_nationkey
  29          AND n1.n_regionkey = r_regionkey
  30          AND r_name = 'AMERICA'
  31          AND s_nationkey = n2.n_nationkey
  32          AND o_orderdate BETWEEN CAST('1995-01-01' AS date)
  33          AND CAST('1996-12-31' AS date)
  34          AND p_type = 'ECONOMY ANODIZED STEEL') AS all_nations
  35  GROUP BY
  36      o_year
  37  ORDER BY
  38      o_year
```

Mutant, as DuckDB prints it:

```sql
SELECT o_year, (sum(CASE  WHEN ((nation = 'BRAZIL')) THEN (volume) ELSE 0 END) / sum(volume)) AS mkt_share
FROM (SELECT date_part('YEAR', o_orderdate) AS o_year, (l_extendedprice * (1 - l_discount)) AS volume, n2.n_name AS nation
FROM part , supplier , lineitem , orders , customer , nation AS n1 , nation AS n2 , region
WHERE ((p_partkey = l_partkey) AND (s_suppkey = l_suppkey) AND (l_orderkey = o_orderkey) AND (o_custkey = c_custkey) AND (c_nationkey = n1.n_nationkey) AND (n1.n_regionkey = r_regionkey) AND (r_name = 'AMERICA') AND (s_nationkey = n2.n_nationkey) AND ((o_orderdate > CAST('1995-01-01' AS date)) AND (o_orderdate <= CAST('1996-12-31' AS date))) AND (p_type = 'ECONOMY ANODIZED STEEL'))) AS all_nations
GROUP BY o_year
ORDER BY o_year
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q08`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'AMERICA'), (2, 'EUROPE');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'BRAZIL', 1), (2, 'CANADA', 1), (3, 'FRANCE', 2);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 2), (2, 3);
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO part (p_partkey, p_type) VALUES
    (1, 'ECONOMY ANODIZED STEEL'), (2, 'ECONOMY ANODIZED TIN');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1995-06-01'), (2, 1, '1996-06-01'), (3, 2, '1995-06-01'), (4, 1, '1997-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_extendedprice, l_discount)
VALUES
    (1, 1, 1, 1, 100, 0.00),
    (1, 2, 1, 2, 300, 0.00),
    (1, 3, 2, 1, 999, 0.00),
    (2, 1, 1, 1, 200, 0.50),
    (2, 2, 1, 2, 100, 0.00),
    (3, 1, 1, 1, 500, 0.00),
    (4, 1, 1, 1, 500, 0.00);
```

Expected:

```text
(1995, 0.25)
(1996, 0.5)
-- compared in this order
```

## 61a2b6487bad

Set `tpch`, query `q08`, line 32: between, `BETWEEN excludes its upper bound`

The change, in the query as DuckDB prints it:

```text
'AMERICA') AND (s_nationkey = n2.n_nationkey) AND [-(o_orderdate BETWEEN CAST('1995-01-01' AS date) AND CAST('1996-12-31' AS date))-] {+((o_orderdate >= CAST('1995-01-01' AS date)) AND (o_orderdate < CAST('1996-12-31' AS date)))+} AND (p_type = 'ECONOMY ANODIZED STEEL')))
```

Original query:

```text
   1  SELECT
   2      o_year,
   3      sum(
   4          CASE WHEN nation = 'BRAZIL' THEN
   5              volume
   6          ELSE
   7              0
   8          END) / sum(volume) AS mkt_share
   9  FROM (
  10      SELECT
  11          extract(year FROM o_orderdate) AS o_year,
  12          l_extendedprice * (1 - l_discount) AS volume,
  13          n2.n_name AS nation
  14      FROM
  15          part,
  16          supplier,
  17          lineitem,
  18          orders,
  19          customer,
  20          nation n1,
  21          nation n2,
  22          region
  23      WHERE
  24          p_partkey = l_partkey
  25          AND s_suppkey = l_suppkey
  26          AND l_orderkey = o_orderkey
  27          AND o_custkey = c_custkey
  28          AND c_nationkey = n1.n_nationkey
  29          AND n1.n_regionkey = r_regionkey
  30          AND r_name = 'AMERICA'
  31          AND s_nationkey = n2.n_nationkey
  32          AND o_orderdate BETWEEN CAST('1995-01-01' AS date)
  33          AND CAST('1996-12-31' AS date)
  34          AND p_type = 'ECONOMY ANODIZED STEEL') AS all_nations
  35  GROUP BY
  36      o_year
  37  ORDER BY
  38      o_year
```

Mutant, as DuckDB prints it:

```sql
SELECT o_year, (sum(CASE  WHEN ((nation = 'BRAZIL')) THEN (volume) ELSE 0 END) / sum(volume)) AS mkt_share
FROM (SELECT date_part('YEAR', o_orderdate) AS o_year, (l_extendedprice * (1 - l_discount)) AS volume, n2.n_name AS nation
FROM part , supplier , lineitem , orders , customer , nation AS n1 , nation AS n2 , region
WHERE ((p_partkey = l_partkey) AND (s_suppkey = l_suppkey) AND (l_orderkey = o_orderkey) AND (o_custkey = c_custkey) AND (c_nationkey = n1.n_nationkey) AND (n1.n_regionkey = r_regionkey) AND (r_name = 'AMERICA') AND (s_nationkey = n2.n_nationkey) AND ((o_orderdate >= CAST('1995-01-01' AS date)) AND (o_orderdate < CAST('1996-12-31' AS date))) AND (p_type = 'ECONOMY ANODIZED STEEL'))) AS all_nations
GROUP BY o_year
ORDER BY o_year
```

Tables:

```sql
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name VARCHAR NOT NULL DEFAULT '',
    r_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q08`, fixtures:

```sql
INSERT INTO region (r_regionkey, r_name) VALUES (1, 'AMERICA'), (2, 'EUROPE');
INSERT INTO nation (n_nationkey, n_name, n_regionkey) VALUES
    (1, 'BRAZIL', 1), (2, 'CANADA', 1), (3, 'FRANCE', 2);
INSERT INTO customer (c_custkey, c_nationkey) VALUES (1, 2), (2, 3);
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO part (p_partkey, p_type) VALUES
    (1, 'ECONOMY ANODIZED STEEL'), (2, 'ECONOMY ANODIZED TIN');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1995-06-01'), (2, 1, '1996-06-01'), (3, 2, '1995-06-01'), (4, 1, '1997-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_extendedprice, l_discount)
VALUES
    (1, 1, 1, 1, 100, 0.00),
    (1, 2, 1, 2, 300, 0.00),
    (1, 3, 2, 1, 999, 0.00),
    (2, 1, 1, 1, 200, 0.50),
    (2, 2, 1, 2, 100, 0.00),
    (3, 1, 1, 1, 500, 0.00),
    (4, 1, 1, 1, 500, 0.00);
```

Expected:

```text
(1995, 0.25)
(1996, 0.5)
-- compared in this order
```

## 75ce1546148d

Set `tpch`, query `q09`, line 7: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
o_year, sum(amount) AS sum_profit FROM (SELECT [--] {+DISTINCT+} n_name AS nation, date_part('YEAR', o_orderdate) AS
```

Original query:

```text
   1  SELECT
   2      nation,
   3      o_year,
   4      sum(amount) AS sum_profit
   5  FROM (
   6      SELECT
   7          n_name AS nation,
   8          extract(year FROM o_orderdate) AS o_year,
   9          l_extendedprice * (1 - l_discount) - ps_supplycost * l_quantity AS amount
  10      FROM
  11          part,
  12          supplier,
  13          lineitem,
  14          partsupp,
  15          orders,
  16          nation
  17      WHERE
  18          s_suppkey = l_suppkey
  19          AND ps_suppkey = l_suppkey
  20          AND ps_partkey = l_partkey
  21          AND p_partkey = l_partkey
  22          AND o_orderkey = l_orderkey
  23          AND s_nationkey = n_nationkey
  24          AND p_name LIKE '%green%') AS profit
  25  GROUP BY
  26      nation,
  27      o_year
  28  ORDER BY
  29      nation,
  30      o_year DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT nation, o_year, sum(amount) AS sum_profit
FROM (SELECT DISTINCT n_name AS nation, date_part('YEAR', o_orderdate) AS o_year, ((l_extendedprice * (1 - l_discount)) - (ps_supplycost * l_quantity)) AS amount
FROM part , supplier , lineitem , partsupp , orders , nation
WHERE ((s_suppkey = l_suppkey) AND (ps_suppkey = l_suppkey) AND (ps_partkey = l_partkey) AND (p_partkey = l_partkey) AND (o_orderkey = l_orderkey) AND (s_nationkey = n_nationkey) AND (p_name ~~ '%green%'))) AS profit
GROUP BY nation, o_year
ORDER BY nation, o_year DESC
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q09`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'JAPAN');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO part (p_partkey, p_name) VALUES (1, 'dark green lace'), (2, 'dark red lace');
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_supplycost) VALUES (1, 1, 2), (1, 2, 3), (2, 1, 1);
INSERT INTO orders (o_orderkey, o_orderdate) VALUES (1, '1995-06-01'), (2, '1996-06-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_quantity, l_extendedprice,
                      l_discount) VALUES
    (1, 1, 1, 1, 10, 100, 0.10),
    (1, 2, 1, 1, 1, 12, 0.00),
    (1, 3, 1, 2, 5, 50, 0.00),
    (1, 4, 2, 1, 1, 500, 0.00),
    (2, 1, 1, 1, 1, 10, 0.00);
```

Expected:

```text
('FRANCE', 1996, 8)
('FRANCE', 1995, 80)
('JAPAN', 1995, 35)
-- compared in this order
```

## 329184011b17

Set `tpch`, query `q09`, line 20: comparison, `= -> <=`

The change, in the query as DuckDB prints it:

```text
AND (ps_suppkey = l_suppkey) AND (ps_partkey [-=-] {+<=+} l_partkey) AND (p_partkey = l_partkey) AND
```

Original query:

```text
   1  SELECT
   2      nation,
   3      o_year,
   4      sum(amount) AS sum_profit
   5  FROM (
   6      SELECT
   7          n_name AS nation,
   8          extract(year FROM o_orderdate) AS o_year,
   9          l_extendedprice * (1 - l_discount) - ps_supplycost * l_quantity AS amount
  10      FROM
  11          part,
  12          supplier,
  13          lineitem,
  14          partsupp,
  15          orders,
  16          nation
  17      WHERE
  18          s_suppkey = l_suppkey
  19          AND ps_suppkey = l_suppkey
  20          AND ps_partkey = l_partkey
  21          AND p_partkey = l_partkey
  22          AND o_orderkey = l_orderkey
  23          AND s_nationkey = n_nationkey
  24          AND p_name LIKE '%green%') AS profit
  25  GROUP BY
  26      nation,
  27      o_year
  28  ORDER BY
  29      nation,
  30      o_year DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT nation, o_year, sum(amount) AS sum_profit
FROM (SELECT n_name AS nation, date_part('YEAR', o_orderdate) AS o_year, ((l_extendedprice * (1 - l_discount)) - (ps_supplycost * l_quantity)) AS amount
FROM part , supplier , lineitem , partsupp , orders , nation
WHERE ((s_suppkey = l_suppkey) AND (ps_suppkey = l_suppkey) AND (ps_partkey <= l_partkey) AND (p_partkey = l_partkey) AND (o_orderkey = l_orderkey) AND (s_nationkey = n_nationkey) AND (p_name ~~ '%green%'))) AS profit
GROUP BY nation, o_year
ORDER BY nation, o_year DESC
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q09`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'JAPAN');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO part (p_partkey, p_name) VALUES (1, 'dark green lace'), (2, 'dark red lace');
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_supplycost) VALUES (1, 1, 2), (1, 2, 3), (2, 1, 1);
INSERT INTO orders (o_orderkey, o_orderdate) VALUES (1, '1995-06-01'), (2, '1996-06-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_quantity, l_extendedprice,
                      l_discount) VALUES
    (1, 1, 1, 1, 10, 100, 0.10),
    (1, 2, 1, 1, 1, 12, 0.00),
    (1, 3, 1, 2, 5, 50, 0.00),
    (1, 4, 2, 1, 1, 500, 0.00),
    (2, 1, 1, 1, 1, 10, 0.00);
```

Expected:

```text
('FRANCE', 1996, 8)
('FRANCE', 1995, 80)
('JAPAN', 1995, 35)
-- compared in this order
```

## 9621be11698f

Set `tpch`, query `q09`, line 29: order_drop, `drop ORDER BY key 1`

The change, in the query as DuckDB prints it:

```text
GROUP BY nation, o_year ORDER BY [-nation,-] {++} o_year DESC
```

Original query:

```text
   1  SELECT
   2      nation,
   3      o_year,
   4      sum(amount) AS sum_profit
   5  FROM (
   6      SELECT
   7          n_name AS nation,
   8          extract(year FROM o_orderdate) AS o_year,
   9          l_extendedprice * (1 - l_discount) - ps_supplycost * l_quantity AS amount
  10      FROM
  11          part,
  12          supplier,
  13          lineitem,
  14          partsupp,
  15          orders,
  16          nation
  17      WHERE
  18          s_suppkey = l_suppkey
  19          AND ps_suppkey = l_suppkey
  20          AND ps_partkey = l_partkey
  21          AND p_partkey = l_partkey
  22          AND o_orderkey = l_orderkey
  23          AND s_nationkey = n_nationkey
  24          AND p_name LIKE '%green%') AS profit
  25  GROUP BY
  26      nation,
  27      o_year
  28  ORDER BY
  29      nation,
  30      o_year DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT nation, o_year, sum(amount) AS sum_profit
FROM (SELECT n_name AS nation, date_part('YEAR', o_orderdate) AS o_year, ((l_extendedprice * (1 - l_discount)) - (ps_supplycost * l_quantity)) AS amount
FROM part , supplier , lineitem , partsupp , orders , nation
WHERE ((s_suppkey = l_suppkey) AND (ps_suppkey = l_suppkey) AND (ps_partkey = l_partkey) AND (p_partkey = l_partkey) AND (o_orderkey = l_orderkey) AND (s_nationkey = n_nationkey) AND (p_name ~~ '%green%'))) AS profit
GROUP BY nation, o_year
ORDER BY o_year DESC
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q09`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'JAPAN');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 2);
INSERT INTO part (p_partkey, p_name) VALUES (1, 'dark green lace'), (2, 'dark red lace');
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_supplycost) VALUES (1, 1, 2), (1, 2, 3), (2, 1, 1);
INSERT INTO orders (o_orderkey, o_orderdate) VALUES (1, '1995-06-01'), (2, '1996-06-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_quantity, l_extendedprice,
                      l_discount) VALUES
    (1, 1, 1, 1, 10, 100, 0.10),
    (1, 2, 1, 1, 1, 12, 0.00),
    (1, 3, 1, 2, 5, 50, 0.00),
    (1, 4, 2, 1, 1, 500, 0.00),
    (2, 1, 1, 1, 1, 10, 0.00);
```

Expected:

```text
('FRANCE', 1996, 8)
('FRANCE', 1995, 80)
('JAPAN', 1995, 35)
-- compared in this order
```

## a4b665aaf056

Set `tpch`, query `q10`, line 18: filter_drop, `drop condition 3 of 6`

The change, in the query as DuckDB prints it:

```text
AND (l_orderkey = o_orderkey) AND (o_orderdate [->= CAST('1993-10-01' AS date)) AND (o_orderdate-] {++} < CAST('1994-01-01' AS date)) AND (l_returnflag
```

Original query:

```text
   1  SELECT
   2      c_custkey,
   3      c_name,
   4      sum(l_extendedprice * (1 - l_discount)) AS revenue,
   5      c_acctbal,
   6      n_name,
   7      c_address,
   8      c_phone,
   9      c_comment
  10  FROM
  11      customer,
  12      orders,
  13      lineitem,
  14      nation
  15  WHERE
  16      c_custkey = o_custkey
  17      AND l_orderkey = o_orderkey
  18      AND o_orderdate >= CAST('1993-10-01' AS date)
  19      AND o_orderdate < CAST('1994-01-01' AS date)
  20      AND l_returnflag = 'R'
  21      AND c_nationkey = n_nationkey
  22  GROUP BY
  23      c_custkey,
  24      c_name,
  25      c_acctbal,
  26      c_phone,
  27      n_name,
  28      c_address,
  29      c_comment
  30  ORDER BY
  31      revenue DESC
  32  LIMIT 20
```

Mutant, as DuckDB prints it:

```sql
SELECT c_custkey, c_name, sum((l_extendedprice * (1 - l_discount))) AS revenue, c_acctbal, n_name, c_address, c_phone, c_comment
FROM customer , orders , lineitem , nation
WHERE ((c_custkey = o_custkey) AND (l_orderkey = o_orderkey) AND (o_orderdate < CAST('1994-01-01' AS date)) AND (l_returnflag = 'R') AND (c_nationkey = n_nationkey))
GROUP BY c_custkey, c_name, c_acctbal, c_phone, n_name, c_address, c_comment
ORDER BY revenue DESC
LIMIT 20
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q10`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'JAPAN');
INSERT INTO customer (c_custkey, c_name, c_address, c_nationkey, c_phone, c_acctbal, c_comment)
VALUES
    (1, 'Ann', 'Rue 1', 1, '16-1', 11, 'first'),
    (2, 'Bob', 'Dori 2', 2, '22-2', 22, 'second');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1993-10-15'), (2, 2, '1993-12-01'), (3, 1, '1994-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_extendedprice, l_discount, l_returnflag) VALUES
    (1, 1, 100, 0.10, 'R'),
    (1, 2, 10, 0.00, 'R'),
    (1, 3, 500, 0.00, 'N'),
    (2, 1, 300, 0.50, 'R'),
    (3, 1, 600, 0.00, 'R');
```

Expected:

```text
(2, 'Bob', 150, 22, 'JAPAN', 'Dori 2', '22-2', 'second')
(1, 'Ann', 100, 11, 'FRANCE', 'Rue 1', '16-1', 'first')
-- compared in this order
```

## ab62f7cc83bc

Set `tpch`, query `q10`, line 20: comparison, `= -> >=`

The change, in the query as DuckDB prints it:

```text
< CAST('1994-01-01' AS date)) AND (l_returnflag [-=-] {+>=+} 'R') AND (c_nationkey = n_nationkey)) GROUP
```

Original query:

```text
   1  SELECT
   2      c_custkey,
   3      c_name,
   4      sum(l_extendedprice * (1 - l_discount)) AS revenue,
   5      c_acctbal,
   6      n_name,
   7      c_address,
   8      c_phone,
   9      c_comment
  10  FROM
  11      customer,
  12      orders,
  13      lineitem,
  14      nation
  15  WHERE
  16      c_custkey = o_custkey
  17      AND l_orderkey = o_orderkey
  18      AND o_orderdate >= CAST('1993-10-01' AS date)
  19      AND o_orderdate < CAST('1994-01-01' AS date)
  20      AND l_returnflag = 'R'
  21      AND c_nationkey = n_nationkey
  22  GROUP BY
  23      c_custkey,
  24      c_name,
  25      c_acctbal,
  26      c_phone,
  27      n_name,
  28      c_address,
  29      c_comment
  30  ORDER BY
  31      revenue DESC
  32  LIMIT 20
```

Mutant, as DuckDB prints it:

```sql
SELECT c_custkey, c_name, sum((l_extendedprice * (1 - l_discount))) AS revenue, c_acctbal, n_name, c_address, c_phone, c_comment
FROM customer , orders , lineitem , nation
WHERE ((c_custkey = o_custkey) AND (l_orderkey = o_orderkey) AND (o_orderdate >= CAST('1993-10-01' AS date)) AND (o_orderdate < CAST('1994-01-01' AS date)) AND (l_returnflag >= 'R') AND (c_nationkey = n_nationkey))
GROUP BY c_custkey, c_name, c_acctbal, c_phone, n_name, c_address, c_comment
ORDER BY revenue DESC
LIMIT 20
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q10`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'FRANCE'), (2, 'JAPAN');
INSERT INTO customer (c_custkey, c_name, c_address, c_nationkey, c_phone, c_acctbal, c_comment)
VALUES
    (1, 'Ann', 'Rue 1', 1, '16-1', 11, 'first'),
    (2, 'Bob', 'Dori 2', 2, '22-2', 22, 'second');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate) VALUES
    (1, 1, '1993-10-15'), (2, 2, '1993-12-01'), (3, 1, '1994-01-01');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_extendedprice, l_discount, l_returnflag) VALUES
    (1, 1, 100, 0.10, 'R'),
    (1, 2, 10, 0.00, 'R'),
    (1, 3, 500, 0.00, 'N'),
    (2, 1, 300, 0.50, 'R'),
    (3, 1, 600, 0.00, 'R');
```

Expected:

```text
(2, 'Bob', 150, 22, 'JAPAN', 'Dori 2', '22-2', 'second')
(1, 'Ann', 100, 11, 'FRANCE', 'Rue 1', '16-1', 'first')
-- compared in this order
```

## 7f8a9b821e7d

Set `tpch`, query `q11`, line 15: aggregate, `sum() -> avg()`

The change, in the query as DuckDB prints it:

```text
= 'GERMANY')) GROUP BY ps_partkey HAVING [-(sum((ps_supplycost-] {+(avg((ps_supplycost+} * ps_availqty)) > (SELECT (sum((ps_supplycost *
```

Original query:

```text
   1  SELECT
   2      ps_partkey,
   3      sum(ps_supplycost * ps_availqty) AS value
   4  FROM
   5      partsupp,
   6      supplier,
   7      nation
   8  WHERE
   9      ps_suppkey = s_suppkey
  10      AND s_nationkey = n_nationkey
  11      AND n_name = 'GERMANY'
  12  GROUP BY
  13      ps_partkey
  14  HAVING
  15      sum(ps_supplycost * ps_availqty) > (
  16          SELECT
  17              sum(ps_supplycost * ps_availqty) * 0.0001000000
  18          FROM
  19              partsupp,
  20              supplier,
  21              nation
  22          WHERE
  23              ps_suppkey = s_suppkey
  24              AND s_nationkey = n_nationkey
  25              AND n_name = 'GERMANY')
  26  ORDER BY
  27      value DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT ps_partkey, sum((ps_supplycost * ps_availqty)) AS "value"
FROM partsupp , supplier , nation
WHERE ((ps_suppkey = s_suppkey) AND (s_nationkey = n_nationkey) AND (n_name = 'GERMANY'))
GROUP BY ps_partkey
HAVING (avg((ps_supplycost * ps_availqty)) > (SELECT (sum((ps_supplycost * ps_availqty)) * 0.0001000000)
FROM partsupp , supplier , nation
WHERE ((ps_suppkey = s_suppkey) AND (s_nationkey = n_nationkey) AND (n_name = 'GERMANY'))))
ORDER BY "value" DESC
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q11`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'GERMANY'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 1), (3, 2);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty, ps_supplycost) VALUES
    (10, 1, 100, 2), (10, 2, 50, 1), (11, 1, 10, 10), (12, 2, 1, 0.01), (13, 3, 100, 100);
```

Expected:

```text
(10, 250)
(11, 100)
-- compared in this order
```

## 28f480ee47d6

Set `tpch`, query `q11`, line 23: logic, `AND -> OR`

The change, in the query as DuckDB prints it:

```text
, nation WHERE ((ps_suppkey = s_suppkey) [-AND (s_nationkey = n_nationkey) AND-] {+OR (s_nationkey = n_nationkey) OR+} (n_name = 'GERMANY')))) ORDER BY "value"
```

Original query:

```text
   1  SELECT
   2      ps_partkey,
   3      sum(ps_supplycost * ps_availqty) AS value
   4  FROM
   5      partsupp,
   6      supplier,
   7      nation
   8  WHERE
   9      ps_suppkey = s_suppkey
  10      AND s_nationkey = n_nationkey
  11      AND n_name = 'GERMANY'
  12  GROUP BY
  13      ps_partkey
  14  HAVING
  15      sum(ps_supplycost * ps_availqty) > (
  16          SELECT
  17              sum(ps_supplycost * ps_availqty) * 0.0001000000
  18          FROM
  19              partsupp,
  20              supplier,
  21              nation
  22          WHERE
  23              ps_suppkey = s_suppkey
  24              AND s_nationkey = n_nationkey
  25              AND n_name = 'GERMANY')
  26  ORDER BY
  27      value DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT ps_partkey, sum((ps_supplycost * ps_availqty)) AS "value"
FROM partsupp , supplier , nation
WHERE ((ps_suppkey = s_suppkey) AND (s_nationkey = n_nationkey) AND (n_name = 'GERMANY'))
GROUP BY ps_partkey
HAVING (sum((ps_supplycost * ps_availqty)) > (SELECT (sum((ps_supplycost * ps_availqty)) * 0.0001000000)
FROM partsupp , supplier , nation
WHERE ((ps_suppkey = s_suppkey) OR (s_nationkey = n_nationkey) OR (n_name = 'GERMANY'))))
ORDER BY "value" DESC
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q11`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'GERMANY'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 1), (3, 2);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty, ps_supplycost) VALUES
    (10, 1, 100, 2), (10, 2, 50, 1), (11, 1, 10, 10), (12, 2, 1, 0.01), (13, 3, 100, 100);
```

Expected:

```text
(10, 250)
(11, 100)
-- compared in this order
```

## a5b33c121eda

Set `tpch`, query `q11`, line 23: filter_drop, `drop condition 1 of 3`

The change, in the query as DuckDB prints it:

```text
partsupp , supplier , nation WHERE [-((ps_suppkey = s_suppkey) AND (s_nationkey-] {+((s_nationkey+} = n_nationkey) AND (n_name = 'GERMANY'))))
```

Original query:

```text
   1  SELECT
   2      ps_partkey,
   3      sum(ps_supplycost * ps_availqty) AS value
   4  FROM
   5      partsupp,
   6      supplier,
   7      nation
   8  WHERE
   9      ps_suppkey = s_suppkey
  10      AND s_nationkey = n_nationkey
  11      AND n_name = 'GERMANY'
  12  GROUP BY
  13      ps_partkey
  14  HAVING
  15      sum(ps_supplycost * ps_availqty) > (
  16          SELECT
  17              sum(ps_supplycost * ps_availqty) * 0.0001000000
  18          FROM
  19              partsupp,
  20              supplier,
  21              nation
  22          WHERE
  23              ps_suppkey = s_suppkey
  24              AND s_nationkey = n_nationkey
  25              AND n_name = 'GERMANY')
  26  ORDER BY
  27      value DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT ps_partkey, sum((ps_supplycost * ps_availqty)) AS "value"
FROM partsupp , supplier , nation
WHERE ((ps_suppkey = s_suppkey) AND (s_nationkey = n_nationkey) AND (n_name = 'GERMANY'))
GROUP BY ps_partkey
HAVING (sum((ps_supplycost * ps_availqty)) > (SELECT (sum((ps_supplycost * ps_availqty)) * 0.0001000000)
FROM partsupp , supplier , nation
WHERE ((s_nationkey = n_nationkey) AND (n_name = 'GERMANY'))))
ORDER BY "value" DESC
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q11`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'GERMANY'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 1), (3, 2);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty, ps_supplycost) VALUES
    (10, 1, 100, 2), (10, 2, 50, 1), (11, 1, 10, 10), (12, 2, 1, 0.01), (13, 3, 100, 100);
```

Expected:

```text
(10, 250)
(11, 100)
-- compared in this order
```

## d3c4fdb1d046

Set `tpch`, query `q12`, line 5: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
WHEN (((o_orderpriority = '1-URGENT') OR (o_orderpriority [-=-] {+IS NOT DISTINCT FROM+} '2-HIGH'))) THEN (1) ELSE 0 END)
```

Original query:

```text
   1  SELECT
   2      l_shipmode,
   3      sum(
   4          CASE WHEN o_orderpriority = '1-URGENT'
   5              OR o_orderpriority = '2-HIGH' THEN
   6              1
   7          ELSE
   8              0
   9          END) AS high_line_count,
  10      sum(
  11          CASE WHEN o_orderpriority <> '1-URGENT'
  12              AND o_orderpriority <> '2-HIGH' THEN
  13              1
  14          ELSE
  15              0
  16          END) AS low_line_count
  17  FROM
  18      orders,
  19      lineitem
  20  WHERE
  21      o_orderkey = l_orderkey
  22      AND l_shipmode IN ('MAIL', 'SHIP')
  23      AND l_commitdate < l_receiptdate
  24      AND l_shipdate < l_commitdate
  25      AND l_receiptdate >= CAST('1994-01-01' AS date)
  26      AND l_receiptdate < CAST('1995-01-01' AS date)
  27  GROUP BY
  28      l_shipmode
  29  ORDER BY
  30      l_shipmode
```

Mutant, as DuckDB prints it:

```sql
SELECT l_shipmode, sum(CASE  WHEN (((o_orderpriority = '1-URGENT') OR (o_orderpriority IS NOT DISTINCT
FROM '2-HIGH'))) THEN (1) ELSE 0 END) AS high_line_count, sum(CASE  WHEN (((o_orderpriority != '1-URGENT') AND (o_orderpriority != '2-HIGH'))) THEN (1) ELSE 0 END) AS low_line_count
FROM orders , lineitem
WHERE ((o_orderkey = l_orderkey) AND (l_shipmode IN ('MAIL', 'SHIP')) AND (l_commitdate < l_receiptdate) AND (l_shipdate < l_commitdate) AND (l_receiptdate >= CAST('1994-01-01' AS date)) AND (l_receiptdate < CAST('1995-01-01' AS date)))
GROUP BY l_shipmode
ORDER BY l_shipmode
```

Tables:

```sql
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q12`, fixtures:

```sql
INSERT INTO orders (o_orderkey, o_orderpriority) VALUES
    (1, '1-URGENT'), (2, '2-HIGH'), (3, '3-MEDIUM');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_shipmode, l_shipdate, l_commitdate, l_receiptdate)
VALUES
    (1, 1, 'MAIL', '1994-02-01', '1994-02-10', '1994-02-20'),
    (2, 1, 'MAIL', '1994-02-01', '1994-02-10', '1994-02-20'),
    (3, 1, 'MAIL', '1994-02-01', '1994-02-10', '1994-02-20'),
    (3, 2, 'SHIP', '1994-02-01', '1994-02-10', '1994-02-20'),
    (1, 2, 'AIR', '1994-02-01', '1994-02-10', '1994-02-20'),
    (1, 3, 'SHIP', '1994-02-01', '1994-02-20', '1994-02-10'),
    (1, 4, 'SHIP', '1994-02-15', '1994-02-10', '1994-02-20'),
    (2, 2, 'SHIP', '1994-12-01', '1994-12-10', '1995-01-05');
```

Expected:

```text
('MAIL', 2, 1)
('SHIP', 0, 1)
-- compared in this order
```

## 1c5c8d703bf1

Set `tpch`, query `q12`, line 23: comparison, `< -> <=`

The change, in the query as DuckDB prints it:

```text
(l_shipmode IN ('MAIL', 'SHIP')) AND (l_commitdate [-<-] {+<=+} l_receiptdate) AND (l_shipdate < l_commitdate) AND
```

Original query:

```text
   1  SELECT
   2      l_shipmode,
   3      sum(
   4          CASE WHEN o_orderpriority = '1-URGENT'
   5              OR o_orderpriority = '2-HIGH' THEN
   6              1
   7          ELSE
   8              0
   9          END) AS high_line_count,
  10      sum(
  11          CASE WHEN o_orderpriority <> '1-URGENT'
  12              AND o_orderpriority <> '2-HIGH' THEN
  13              1
  14          ELSE
  15              0
  16          END) AS low_line_count
  17  FROM
  18      orders,
  19      lineitem
  20  WHERE
  21      o_orderkey = l_orderkey
  22      AND l_shipmode IN ('MAIL', 'SHIP')
  23      AND l_commitdate < l_receiptdate
  24      AND l_shipdate < l_commitdate
  25      AND l_receiptdate >= CAST('1994-01-01' AS date)
  26      AND l_receiptdate < CAST('1995-01-01' AS date)
  27  GROUP BY
  28      l_shipmode
  29  ORDER BY
  30      l_shipmode
```

Mutant, as DuckDB prints it:

```sql
SELECT l_shipmode, sum(CASE  WHEN (((o_orderpriority = '1-URGENT') OR (o_orderpriority = '2-HIGH'))) THEN (1) ELSE 0 END) AS high_line_count, sum(CASE  WHEN (((o_orderpriority != '1-URGENT') AND (o_orderpriority != '2-HIGH'))) THEN (1) ELSE 0 END) AS low_line_count
FROM orders , lineitem
WHERE ((o_orderkey = l_orderkey) AND (l_shipmode IN ('MAIL', 'SHIP')) AND (l_commitdate <= l_receiptdate) AND (l_shipdate < l_commitdate) AND (l_receiptdate >= CAST('1994-01-01' AS date)) AND (l_receiptdate < CAST('1995-01-01' AS date)))
GROUP BY l_shipmode
ORDER BY l_shipmode
```

Tables:

```sql
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q12`, fixtures:

```sql
INSERT INTO orders (o_orderkey, o_orderpriority) VALUES
    (1, '1-URGENT'), (2, '2-HIGH'), (3, '3-MEDIUM');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_shipmode, l_shipdate, l_commitdate, l_receiptdate)
VALUES
    (1, 1, 'MAIL', '1994-02-01', '1994-02-10', '1994-02-20'),
    (2, 1, 'MAIL', '1994-02-01', '1994-02-10', '1994-02-20'),
    (3, 1, 'MAIL', '1994-02-01', '1994-02-10', '1994-02-20'),
    (3, 2, 'SHIP', '1994-02-01', '1994-02-10', '1994-02-20'),
    (1, 2, 'AIR', '1994-02-01', '1994-02-10', '1994-02-20'),
    (1, 3, 'SHIP', '1994-02-01', '1994-02-20', '1994-02-10'),
    (1, 4, 'SHIP', '1994-02-15', '1994-02-10', '1994-02-20'),
    (2, 2, 'SHIP', '1994-12-01', '1994-12-10', '1995-01-05');
```

Expected:

```text
('MAIL', 2, 1)
('SHIP', 0, 1)
-- compared in this order
```

## 71236ff3d8a5

Set `tpch`, query `q13`, line 10: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
(customer LEFT JOIN orders ON (((c_custkey [-=-] {+IS NOT DISTINCT FROM+} o_custkey) AND (o_comment !~~ '%special%requests%')))) GROUP
```

Original query:

```text
   1  SELECT
   2      c_count,
   3      count(*) AS custdist
   4  FROM (
   5      SELECT
   6          c_custkey,
   7          count(o_orderkey)
   8      FROM
   9          customer
  10      LEFT OUTER JOIN orders ON c_custkey = o_custkey
  11      AND o_comment NOT LIKE '%special%requests%'
  12  GROUP BY
  13      c_custkey) AS c_orders (c_custkey,
  14          c_count)
  15  GROUP BY
  16      c_count
  17  ORDER BY
  18      custdist DESC,
  19      c_count DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT c_count, count_star() AS custdist
FROM (SELECT c_custkey, count(o_orderkey)
FROM (customer
LEFT JOIN orders ON (((c_custkey IS NOT DISTINCT
FROM o_custkey) AND (o_comment !~~ '%special%requests%'))))
GROUP BY c_custkey) AS c_orders(c_custkey, c_count)
GROUP BY c_count
ORDER BY custdist DESC, c_count DESC
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
```

Test `test_q13`, fixtures:

```sql
INSERT INTO customer (c_custkey) VALUES (1), (2), (3), (4);
INSERT INTO orders (o_orderkey, o_custkey, o_comment) VALUES
    (1, 1, 'deliver quickly'),
    (2, 1, 'no hurry'),
    (3, 1, 'has special packaging requests'),
    (4, 2, 'deliver quickly');
```

Expected:

```text
(0, 2)
(2, 1)
(1, 1)
-- compared in this order
```

## d695f7cb4de1

Set `tpch`, query `q13`, line 11: like, `NOT LIKE '%special%requests%' -> '%special%requests'`

The change, in the query as DuckDB prints it:

```text
(((c_custkey = o_custkey) AND (o_comment !~~ [-'%special%requests%'))))-] {+'%special%requests'))))+} GROUP BY c_custkey) AS c_orders(c_custkey, c_count)
```

Original query:

```text
   1  SELECT
   2      c_count,
   3      count(*) AS custdist
   4  FROM (
   5      SELECT
   6          c_custkey,
   7          count(o_orderkey)
   8      FROM
   9          customer
  10      LEFT OUTER JOIN orders ON c_custkey = o_custkey
  11      AND o_comment NOT LIKE '%special%requests%'
  12  GROUP BY
  13      c_custkey) AS c_orders (c_custkey,
  14          c_count)
  15  GROUP BY
  16      c_count
  17  ORDER BY
  18      custdist DESC,
  19      c_count DESC
```

Mutant, as DuckDB prints it:

```sql
SELECT c_count, count_star() AS custdist
FROM (SELECT c_custkey, count(o_orderkey)
FROM (customer
LEFT JOIN orders ON (((c_custkey = o_custkey) AND (o_comment !~~ '%special%requests'))))
GROUP BY c_custkey) AS c_orders(c_custkey, c_count)
GROUP BY c_count
ORDER BY custdist DESC, c_count DESC
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
```

Test `test_q13`, fixtures:

```sql
INSERT INTO customer (c_custkey) VALUES (1), (2), (3), (4);
INSERT INTO orders (o_orderkey, o_custkey, o_comment) VALUES
    (1, 1, 'deliver quickly'),
    (2, 1, 'no hurry'),
    (3, 1, 'has special packaging requests'),
    (4, 2, 'deliver quickly');
```

Expected:

```text
(0, 2)
(2, 1)
(1, 1)
-- compared in this order
```

## 04135296b63b

Set `tpch`, query `q14`, line 12: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
FROM lineitem , part WHERE ((l_partkey [-=-] {+IS NOT DISTINCT FROM+} p_partkey) AND (l_shipdate >= CAST('1995-09-01' AS
```

Original query:

```text
   1  SELECT
   2      100.00 * sum(
   3          CASE WHEN p_type LIKE 'PROMO%' THEN
   4              l_extendedprice * (1 - l_discount)
   5          ELSE
   6              0
   7          END) / sum(l_extendedprice * (1 - l_discount)) AS promo_revenue
   8  FROM
   9      lineitem,
  10      part
  11  WHERE
  12      l_partkey = p_partkey
  13      AND l_shipdate >= date '1995-09-01'
  14      AND l_shipdate < CAST('1995-10-01' AS date)
```

Mutant, as DuckDB prints it:

```sql
SELECT ((100.00 * sum(CASE  WHEN ((p_type ~~ 'PROMO%')) THEN ((l_extendedprice * (1 - l_discount))) ELSE 0 END)) / sum((l_extendedprice * (1 - l_discount)))) AS promo_revenue
FROM lineitem , part
WHERE ((l_partkey IS NOT DISTINCT
FROM p_partkey) AND (l_shipdate >= CAST('1995-09-01' AS date)) AND (l_shipdate < CAST('1995-10-01' AS date)))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q14`, fixtures:

```sql
INSERT INTO part (p_partkey, p_type) VALUES (1, 'PROMO BRUSHED TIN'), (2, 'STANDARD BRUSHED TIN');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.10, '1995-09-01'),
    (1, 2, 2, 210, 0.00, '1995-09-15'),
    (2, 1, 1, 500, 0.00, '1995-10-01');
```

Expected:

```text
(30)
-- compared in any order
```

## 4884a59480cf

Set `tpch`, query `q14`, line 13: filter_drop, `drop condition 2 of 3`

The change, in the query as DuckDB prints it:

```text
WHERE ((l_partkey = p_partkey) AND (l_shipdate [->= CAST('1995-09-01' AS date)) AND (l_shipdate-] {++} < CAST('1995-10-01' AS date)))
```

Original query:

```text
   1  SELECT
   2      100.00 * sum(
   3          CASE WHEN p_type LIKE 'PROMO%' THEN
   4              l_extendedprice * (1 - l_discount)
   5          ELSE
   6              0
   7          END) / sum(l_extendedprice * (1 - l_discount)) AS promo_revenue
   8  FROM
   9      lineitem,
  10      part
  11  WHERE
  12      l_partkey = p_partkey
  13      AND l_shipdate >= date '1995-09-01'
  14      AND l_shipdate < CAST('1995-10-01' AS date)
```

Mutant, as DuckDB prints it:

```sql
SELECT ((100.00 * sum(CASE  WHEN ((p_type ~~ 'PROMO%')) THEN ((l_extendedprice * (1 - l_discount))) ELSE 0 END)) / sum((l_extendedprice * (1 - l_discount)))) AS promo_revenue
FROM lineitem , part
WHERE ((l_partkey = p_partkey) AND (l_shipdate < CAST('1995-10-01' AS date)))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q14`, fixtures:

```sql
INSERT INTO part (p_partkey, p_type) VALUES (1, 'PROMO BRUSHED TIN'), (2, 'STANDARD BRUSHED TIN');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.10, '1995-09-01'),
    (1, 2, 2, 210, 0.00, '1995-09-15'),
    (2, 1, 1, 500, 0.00, '1995-10-01');
```

Expected:

```text
(30)
-- compared in any order
```

## c42ae24d89cb

Set `tpch`, query `q15`, line 8: filter_drop, `drop condition 1 of 2`

The change, in the query as DuckDB prints it:

```text
l_discount))) AS total_revenue FROM lineitem WHERE [-((l_shipdate >= CAST('1996-01-01' AS date)) AND (l_shipdate < CAST('1996-04-01' AS date)))-] {+(l_shipdate < CAST('1996-04-01' AS date))+} GROUP BY supplier_no) SELECT s_suppkey, s_name,
```

Original query:

```text
   1  WITH revenue AS (
   2      SELECT
   3          l_suppkey AS supplier_no,
   4          sum(l_extendedprice * (1 - l_discount)) AS total_revenue
   5      FROM
   6          lineitem
   7      WHERE
   8          l_shipdate >= CAST('1996-01-01' AS date)
   9        AND l_shipdate < CAST('1996-04-01' AS date)
  10      GROUP BY
  11          supplier_no
  12  )
  13  SELECT
  14      s_suppkey,
  15      s_name,
  16      s_address,
  17      s_phone,
  18      total_revenue
  19  FROM
  20      supplier,
  21      revenue
  22  WHERE
  23      s_suppkey = supplier_no
  24      AND total_revenue = (
  25          SELECT
  26              max(total_revenue)
  27          FROM revenue)
  28  ORDER BY
  29      s_suppkey
```

Mutant, as DuckDB prints it:

```sql
WITH revenue AS (SELECT l_suppkey AS supplier_no, sum((l_extendedprice * (1 - l_discount))) AS total_revenue
FROM lineitem
WHERE (l_shipdate < CAST('1996-04-01' AS date))
GROUP BY supplier_no) SELECT s_suppkey, s_name, s_address, s_phone, total_revenue
FROM supplier , revenue
WHERE ((s_suppkey = supplier_no) AND (total_revenue = (SELECT max(total_revenue)
FROM revenue)))
ORDER BY s_suppkey
```

Tables:

```sql
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q15`, fixtures:

```sql
INSERT INTO supplier (s_suppkey, s_name, s_address, s_phone) VALUES
    (1, 'Supplier 1', 'Rue 1', '16-1'),
    (2, 'Supplier 2', 'Weg 2', '17-2'),
    (3, 'Supplier 3', 'Dori 3', '22-3'),
    (4, 'Supplier 4', 'Road 4', '33-4');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.00, '1996-01-01'),
    (1, 2, 1, 50, 0.00, '1996-02-01'),
    (1, 3, 2, 300, 0.50, '1996-03-01'),
    (1, 4, 3, 100, 0.00, '1996-03-01'),
    (1, 5, 4, 900, 0.00, '1996-04-01');
```

Expected:

```text
(1, 'Supplier 1', 'Rue 1', '16-1', 150)
(2, 'Supplier 2', 'Weg 2', '17-2', 150)
-- compared in this order
```

## 3781c3484f66

Set `tpch`, query `q15`, line 29: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
AS date))) GROUP BY supplier_no) SELECT [--] {+DISTINCT+} s_suppkey, s_name, s_address, s_phone, total_revenue FROM
```

Original query:

```text
   1  WITH revenue AS (
   2      SELECT
   3          l_suppkey AS supplier_no,
   4          sum(l_extendedprice * (1 - l_discount)) AS total_revenue
   5      FROM
   6          lineitem
   7      WHERE
   8          l_shipdate >= CAST('1996-01-01' AS date)
   9        AND l_shipdate < CAST('1996-04-01' AS date)
  10      GROUP BY
  11          supplier_no
  12  )
  13  SELECT
  14      s_suppkey,
  15      s_name,
  16      s_address,
  17      s_phone,
  18      total_revenue
  19  FROM
  20      supplier,
  21      revenue
  22  WHERE
  23      s_suppkey = supplier_no
  24      AND total_revenue = (
  25          SELECT
  26              max(total_revenue)
  27          FROM revenue)
  28  ORDER BY
  29      s_suppkey
```

Mutant, as DuckDB prints it:

```sql
WITH revenue AS (SELECT l_suppkey AS supplier_no, sum((l_extendedprice * (1 - l_discount))) AS total_revenue
FROM lineitem
WHERE ((l_shipdate >= CAST('1996-01-01' AS date)) AND (l_shipdate < CAST('1996-04-01' AS date)))
GROUP BY supplier_no) SELECT DISTINCT s_suppkey, s_name, s_address, s_phone, total_revenue
FROM supplier , revenue
WHERE ((s_suppkey = supplier_no) AND (total_revenue = (SELECT max(total_revenue)
FROM revenue)))
ORDER BY s_suppkey
```

Tables:

```sql
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q15`, fixtures:

```sql
INSERT INTO supplier (s_suppkey, s_name, s_address, s_phone) VALUES
    (1, 'Supplier 1', 'Rue 1', '16-1'),
    (2, 'Supplier 2', 'Weg 2', '17-2'),
    (3, 'Supplier 3', 'Dori 3', '22-3'),
    (4, 'Supplier 4', 'Road 4', '33-4');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.00, '1996-01-01'),
    (1, 2, 1, 50, 0.00, '1996-02-01'),
    (1, 3, 2, 300, 0.50, '1996-03-01'),
    (1, 4, 3, 100, 0.00, '1996-03-01'),
    (1, 5, 4, 900, 0.00, '1996-04-01');
```

Expected:

```text
(1, 'Supplier 1', 'Rue 1', '16-1', 150)
(2, 'Supplier 2', 'Weg 2', '17-2', 150)
-- compared in this order
```

## 360dd3e69a4b

Set `tpch`, query `q16`, line 20: like, `LIKE '%Customer%Complaints%' -> '%Customer%Complaints'`

The change, in the query as DuckDB prints it:

```text
s_suppkey FROM supplier WHERE (s_comment ~~ [-'%Customer%Complaints%')))))-] {+'%Customer%Complaints')))))+} GROUP BY p_brand, p_type, p_size ORDER
```

Original query:

```text
   1  SELECT
   2      p_brand,
   3      p_type,
   4      p_size,
   5      count(DISTINCT ps_suppkey) AS supplier_cnt
   6  FROM
   7      partsupp,
   8      part
   9  WHERE
  10      p_partkey = ps_partkey
  11      AND p_brand <> 'Brand#45'
  12      AND p_type NOT LIKE 'MEDIUM POLISHED%'
  13      AND p_size IN (49, 14, 23, 45, 19, 3, 36, 9)
  14      AND ps_suppkey NOT IN (
  15          SELECT
  16              s_suppkey
  17          FROM
  18              supplier
  19          WHERE
  20              s_comment LIKE '%Customer%Complaints%')
  21  GROUP BY
  22      p_brand,
  23      p_type,
  24      p_size
  25  ORDER BY
  26      supplier_cnt DESC,
  27      p_brand,
  28      p_type,
  29      p_size
```

Mutant, as DuckDB prints it:

```sql
SELECT p_brand, p_type, p_size, count(DISTINCT ps_suppkey) AS supplier_cnt
FROM partsupp , part
WHERE ((p_partkey = ps_partkey) AND (p_brand != 'Brand#45') AND (p_type !~~ 'MEDIUM POLISHED%') AND (p_size IN (49, 14, 23, 45, 19, 3, 36, 9)) AND (NOT (ps_suppkey = ANY(SELECT s_suppkey
FROM supplier
WHERE (s_comment ~~ '%Customer%Complaints')))))
GROUP BY p_brand, p_type, p_size
ORDER BY supplier_cnt DESC, p_brand, p_type, p_size
```

Tables:

```sql
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q16`, fixtures:

```sql
INSERT INTO supplier (s_suppkey, s_comment) VALUES
    (1, 'reliable'), (2, 'friendly'), (3, 'many Customer calls and Complaints');
INSERT INTO part (p_partkey, p_brand, p_type, p_size) VALUES
    (1, 'Brand#12', 'SMALL PLATED STEEL', 14),
    (2, 'Brand#12', 'SMALL PLATED STEEL', 14),
    (3, 'Brand#45', 'SMALL PLATED STEEL', 14),
    (4, 'Brand#12', 'MEDIUM POLISHED TIN', 14),
    (5, 'Brand#12', 'SMALL PLATED STEEL', 15),
    (6, 'Brand#23', 'LARGE PLATED TIN', 49);
INSERT INTO partsupp (ps_partkey, ps_suppkey) VALUES
    (1, 1), (1, 2), (1, 3), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1);
```

Expected:

```text
('Brand#12', 'SMALL PLATED STEEL', 14, 2)
('Brand#23', 'LARGE PLATED TIN', 49, 1)
-- compared in this order
```

## 75f5f560149d

Set `tpch`, query `q16`, line 29: order_drop, `drop ORDER BY key 4`

The change, in the query as DuckDB prints it:

```text
p_size ORDER BY supplier_cnt DESC, p_brand, [-p_type, p_size-] {+p_type+}
```

Original query:

```text
   1  SELECT
   2      p_brand,
   3      p_type,
   4      p_size,
   5      count(DISTINCT ps_suppkey) AS supplier_cnt
   6  FROM
   7      partsupp,
   8      part
   9  WHERE
  10      p_partkey = ps_partkey
  11      AND p_brand <> 'Brand#45'
  12      AND p_type NOT LIKE 'MEDIUM POLISHED%'
  13      AND p_size IN (49, 14, 23, 45, 19, 3, 36, 9)
  14      AND ps_suppkey NOT IN (
  15          SELECT
  16              s_suppkey
  17          FROM
  18              supplier
  19          WHERE
  20              s_comment LIKE '%Customer%Complaints%')
  21  GROUP BY
  22      p_brand,
  23      p_type,
  24      p_size
  25  ORDER BY
  26      supplier_cnt DESC,
  27      p_brand,
  28      p_type,
  29      p_size
```

Mutant, as DuckDB prints it:

```sql
SELECT p_brand, p_type, p_size, count(DISTINCT ps_suppkey) AS supplier_cnt
FROM partsupp , part
WHERE ((p_partkey = ps_partkey) AND (p_brand != 'Brand#45') AND (p_type !~~ 'MEDIUM POLISHED%') AND (p_size IN (49, 14, 23, 45, 19, 3, 36, 9)) AND (NOT (ps_suppkey = ANY(SELECT s_suppkey
FROM supplier
WHERE (s_comment ~~ '%Customer%Complaints%')))))
GROUP BY p_brand, p_type, p_size
ORDER BY supplier_cnt DESC, p_brand, p_type
```

Tables:

```sql
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
```

Test `test_q16`, fixtures:

```sql
INSERT INTO supplier (s_suppkey, s_comment) VALUES
    (1, 'reliable'), (2, 'friendly'), (3, 'many Customer calls and Complaints');
INSERT INTO part (p_partkey, p_brand, p_type, p_size) VALUES
    (1, 'Brand#12', 'SMALL PLATED STEEL', 14),
    (2, 'Brand#12', 'SMALL PLATED STEEL', 14),
    (3, 'Brand#45', 'SMALL PLATED STEEL', 14),
    (4, 'Brand#12', 'MEDIUM POLISHED TIN', 14),
    (5, 'Brand#12', 'SMALL PLATED STEEL', 15),
    (6, 'Brand#23', 'LARGE PLATED TIN', 49);
INSERT INTO partsupp (ps_partkey, ps_suppkey) VALUES
    (1, 1), (1, 2), (1, 3), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1);
```

Expected:

```text
('Brand#12', 'SMALL PLATED STEEL', 14, 2)
('Brand#23', 'LARGE PLATED TIN', 49, 1)
-- compared in this order
```

## 5e833e6e2142

Set `tpch`, query `q17`, line 8: filter_drop, `drop condition 2 of 4`

The change, in the query as DuckDB prints it:

```text
part WHERE ((p_partkey = l_partkey) AND [-(p_brand = 'Brand#23') AND-] {++} (p_container = 'MED BOX') AND (l_quantity
```

Original query:

```text
   1  SELECT
   2      sum(l_extendedprice) / 7.0 AS avg_yearly
   3  FROM
   4      lineitem,
   5      part
   6  WHERE
   7      p_partkey = l_partkey
   8      AND p_brand = 'Brand#23'
   9      AND p_container = 'MED BOX'
  10      AND l_quantity < (
  11          SELECT
  12              0.2 * avg(l_quantity)
  13          FROM
  14              lineitem
  15          WHERE
  16              l_partkey = p_partkey)
```

Mutant, as DuckDB prints it:

```sql
SELECT (sum(l_extendedprice) / 7.0) AS avg_yearly
FROM lineitem , part
WHERE ((p_partkey = l_partkey) AND (p_container = 'MED BOX') AND (l_quantity < (SELECT (0.2 * avg(l_quantity))
FROM lineitem
WHERE (l_partkey = p_partkey))))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q17`, fixtures:

```sql
INSERT INTO part (p_partkey, p_brand, p_container) VALUES
    (1, 'Brand#23', 'MED BOX'), (2, 'Brand#23', 'LG BOX');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice) VALUES
    (1, 1, 1, 1, 70),
    (2, 1, 1, 2, 140),
    (3, 1, 1, 30, 2100),
    (4, 1, 1, 47, 3290),
    (5, 1, 2, 1, 700),
    (6, 1, 2, 99, 7000);
```

Expected:

```text
(30)
-- compared in any order
```

## 60df0e3d67e8

Set `tpch`, query `q17`, line 12: aggregate, `avg() -> sum()`

The change, in the query as DuckDB prints it:

```text
AND (l_quantity < (SELECT (0.2 * [-avg(l_quantity))-] {+sum(l_quantity)) AS "(0.2 * avg(l_quantity))"+} FROM lineitem WHERE (l_partkey = p_partkey))))
```

Original query:

```text
   1  SELECT
   2      sum(l_extendedprice) / 7.0 AS avg_yearly
   3  FROM
   4      lineitem,
   5      part
   6  WHERE
   7      p_partkey = l_partkey
   8      AND p_brand = 'Brand#23'
   9      AND p_container = 'MED BOX'
  10      AND l_quantity < (
  11          SELECT
  12              0.2 * avg(l_quantity)
  13          FROM
  14              lineitem
  15          WHERE
  16              l_partkey = p_partkey)
```

Mutant, as DuckDB prints it:

```sql
SELECT (sum(l_extendedprice) / 7.0) AS avg_yearly
FROM lineitem , part
WHERE ((p_partkey = l_partkey) AND (p_brand = 'Brand#23') AND (p_container = 'MED BOX') AND (l_quantity < (SELECT (0.2 * sum(l_quantity)) AS "(0.2 * avg(l_quantity))"
FROM lineitem
WHERE (l_partkey = p_partkey))))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q17`, fixtures:

```sql
INSERT INTO part (p_partkey, p_brand, p_container) VALUES
    (1, 'Brand#23', 'MED BOX'), (2, 'Brand#23', 'LG BOX');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice) VALUES
    (1, 1, 1, 1, 70),
    (2, 1, 1, 2, 140),
    (3, 1, 1, 30, 2100),
    (4, 1, 1, 47, 3290),
    (5, 1, 2, 1, 700),
    (6, 1, 2, 99, 7000);
```

Expected:

```text
(30)
-- compared in any order
```

## b252536fffa3

Set `tpch`, query `q17`, line 16: filter_drop, `drop WHERE`

The change, in the query as DuckDB prints it:

```text
< (SELECT (0.2 * avg(l_quantity)) FROM [-lineitem WHERE (l_partkey = p_partkey))))-] {+lineitem)))+}
```

Original query:

```text
   1  SELECT
   2      sum(l_extendedprice) / 7.0 AS avg_yearly
   3  FROM
   4      lineitem,
   5      part
   6  WHERE
   7      p_partkey = l_partkey
   8      AND p_brand = 'Brand#23'
   9      AND p_container = 'MED BOX'
  10      AND l_quantity < (
  11          SELECT
  12              0.2 * avg(l_quantity)
  13          FROM
  14              lineitem
  15          WHERE
  16              l_partkey = p_partkey)
```

Mutant, as DuckDB prints it:

```sql
SELECT (sum(l_extendedprice) / 7.0) AS avg_yearly
FROM lineitem , part
WHERE ((p_partkey = l_partkey) AND (p_brand = 'Brand#23') AND (p_container = 'MED BOX') AND (l_quantity < (SELECT (0.2 * avg(l_quantity))
FROM lineitem)))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q17`, fixtures:

```sql
INSERT INTO part (p_partkey, p_brand, p_container) VALUES
    (1, 'Brand#23', 'MED BOX'), (2, 'Brand#23', 'LG BOX');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice) VALUES
    (1, 1, 1, 1, 70),
    (2, 1, 1, 2, 140),
    (3, 1, 1, 30, 2100),
    (4, 1, 1, 47, 3290),
    (5, 1, 2, 1, 700),
    (6, 1, 2, 99, 7000);
```

Expected:

```text
(30)
-- compared in any order
```

## 6dc80bb6152b

Set `tpch`, query `q18`, line 22: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
HAVING (sum(l_quantity) > 300))) AND (c_custkey [-=-] {+IS NOT DISTINCT FROM+} o_custkey) AND (o_orderkey = l_orderkey)) GROUP
```

Original query:

```text
   1  SELECT
   2      c_name,
   3      c_custkey,
   4      o_orderkey,
   5      o_orderdate,
   6      o_totalprice,
   7      sum(l_quantity)
   8  FROM
   9      customer,
  10      orders,
  11      lineitem
  12  WHERE
  13      o_orderkey IN (
  14          SELECT
  15              l_orderkey
  16          FROM
  17              lineitem
  18          GROUP BY
  19              l_orderkey
  20          HAVING
  21              sum(l_quantity) > 300)
  22      AND c_custkey = o_custkey
  23      AND o_orderkey = l_orderkey
  24  GROUP BY
  25      c_name,
  26      c_custkey,
  27      o_orderkey,
  28      o_orderdate,
  29      o_totalprice
  30  ORDER BY
  31      o_totalprice DESC,
  32      o_orderdate
  33  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT c_name, c_custkey, o_orderkey, o_orderdate, o_totalprice, sum(l_quantity)
FROM customer , orders , lineitem
WHERE ((o_orderkey = ANY(SELECT l_orderkey
FROM lineitem
GROUP BY l_orderkey
HAVING (sum(l_quantity) > 300))) AND (c_custkey IS NOT DISTINCT
FROM o_custkey) AND (o_orderkey = l_orderkey))
GROUP BY c_name, c_custkey, o_orderkey, o_orderdate, o_totalprice
ORDER BY o_totalprice DESC, o_orderdate
LIMIT 100
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q18`, fixtures:

```sql
INSERT INTO customer (c_custkey, c_name) VALUES (1, 'Ann'), (2, 'Bob');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate, o_totalprice) VALUES
    (1, 1, '1995-01-10', 1000), (2, 1, '1995-01-20', 3000), (3, 2, '1995-01-30', 2000);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_quantity) VALUES
    (1, 1, 200), (1, 2, 150), (2, 1, 100), (2, 2, 100), (3, 1, 301);
```

Expected:

```text
('Bob', 2, 3, '1995-01-30', 2000, 301)
('Ann', 1, 1, '1995-01-10', 1000, 350)
-- compared in this order
```

## 71302c72a06c

Set `tpch`, query `q18`, line 32: order_drop, `drop ORDER BY key 2`

The change, in the query as DuckDB prints it:

```text
o_orderkey, o_orderdate, o_totalprice ORDER BY o_totalprice [-DESC, o_orderdate-] {+DESC+} LIMIT 100
```

Original query:

```text
   1  SELECT
   2      c_name,
   3      c_custkey,
   4      o_orderkey,
   5      o_orderdate,
   6      o_totalprice,
   7      sum(l_quantity)
   8  FROM
   9      customer,
  10      orders,
  11      lineitem
  12  WHERE
  13      o_orderkey IN (
  14          SELECT
  15              l_orderkey
  16          FROM
  17              lineitem
  18          GROUP BY
  19              l_orderkey
  20          HAVING
  21              sum(l_quantity) > 300)
  22      AND c_custkey = o_custkey
  23      AND o_orderkey = l_orderkey
  24  GROUP BY
  25      c_name,
  26      c_custkey,
  27      o_orderkey,
  28      o_orderdate,
  29      o_totalprice
  30  ORDER BY
  31      o_totalprice DESC,
  32      o_orderdate
  33  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT c_name, c_custkey, o_orderkey, o_orderdate, o_totalprice, sum(l_quantity)
FROM customer , orders , lineitem
WHERE ((o_orderkey = ANY(SELECT l_orderkey
FROM lineitem
GROUP BY l_orderkey
HAVING (sum(l_quantity) > 300))) AND (c_custkey = o_custkey) AND (o_orderkey = l_orderkey))
GROUP BY c_name, c_custkey, o_orderkey, o_orderdate, o_totalprice
ORDER BY o_totalprice DESC
LIMIT 100
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q18`, fixtures:

```sql
INSERT INTO customer (c_custkey, c_name) VALUES (1, 'Ann'), (2, 'Bob');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate, o_totalprice) VALUES
    (1, 1, '1995-01-10', 1000), (2, 1, '1995-01-20', 3000), (3, 2, '1995-01-30', 2000);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_quantity) VALUES
    (1, 1, 200), (1, 2, 150), (2, 1, 100), (2, 2, 100), (3, 1, 301);
```

Expected:

```text
('Bob', 2, 3, '1995-01-30', 2000, 301)
('Ann', 1, 1, '1995-01-10', 1000, 350)
-- compared in this order
```

## e2c04a0acd56

Set `tpch`, query `q19`, line 19: between, `BETWEEN excludes its lower bound`

The change, in the query as DuckDB prints it:

```text
(l_quantity <= (10 + 10)) AND [-(p_size BETWEEN 1 AND 10)-] {+((p_size > 1) AND (p_size <= 10))+} AND (l_shipmode IN ('AIR', 'AIR REG'))
```

Original query:

```text
   1  SELECT
   2      sum(l_extendedprice * (1 - l_discount)) AS revenue
   3  FROM
   4      lineitem,
   5      part
   6  WHERE (p_partkey = l_partkey
   7      AND p_brand = 'Brand#12'
   8      AND p_container IN ('SM CASE', 'SM BOX', 'SM PACK', 'SM PKG')
   9      AND l_quantity >= 1
  10      AND l_quantity <= 1 + 10
  11      AND p_size BETWEEN 1 AND 5
  12      AND l_shipmode IN ('AIR', 'AIR REG')
  13      AND l_shipinstruct = 'DELIVER IN PERSON')
  14      OR (p_partkey = l_partkey
  15          AND p_brand = 'Brand#23'
  16          AND p_container IN ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')
  17          AND l_quantity >= 10
  18          AND l_quantity <= 10 + 10
  19          AND p_size BETWEEN 1 AND 10
  20          AND l_shipmode IN ('AIR', 'AIR REG')
  21          AND l_shipinstruct = 'DELIVER IN PERSON')
  22      OR (p_partkey = l_partkey
  23          AND p_brand = 'Brand#34'
  24          AND p_container IN ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')
  25          AND l_quantity >= 20
  26          AND l_quantity <= 20 + 10
  27          AND p_size BETWEEN 1 AND 15
  28          AND l_shipmode IN ('AIR', 'AIR REG')
  29          AND l_shipinstruct = 'DELIVER IN PERSON')
```

Mutant, as DuckDB prints it:

```sql
SELECT sum((l_extendedprice * (1 - l_discount))) AS revenue
FROM lineitem , part
WHERE (((p_partkey = l_partkey) AND (p_brand = 'Brand#12') AND (p_container IN ('SM CASE', 'SM BOX', 'SM PACK', 'SM PKG')) AND (l_quantity >= 1) AND (l_quantity <= (1 + 10)) AND (p_size BETWEEN 1 AND 5) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')) OR ((p_partkey = l_partkey) AND (p_brand = 'Brand#23') AND (p_container IN ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')) AND (l_quantity >= 10) AND (l_quantity <= (10 + 10)) AND ((p_size > 1) AND (p_size <= 10)) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')) OR ((p_partkey = l_partkey) AND (p_brand = 'Brand#34') AND (p_container IN ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')) AND (l_quantity >= 20) AND (l_quantity <= (20 + 10)) AND (p_size BETWEEN 1 AND 15) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q19`, fixtures:

```sql
INSERT INTO part (p_partkey, p_brand, p_container, p_size) VALUES
    (1, 'Brand#12', 'SM BOX', 3),
    (2, 'Brand#23', 'MED BOX', 8),
    (3, 'Brand#34', 'LG BOX', 12),
    (4, 'Brand#12', 'SM BOX', 6);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice, l_discount,
                      l_shipmode, l_shipinstruct) VALUES
    (1, 1, 1, 5, 100, 0.10, 'AIR', 'DELIVER IN PERSON'),
    (1, 2, 2, 15, 200, 0.00, 'AIR REG', 'DELIVER IN PERSON'),
    (1, 3, 3, 25, 300, 0.50, 'AIR', 'DELIVER IN PERSON'),
    (2, 1, 1, 12, 1000, 0.00, 'AIR', 'DELIVER IN PERSON'),
    (2, 2, 1, 5, 1000, 0.00, 'TRUCK', 'DELIVER IN PERSON'),
    (2, 3, 2, 15, 1000, 0.00, 'AIR', 'COLLECT COD'),
    (2, 4, 4, 5, 1000, 0.00, 'AIR', 'DELIVER IN PERSON');
```

Expected:

```text
(440)
-- compared in any order
```

## 2593b2d6d112

Set `tpch`, query `q19`, line 27: between, `BETWEEN excludes its upper bound`

The change, in the query as DuckDB prints it:

```text
(l_quantity <= (20 + 10)) AND [-(p_size BETWEEN 1 AND 15)-] {+((p_size >= 1) AND (p_size < 15))+} AND (l_shipmode IN ('AIR', 'AIR REG'))
```

Original query:

```text
   1  SELECT
   2      sum(l_extendedprice * (1 - l_discount)) AS revenue
   3  FROM
   4      lineitem,
   5      part
   6  WHERE (p_partkey = l_partkey
   7      AND p_brand = 'Brand#12'
   8      AND p_container IN ('SM CASE', 'SM BOX', 'SM PACK', 'SM PKG')
   9      AND l_quantity >= 1
  10      AND l_quantity <= 1 + 10
  11      AND p_size BETWEEN 1 AND 5
  12      AND l_shipmode IN ('AIR', 'AIR REG')
  13      AND l_shipinstruct = 'DELIVER IN PERSON')
  14      OR (p_partkey = l_partkey
  15          AND p_brand = 'Brand#23'
  16          AND p_container IN ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')
  17          AND l_quantity >= 10
  18          AND l_quantity <= 10 + 10
  19          AND p_size BETWEEN 1 AND 10
  20          AND l_shipmode IN ('AIR', 'AIR REG')
  21          AND l_shipinstruct = 'DELIVER IN PERSON')
  22      OR (p_partkey = l_partkey
  23          AND p_brand = 'Brand#34'
  24          AND p_container IN ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')
  25          AND l_quantity >= 20
  26          AND l_quantity <= 20 + 10
  27          AND p_size BETWEEN 1 AND 15
  28          AND l_shipmode IN ('AIR', 'AIR REG')
  29          AND l_shipinstruct = 'DELIVER IN PERSON')
```

Mutant, as DuckDB prints it:

```sql
SELECT sum((l_extendedprice * (1 - l_discount))) AS revenue
FROM lineitem , part
WHERE (((p_partkey = l_partkey) AND (p_brand = 'Brand#12') AND (p_container IN ('SM CASE', 'SM BOX', 'SM PACK', 'SM PKG')) AND (l_quantity >= 1) AND (l_quantity <= (1 + 10)) AND (p_size BETWEEN 1 AND 5) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')) OR ((p_partkey = l_partkey) AND (p_brand = 'Brand#23') AND (p_container IN ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')) AND (l_quantity >= 10) AND (l_quantity <= (10 + 10)) AND (p_size BETWEEN 1 AND 10) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')) OR ((p_partkey = l_partkey) AND (p_brand = 'Brand#34') AND (p_container IN ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')) AND (l_quantity >= 20) AND (l_quantity <= (20 + 10)) AND ((p_size >= 1) AND (p_size < 15)) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q19`, fixtures:

```sql
INSERT INTO part (p_partkey, p_brand, p_container, p_size) VALUES
    (1, 'Brand#12', 'SM BOX', 3),
    (2, 'Brand#23', 'MED BOX', 8),
    (3, 'Brand#34', 'LG BOX', 12),
    (4, 'Brand#12', 'SM BOX', 6);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice, l_discount,
                      l_shipmode, l_shipinstruct) VALUES
    (1, 1, 1, 5, 100, 0.10, 'AIR', 'DELIVER IN PERSON'),
    (1, 2, 2, 15, 200, 0.00, 'AIR REG', 'DELIVER IN PERSON'),
    (1, 3, 3, 25, 300, 0.50, 'AIR', 'DELIVER IN PERSON'),
    (2, 1, 1, 12, 1000, 0.00, 'AIR', 'DELIVER IN PERSON'),
    (2, 2, 1, 5, 1000, 0.00, 'TRUCK', 'DELIVER IN PERSON'),
    (2, 3, 2, 15, 1000, 0.00, 'AIR', 'COLLECT COD'),
    (2, 4, 4, 5, 1000, 0.00, 'AIR', 'DELIVER IN PERSON');
```

Expected:

```text
(440)
-- compared in any order
```

## 69cc2104f7fc

Set `tpch`, query `q19`, line 27: between, `BETWEEN excludes its lower bound`

The change, in the query as DuckDB prints it:

```text
(l_quantity <= (20 + 10)) AND [-(p_size BETWEEN 1 AND 15)-] {+((p_size > 1) AND (p_size <= 15))+} AND (l_shipmode IN ('AIR', 'AIR REG'))
```

Original query:

```text
   1  SELECT
   2      sum(l_extendedprice * (1 - l_discount)) AS revenue
   3  FROM
   4      lineitem,
   5      part
   6  WHERE (p_partkey = l_partkey
   7      AND p_brand = 'Brand#12'
   8      AND p_container IN ('SM CASE', 'SM BOX', 'SM PACK', 'SM PKG')
   9      AND l_quantity >= 1
  10      AND l_quantity <= 1 + 10
  11      AND p_size BETWEEN 1 AND 5
  12      AND l_shipmode IN ('AIR', 'AIR REG')
  13      AND l_shipinstruct = 'DELIVER IN PERSON')
  14      OR (p_partkey = l_partkey
  15          AND p_brand = 'Brand#23'
  16          AND p_container IN ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')
  17          AND l_quantity >= 10
  18          AND l_quantity <= 10 + 10
  19          AND p_size BETWEEN 1 AND 10
  20          AND l_shipmode IN ('AIR', 'AIR REG')
  21          AND l_shipinstruct = 'DELIVER IN PERSON')
  22      OR (p_partkey = l_partkey
  23          AND p_brand = 'Brand#34'
  24          AND p_container IN ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')
  25          AND l_quantity >= 20
  26          AND l_quantity <= 20 + 10
  27          AND p_size BETWEEN 1 AND 15
  28          AND l_shipmode IN ('AIR', 'AIR REG')
  29          AND l_shipinstruct = 'DELIVER IN PERSON')
```

Mutant, as DuckDB prints it:

```sql
SELECT sum((l_extendedprice * (1 - l_discount))) AS revenue
FROM lineitem , part
WHERE (((p_partkey = l_partkey) AND (p_brand = 'Brand#12') AND (p_container IN ('SM CASE', 'SM BOX', 'SM PACK', 'SM PKG')) AND (l_quantity >= 1) AND (l_quantity <= (1 + 10)) AND (p_size BETWEEN 1 AND 5) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')) OR ((p_partkey = l_partkey) AND (p_brand = 'Brand#23') AND (p_container IN ('MED BAG', 'MED BOX', 'MED PKG', 'MED PACK')) AND (l_quantity >= 10) AND (l_quantity <= (10 + 10)) AND (p_size BETWEEN 1 AND 10) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')) OR ((p_partkey = l_partkey) AND (p_brand = 'Brand#34') AND (p_container IN ('LG CASE', 'LG BOX', 'LG PACK', 'LG PKG')) AND (l_quantity >= 20) AND (l_quantity <= (20 + 10)) AND ((p_size > 1) AND (p_size <= 15)) AND (l_shipmode IN ('AIR', 'AIR REG')) AND (l_shipinstruct = 'DELIVER IN PERSON')))
```

Tables:

```sql
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q19`, fixtures:

```sql
INSERT INTO part (p_partkey, p_brand, p_container, p_size) VALUES
    (1, 'Brand#12', 'SM BOX', 3),
    (2, 'Brand#23', 'MED BOX', 8),
    (3, 'Brand#34', 'LG BOX', 12),
    (4, 'Brand#12', 'SM BOX', 6);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice, l_discount,
                      l_shipmode, l_shipinstruct) VALUES
    (1, 1, 1, 5, 100, 0.10, 'AIR', 'DELIVER IN PERSON'),
    (1, 2, 2, 15, 200, 0.00, 'AIR REG', 'DELIVER IN PERSON'),
    (1, 3, 3, 25, 300, 0.50, 'AIR', 'DELIVER IN PERSON'),
    (2, 1, 1, 12, 1000, 0.00, 'AIR', 'DELIVER IN PERSON'),
    (2, 2, 1, 5, 1000, 0.00, 'TRUCK', 'DELIVER IN PERSON'),
    (2, 3, 2, 15, 1000, 0.00, 'AIR', 'COLLECT COD'),
    (2, 4, 4, 5, 1000, 0.00, 'AIR', 'DELIVER IN PERSON');
```

Expected:

```text
(440)
-- compared in any order
```

## c267663d8d6a

Set `tpch`, query `q20`, line 23: aggregate, `sum() -> avg()`

The change, in the query as DuckDB prints it:

```text
AND (ps_availqty > (SELECT (0.5 * [-sum(l_quantity))-] {+avg(l_quantity)) AS "(0.5 * sum(l_quantity))"+} FROM lineitem WHERE ((l_partkey = ps_partkey)
```

Original query:

```text
   1  SELECT
   2      s_name,
   3      s_address
   4  FROM
   5      supplier,
   6      nation
   7  WHERE
   8      s_suppkey IN (
   9          SELECT
  10              ps_suppkey
  11          FROM
  12              partsupp
  13          WHERE
  14              ps_partkey IN (
  15                  SELECT
  16                      p_partkey
  17                  FROM
  18                      part
  19                  WHERE
  20                      p_name LIKE 'forest%')
  21                  AND ps_availqty > (
  22                      SELECT
  23                          0.5 * sum(l_quantity)
  24                      FROM
  25                          lineitem
  26                      WHERE
  27                          l_partkey = ps_partkey
  28                          AND l_suppkey = ps_suppkey
  29                          AND l_shipdate >= CAST('1994-01-01' AS date)
  30                          AND l_shipdate < CAST('1995-01-01' AS date)))
  31              AND s_nationkey = n_nationkey
  32              AND n_name = 'CANADA'
  33          ORDER BY
  34              s_name
```

Mutant, as DuckDB prints it:

```sql
SELECT s_name, s_address
FROM supplier , nation
WHERE ((s_suppkey = ANY(SELECT ps_suppkey
FROM partsupp
WHERE ((ps_partkey = ANY(SELECT p_partkey
FROM part
WHERE (p_name ~~ 'forest%'))) AND (ps_availqty > (SELECT (0.5 * avg(l_quantity)) AS "(0.5 * sum(l_quantity))"
FROM lineitem
WHERE ((l_partkey = ps_partkey) AND (l_suppkey = ps_suppkey) AND (l_shipdate >= CAST('1994-01-01' AS date)) AND (l_shipdate < CAST('1995-01-01' AS date)))))))) AND (s_nationkey = n_nationkey) AND (n_name = 'CANADA'))
ORDER BY s_name
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q20`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'CANADA'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_name, s_address, s_nationkey) VALUES
    (1, 'Supplier 1', 'Road 1', 1),
    (2, 'Supplier 2', 'Road 2', 1),
    (3, 'Supplier 3', 'Rue 3', 2),
    (4, 'Supplier 4', 'Road 4', 1);
INSERT INTO part (p_partkey, p_name) VALUES (1, 'forest green'), (2, 'pale red');
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty) VALUES
    (1, 1, 100), (1, 2, 50), (1, 3, 100), (1, 4, 60), (2, 2, 1000);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_quantity, l_shipdate) VALUES
    (1, 1, 1, 1, 150, '1994-03-01'),
    (1, 2, 1, 2, 120, '1994-03-01'),
    (1, 3, 1, 3, 10, '1994-03-01'),
    (1, 4, 1, 4, 100, '1994-03-01'),
    (1, 5, 1, 4, 500, '1995-03-01'),
    (1, 6, 2, 2, 10, '1994-03-01');
```

Expected:

```text
('Supplier 1', 'Road 1')
('Supplier 4', 'Road 4')
-- compared in this order
```

## 3919cb495475

Set `tpch`, query `q20`, line 27: comparison, `= -> <=`

The change, in the query as DuckDB prints it:

```text
* sum(l_quantity)) FROM lineitem WHERE ((l_partkey [-=-] {+<=+} ps_partkey) AND (l_suppkey = ps_suppkey) AND
```

Original query:

```text
   1  SELECT
   2      s_name,
   3      s_address
   4  FROM
   5      supplier,
   6      nation
   7  WHERE
   8      s_suppkey IN (
   9          SELECT
  10              ps_suppkey
  11          FROM
  12              partsupp
  13          WHERE
  14              ps_partkey IN (
  15                  SELECT
  16                      p_partkey
  17                  FROM
  18                      part
  19                  WHERE
  20                      p_name LIKE 'forest%')
  21                  AND ps_availqty > (
  22                      SELECT
  23                          0.5 * sum(l_quantity)
  24                      FROM
  25                          lineitem
  26                      WHERE
  27                          l_partkey = ps_partkey
  28                          AND l_suppkey = ps_suppkey
  29                          AND l_shipdate >= CAST('1994-01-01' AS date)
  30                          AND l_shipdate < CAST('1995-01-01' AS date)))
  31              AND s_nationkey = n_nationkey
  32              AND n_name = 'CANADA'
  33          ORDER BY
  34              s_name
```

Mutant, as DuckDB prints it:

```sql
SELECT s_name, s_address
FROM supplier , nation
WHERE ((s_suppkey = ANY(SELECT ps_suppkey
FROM partsupp
WHERE ((ps_partkey = ANY(SELECT p_partkey
FROM part
WHERE (p_name ~~ 'forest%'))) AND (ps_availqty > (SELECT (0.5 * sum(l_quantity))
FROM lineitem
WHERE ((l_partkey <= ps_partkey) AND (l_suppkey = ps_suppkey) AND (l_shipdate >= CAST('1994-01-01' AS date)) AND (l_shipdate < CAST('1995-01-01' AS date)))))))) AND (s_nationkey = n_nationkey) AND (n_name = 'CANADA'))
ORDER BY s_name
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q20`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'CANADA'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_name, s_address, s_nationkey) VALUES
    (1, 'Supplier 1', 'Road 1', 1),
    (2, 'Supplier 2', 'Road 2', 1),
    (3, 'Supplier 3', 'Rue 3', 2),
    (4, 'Supplier 4', 'Road 4', 1);
INSERT INTO part (p_partkey, p_name) VALUES (1, 'forest green'), (2, 'pale red');
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty) VALUES
    (1, 1, 100), (1, 2, 50), (1, 3, 100), (1, 4, 60), (2, 2, 1000);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_quantity, l_shipdate) VALUES
    (1, 1, 1, 1, 150, '1994-03-01'),
    (1, 2, 1, 2, 120, '1994-03-01'),
    (1, 3, 1, 3, 10, '1994-03-01'),
    (1, 4, 1, 4, 100, '1994-03-01'),
    (1, 5, 1, 4, 500, '1995-03-01'),
    (1, 6, 2, 2, 10, '1994-03-01');
```

Expected:

```text
('Supplier 1', 'Road 1')
('Supplier 4', 'Road 4')
-- compared in this order
```

## 21f88d760a8a

Set `tpch`, query `q20`, line 34: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
SELECT [--] {+DISTINCT+} s_name, s_address FROM supplier , nation
```

Original query:

```text
   1  SELECT
   2      s_name,
   3      s_address
   4  FROM
   5      supplier,
   6      nation
   7  WHERE
   8      s_suppkey IN (
   9          SELECT
  10              ps_suppkey
  11          FROM
  12              partsupp
  13          WHERE
  14              ps_partkey IN (
  15                  SELECT
  16                      p_partkey
  17                  FROM
  18                      part
  19                  WHERE
  20                      p_name LIKE 'forest%')
  21                  AND ps_availqty > (
  22                      SELECT
  23                          0.5 * sum(l_quantity)
  24                      FROM
  25                          lineitem
  26                      WHERE
  27                          l_partkey = ps_partkey
  28                          AND l_suppkey = ps_suppkey
  29                          AND l_shipdate >= CAST('1994-01-01' AS date)
  30                          AND l_shipdate < CAST('1995-01-01' AS date)))
  31              AND s_nationkey = n_nationkey
  32              AND n_name = 'CANADA'
  33          ORDER BY
  34              s_name
```

Mutant, as DuckDB prints it:

```sql
SELECT DISTINCT s_name, s_address
FROM supplier , nation
WHERE ((s_suppkey = ANY(SELECT ps_suppkey
FROM partsupp
WHERE ((ps_partkey = ANY(SELECT p_partkey
FROM part
WHERE (p_name ~~ 'forest%'))) AND (ps_availqty > (SELECT (0.5 * sum(l_quantity))
FROM lineitem
WHERE ((l_partkey = ps_partkey) AND (l_suppkey = ps_suppkey) AND (l_shipdate >= CAST('1994-01-01' AS date)) AND (l_shipdate < CAST('1995-01-01' AS date)))))))) AND (s_nationkey = n_nationkey) AND (n_name = 'CANADA'))
ORDER BY s_name
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE part (
    p_partkey BIGINT PRIMARY KEY,
    p_name VARCHAR NOT NULL DEFAULT '',
    p_mfgr VARCHAR NOT NULL DEFAULT '',
    p_brand VARCHAR NOT NULL DEFAULT '',
    p_type VARCHAR NOT NULL DEFAULT '',
    p_size INTEGER NOT NULL DEFAULT 1,
    p_container VARCHAR NOT NULL DEFAULT '',
    p_retailprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    p_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE partsupp (
    ps_partkey BIGINT NOT NULL, -- references part
    ps_suppkey BIGINT NOT NULL, -- references supplier
    ps_availqty BIGINT NOT NULL DEFAULT 0,
    ps_supplycost DECIMAL(15, 2) NOT NULL DEFAULT 0,
    ps_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q20`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'CANADA'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_name, s_address, s_nationkey) VALUES
    (1, 'Supplier 1', 'Road 1', 1),
    (2, 'Supplier 2', 'Road 2', 1),
    (3, 'Supplier 3', 'Rue 3', 2),
    (4, 'Supplier 4', 'Road 4', 1);
INSERT INTO part (p_partkey, p_name) VALUES (1, 'forest green'), (2, 'pale red');
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty) VALUES
    (1, 1, 100), (1, 2, 50), (1, 3, 100), (1, 4, 60), (2, 2, 1000);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_suppkey, l_quantity, l_shipdate) VALUES
    (1, 1, 1, 1, 150, '1994-03-01'),
    (1, 2, 1, 2, 120, '1994-03-01'),
    (1, 3, 1, 3, 10, '1994-03-01'),
    (1, 4, 1, 4, 100, '1994-03-01'),
    (1, 5, 1, 4, 500, '1995-03-01'),
    (1, 6, 2, 2, 10, '1994-03-01');
```

Expected:

```text
('Supplier 1', 'Road 1')
('Supplier 4', 'Road 4')
-- compared in this order
```

## f926d2fa276d

Set `tpch`, query `q21`, line 11: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
WHERE ((s_suppkey = l1.l_suppkey) AND (o_orderkey [-=-] {+IS NOT DISTINCT FROM+} l1.l_orderkey) AND (o_orderstatus = 'F') AND
```

Original query:

```text
   1  SELECT
   2      s_name,
   3      count(*) AS numwait
   4  FROM
   5      supplier,
   6      lineitem l1,
   7      orders,
   8      nation
   9  WHERE
  10      s_suppkey = l1.l_suppkey
  11      AND o_orderkey = l1.l_orderkey
  12      AND o_orderstatus = 'F'
  13      AND l1.l_receiptdate > l1.l_commitdate
  14      AND EXISTS (
  15          SELECT
  16              *
  17          FROM
  18              lineitem l2
  19          WHERE
  20              l2.l_orderkey = l1.l_orderkey
  21              AND l2.l_suppkey <> l1.l_suppkey)
  22      AND NOT EXISTS (
  23          SELECT
  24              *
  25          FROM
  26              lineitem l3
  27          WHERE
  28              l3.l_orderkey = l1.l_orderkey
  29              AND l3.l_suppkey <> l1.l_suppkey
  30              AND l3.l_receiptdate > l3.l_commitdate)
  31      AND s_nationkey = n_nationkey
  32      AND n_name = 'SAUDI ARABIA'
  33  GROUP BY
  34      s_name
  35  ORDER BY
  36      numwait DESC,
  37      s_name
  38  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT s_name, count_star() AS numwait
FROM supplier , lineitem AS l1 , orders , nation
WHERE ((s_suppkey = l1.l_suppkey) AND (o_orderkey IS NOT DISTINCT
FROM l1.l_orderkey) AND (o_orderstatus = 'F') AND (l1.l_receiptdate > l1.l_commitdate) AND EXISTS(SELECT *
FROM lineitem AS l2
WHERE ((l2.l_orderkey = l1.l_orderkey) AND (l2.l_suppkey != l1.l_suppkey))) AND (NOT EXISTS(SELECT *
FROM lineitem AS l3
WHERE ((l3.l_orderkey = l1.l_orderkey) AND (l3.l_suppkey != l1.l_suppkey) AND (l3.l_receiptdate > l3.l_commitdate)))) AND (s_nationkey = n_nationkey) AND (n_name = 'SAUDI ARABIA'))
GROUP BY s_name
ORDER BY numwait DESC, s_name
LIMIT 100
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q21`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'SAUDI ARABIA'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_name, s_nationkey) VALUES
    (1, 'Supplier 1', 1), (2, 'Supplier 2', 2), (3, 'Supplier 3', 1);
INSERT INTO orders (o_orderkey, o_orderstatus) VALUES
    (1, 'F'), (2, 'F'), (3, 'F'), (4, 'O'), (5, 'F'), (6, 'F');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_commitdate, l_receiptdate) VALUES
    (1, 1, 1, '1995-02-10', '1995-02-20'),
    (1, 2, 2, '1995-02-10', '1995-02-05'),
    (2, 1, 1, '1995-02-10', '1995-02-20'),
    (2, 2, 2, '1995-02-10', '1995-02-20'),
    (3, 1, 1, '1995-02-10', '1995-02-20'),
    (4, 1, 1, '1995-02-10', '1995-02-20'),
    (4, 2, 2, '1995-02-10', '1995-02-05'),
    (5, 1, 3, '1995-02-10', '1995-02-20'),
    (5, 2, 2, '1995-02-10', '1995-02-05'),
    (6, 1, 3, '1995-02-10', '1995-02-20'),
    (6, 2, 2, '1995-02-10', '1995-02-05');
```

Expected:

```text
('Supplier 3', 2)
('Supplier 1', 1)
-- compared in this order
```

## c22db578db28

Set `tpch`, query `q21`, line 20: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
FROM lineitem AS l2 WHERE ((l2.l_orderkey [-=-] {+IS NOT DISTINCT FROM+} l1.l_orderkey) AND (l2.l_suppkey != l1.l_suppkey))) AND
```

Original query:

```text
   1  SELECT
   2      s_name,
   3      count(*) AS numwait
   4  FROM
   5      supplier,
   6      lineitem l1,
   7      orders,
   8      nation
   9  WHERE
  10      s_suppkey = l1.l_suppkey
  11      AND o_orderkey = l1.l_orderkey
  12      AND o_orderstatus = 'F'
  13      AND l1.l_receiptdate > l1.l_commitdate
  14      AND EXISTS (
  15          SELECT
  16              *
  17          FROM
  18              lineitem l2
  19          WHERE
  20              l2.l_orderkey = l1.l_orderkey
  21              AND l2.l_suppkey <> l1.l_suppkey)
  22      AND NOT EXISTS (
  23          SELECT
  24              *
  25          FROM
  26              lineitem l3
  27          WHERE
  28              l3.l_orderkey = l1.l_orderkey
  29              AND l3.l_suppkey <> l1.l_suppkey
  30              AND l3.l_receiptdate > l3.l_commitdate)
  31      AND s_nationkey = n_nationkey
  32      AND n_name = 'SAUDI ARABIA'
  33  GROUP BY
  34      s_name
  35  ORDER BY
  36      numwait DESC,
  37      s_name
  38  LIMIT 100
```

Mutant, as DuckDB prints it:

```sql
SELECT s_name, count_star() AS numwait
FROM supplier , lineitem AS l1 , orders , nation
WHERE ((s_suppkey = l1.l_suppkey) AND (o_orderkey = l1.l_orderkey) AND (o_orderstatus = 'F') AND (l1.l_receiptdate > l1.l_commitdate) AND EXISTS(SELECT *
FROM lineitem AS l2
WHERE ((l2.l_orderkey IS NOT DISTINCT
FROM l1.l_orderkey) AND (l2.l_suppkey != l1.l_suppkey))) AND (NOT EXISTS(SELECT *
FROM lineitem AS l3
WHERE ((l3.l_orderkey = l1.l_orderkey) AND (l3.l_suppkey != l1.l_suppkey) AND (l3.l_receiptdate > l3.l_commitdate)))) AND (s_nationkey = n_nationkey) AND (n_name = 'SAUDI ARABIA'))
GROUP BY s_name
ORDER BY numwait DESC, s_name
LIMIT 100
```

Tables:

```sql
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name VARCHAR NOT NULL DEFAULT '',
    n_regionkey INTEGER NOT NULL DEFAULT 0, -- references region
    n_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE supplier (
    s_suppkey BIGINT PRIMARY KEY,
    s_name VARCHAR NOT NULL DEFAULT '',
    s_address VARCHAR NOT NULL DEFAULT '',
    s_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    s_phone VARCHAR NOT NULL DEFAULT '',
    s_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    s_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE lineitem (
    l_orderkey BIGINT NOT NULL, -- references orders
    l_partkey BIGINT NOT NULL DEFAULT 0, -- references part, and partsupp with l_suppkey
    l_suppkey BIGINT NOT NULL DEFAULT 0, -- references supplier
    l_linenumber BIGINT NOT NULL,
    l_quantity DECIMAL(15, 2) NOT NULL DEFAULT 1,
    l_extendedprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_discount DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_tax DECIMAL(15, 2) NOT NULL DEFAULT 0,
    l_returnflag VARCHAR NOT NULL DEFAULT 'N',
    l_linestatus VARCHAR NOT NULL DEFAULT 'O',
    l_shipdate DATE NOT NULL DEFAULT '1995-01-01',
    l_commitdate DATE NOT NULL DEFAULT '1995-01-01',
    l_receiptdate DATE NOT NULL DEFAULT '1995-01-01',
    l_shipinstruct VARCHAR NOT NULL DEFAULT 'NONE',
    l_shipmode VARCHAR NOT NULL DEFAULT 'TRUCK',
    l_comment VARCHAR NOT NULL DEFAULT '',
    PRIMARY KEY (l_orderkey, l_linenumber)
);
```

Test `test_q21`, fixtures:

```sql
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'SAUDI ARABIA'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_name, s_nationkey) VALUES
    (1, 'Supplier 1', 1), (2, 'Supplier 2', 2), (3, 'Supplier 3', 1);
INSERT INTO orders (o_orderkey, o_orderstatus) VALUES
    (1, 'F'), (2, 'F'), (3, 'F'), (4, 'O'), (5, 'F'), (6, 'F');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_suppkey, l_commitdate, l_receiptdate) VALUES
    (1, 1, 1, '1995-02-10', '1995-02-20'),
    (1, 2, 2, '1995-02-10', '1995-02-05'),
    (2, 1, 1, '1995-02-10', '1995-02-20'),
    (2, 2, 2, '1995-02-10', '1995-02-20'),
    (3, 1, 1, '1995-02-10', '1995-02-20'),
    (4, 1, 1, '1995-02-10', '1995-02-20'),
    (4, 2, 2, '1995-02-10', '1995-02-05'),
    (5, 1, 3, '1995-02-10', '1995-02-20'),
    (5, 2, 2, '1995-02-10', '1995-02-05'),
    (6, 1, 3, '1995-02-10', '1995-02-20'),
    (6, 2, 2, '1995-02-10', '1995-02-05');
```

Expected:

```text
('Supplier 3', 2)
('Supplier 1', 1)
-- compared in this order
```

## 9d862b32534b

Set `tpch`, query `q22`, line 7: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
numcust, sum(c_acctbal) AS totacctbal FROM (SELECT [--] {+DISTINCT+} "substring"(c_phone, 1, 2) AS cntrycode, c_acctbal
```

Original query:

```text
   1  SELECT
   2      cntrycode,
   3      count(*) AS numcust,
   4      sum(c_acctbal) AS totacctbal
   5  FROM (
   6      SELECT
   7          substring(c_phone FROM 1 FOR 2) AS cntrycode,
   8          c_acctbal
   9      FROM
  10          customer
  11      WHERE
  12          substring(c_phone FROM 1 FOR 2) IN ('13', '31', '23', '29', '30', '18', '17')
  13          AND c_acctbal > (
  14              SELECT
  15                  avg(c_acctbal)
  16              FROM
  17                  customer
  18              WHERE
  19                  c_acctbal > 0.00
  20                  AND substring(c_phone FROM 1 FOR 2) IN ('13', '31', '23', '29', '30', '18', '17'))
  21              AND NOT EXISTS (
  22                  SELECT
  23                      *
  24                  FROM
  25                      orders
  26                  WHERE
  27                      o_custkey = c_custkey)) AS custsale
  28  GROUP BY
  29      cntrycode
  30  ORDER BY
  31      cntrycode
```

Mutant, as DuckDB prints it:

```sql
SELECT cntrycode, count_star() AS numcust, sum(c_acctbal) AS totacctbal
FROM (SELECT DISTINCT "substring"(c_phone, 1, 2) AS cntrycode, c_acctbal
FROM customer
WHERE (("substring"(c_phone, 1, 2) IN ('13', '31', '23', '29', '30', '18', '17')) AND (c_acctbal > (SELECT avg(c_acctbal)
FROM customer
WHERE ((c_acctbal > 0.00) AND ("substring"(c_phone, 1, 2) IN ('13', '31', '23', '29', '30', '18', '17'))))) AND (NOT EXISTS(SELECT *
FROM orders
WHERE (o_custkey = c_custkey))))) AS custsale
GROUP BY cntrycode
ORDER BY cntrycode
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
```

Test `test_q22`, fixtures:

```sql
INSERT INTO customer (c_custkey, c_phone, c_acctbal) VALUES
    (1, '13-111', 100),
    (2, '13-222', 900),
    (3, '13-333', 1000),
    (4, '31-444', 800),
    (5, '31-555', 750),
    (6, '13-666', -50),
    (7, '99-777', 5000);
INSERT INTO orders (o_orderkey, o_custkey) VALUES (1, 5);
```

Expected:

```text
('13', 2, 1900)
('31', 1, 800)
-- compared in this order
```

## 2e0feced6bef

Set `tpch`, query `q22`, line 31: order_drop, `drop ORDER BY key 1`

The change, in the query as DuckDB prints it:

```text
c_custkey))))) AS custsale GROUP BY cntrycode [-ORDER BY cntrycode-] {++}
```

Original query:

```text
   1  SELECT
   2      cntrycode,
   3      count(*) AS numcust,
   4      sum(c_acctbal) AS totacctbal
   5  FROM (
   6      SELECT
   7          substring(c_phone FROM 1 FOR 2) AS cntrycode,
   8          c_acctbal
   9      FROM
  10          customer
  11      WHERE
  12          substring(c_phone FROM 1 FOR 2) IN ('13', '31', '23', '29', '30', '18', '17')
  13          AND c_acctbal > (
  14              SELECT
  15                  avg(c_acctbal)
  16              FROM
  17                  customer
  18              WHERE
  19                  c_acctbal > 0.00
  20                  AND substring(c_phone FROM 1 FOR 2) IN ('13', '31', '23', '29', '30', '18', '17'))
  21              AND NOT EXISTS (
  22                  SELECT
  23                      *
  24                  FROM
  25                      orders
  26                  WHERE
  27                      o_custkey = c_custkey)) AS custsale
  28  GROUP BY
  29      cntrycode
  30  ORDER BY
  31      cntrycode
```

Mutant, as DuckDB prints it:

```sql
SELECT cntrycode, count_star() AS numcust, sum(c_acctbal) AS totacctbal
FROM (SELECT "substring"(c_phone, 1, 2) AS cntrycode, c_acctbal
FROM customer
WHERE (("substring"(c_phone, 1, 2) IN ('13', '31', '23', '29', '30', '18', '17')) AND (c_acctbal > (SELECT avg(c_acctbal)
FROM customer
WHERE ((c_acctbal > 0.00) AND ("substring"(c_phone, 1, 2) IN ('13', '31', '23', '29', '30', '18', '17'))))) AND (NOT EXISTS(SELECT *
FROM orders
WHERE (o_custkey = c_custkey))))) AS custsale
GROUP BY cntrycode
```

Tables:

```sql
CREATE TABLE customer (
    c_custkey BIGINT PRIMARY KEY,
    c_name VARCHAR NOT NULL DEFAULT '',
    c_address VARCHAR NOT NULL DEFAULT '',
    c_nationkey INTEGER NOT NULL DEFAULT 0, -- references nation
    c_phone VARCHAR NOT NULL DEFAULT '',
    c_acctbal DECIMAL(15, 2) NOT NULL DEFAULT 0,
    c_mktsegment VARCHAR NOT NULL DEFAULT '',
    c_comment VARCHAR NOT NULL DEFAULT ''
);
CREATE TABLE orders (
    o_orderkey BIGINT PRIMARY KEY,
    o_custkey BIGINT NOT NULL DEFAULT 0, -- references customer
    o_orderstatus VARCHAR NOT NULL DEFAULT 'O',
    o_totalprice DECIMAL(15, 2) NOT NULL DEFAULT 0,
    o_orderdate DATE NOT NULL DEFAULT '1995-01-01',
    o_orderpriority VARCHAR NOT NULL DEFAULT '3-MEDIUM',
    o_clerk VARCHAR NOT NULL DEFAULT '',
    o_shippriority INTEGER NOT NULL DEFAULT 0,
    o_comment VARCHAR NOT NULL DEFAULT ''
);
```

Test `test_q22`, fixtures:

```sql
INSERT INTO customer (c_custkey, c_phone, c_acctbal) VALUES
    (1, '13-111', 100),
    (2, '13-222', 900),
    (3, '13-333', 1000),
    (4, '31-444', 800),
    (5, '31-555', 750),
    (6, '13-666', -50),
    (7, '99-777', 5000);
INSERT INTO orders (o_orderkey, o_custkey) VALUES (1, 5);
```

Expected:

```text
('13', 2, 1900)
('31', 1, 800)
-- compared in this order
```
