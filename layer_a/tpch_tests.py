"""Tests for the 22 TPC-H queries, written by hand before any mutant was run.

A few rows per table, and the expected rows worked out from the query's meaning
in the comments. Columns a fixture leaves out take the defaults in SCHEMA.
"""

from datetime import date

# TPC-H's own tables. Primary keys are enforced; foreign keys are only noted,
# so that a fixture can leave out the tables its query does not read.
SCHEMA = """\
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
"""

# query number: (fixtures, expected rows)
TESTS: dict[int, tuple[str, list[tuple]]] = {}

# A/F: 10 + 30 pieces, 100 + 300 in price, 90 + 300 after discount,
# 90 * 1.05 + 300 * 1.10 = 424.50 with tax. The last line shipped a day too late.
TESTS[1] = (
    """\
INSERT INTO lineitem (l_orderkey, l_linenumber, l_quantity, l_extendedprice, l_discount, l_tax,
                      l_returnflag, l_linestatus, l_shipdate) VALUES
    (1, 1, 10, 100, 0.10, 0.05, 'A', 'F', '1998-01-01'),
    (1, 2, 30, 300, 0.00, 0.10, 'A', 'F', '1998-09-02'),
    (2, 1, 5, 50, 0.00, 0.00, 'N', 'O', '1998-08-01'),
    (2, 2, 99, 990, 0.00, 0.00, 'N', 'O', '1998-09-03');
""",
    [
        ("A", "F", 40, 400, 390, 424.5, 20, 200, 0.05, 2),
        ("N", "O", 5, 50, 50, 50, 5, 50, 0, 1),
    ],
)

# Part 1 costs 10 at supplier 1 and 12 at supplier 2; Japan's 5 does not count.
# Part 2 is cheapest at supplier 2. Part 3 is not brass and part 4 is size 16.
# The richer supplier comes first.
TESTS[2] = (
    """\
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
""",
    [
        (200, "Supplier 2", "GERMANY", 2, "Maker 2", "Weg 2", "17-2", "second"),
        (100, "Supplier 1", "FRANCE", 1, "Maker 1", "Rue 1", "16-1", "first"),
    ],
)

# Order 10: 90 + 200 = 290; its third line had already shipped. Order 11:
# 1000 * 0.5 = 500. Order 12 is too late, and order 13 is another segment's.
TESTS[3] = (
    """\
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
""",
    [(11, 500, date(1995, 3, 10), 0), (10, 290, date(1995, 3, 1), 0)],
)

# Orders 1, 2 and 3 have a line received after its commit date; order 2 has two
# and counts once. Order 4 was on time, and order 5 is in the next quarter.
TESTS[4] = (
    """\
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
""",
    [("1-URGENT", 2), ("2-HIGH", 1)],
)

# Only a line whose supplier is in the customer's own country counts: 90 in
# Japan and 200 in China. France is not in Asia, and order 4 is a year later.
TESTS[5] = (
    """\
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
""",
    [("CHINA", 200), ("JAPAN", 90)],
)

# 100 * 0.06 + 200 * 0.05 + 100 * 0.07 = 6 + 10 + 7. The other four lines each
# miss one condition: too early, too late, too big a discount, too many pieces.
TESTS[6] = (
    """\
INSERT INTO lineitem (l_orderkey, l_linenumber, l_shipdate, l_extendedprice, l_discount, l_quantity)
VALUES
    (1, 1, '1994-01-01', 100, 0.06, 10),
    (1, 2, '1994-06-01', 200, 0.05, 23),
    (1, 3, '1994-12-31', 100, 0.07, 1),
    (2, 1, '1993-12-31', 100, 0.06, 10),
    (2, 2, '1995-01-01', 100, 0.06, 10),
    (2, 3, '1994-06-01', 100, 0.08, 10),
    (2, 4, '1994-06-01', 100, 0.06, 24);
""",
    [(23,)],
)

# Order 1 is a German customer's, order 2 a French one's. France to Germany:
# 90 + 10 in 1995 and 200 in 1996. Germany to France: 300 * 0.5. The Spanish
# line, the domestic line and the 1997 line do not count.
TESTS[7] = (
    """\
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
""",
    [
        ("FRANCE", "GERMANY", 1995, 100),
        ("FRANCE", "GERMANY", 1996, 200),
        ("GERMANY", "FRANCE", 1995, 150),
    ],
)

# Sales of part 1 to American customers. 1995: Brazil supplies 100 of 400.
# 1996: 200 * 0.5 = 100 of 200. Order 3 is a French customer's, order 4 is 1997's.
TESTS[8] = (
    """\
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
""",
    [(1995, 0.25), (1996, 0.5)],
)

# Profit is price after discount, less cost times quantity. France 1995:
# (90 - 2 * 10) + (12 - 2 * 1) = 80; France 1996: 10 - 2 = 8; Japan 1995:
# 50 - 3 * 5 = 35. Part 2 is not green. Years run backwards within a nation.
TESTS[9] = (
    """\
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
""",
    [("FRANCE", 1996, 8), ("FRANCE", 1995, 80), ("JAPAN", 1995, 35)],
)

# Returned lines in the quarter: Ann 90 + 10, Bob 300 * 0.5. Ann's third line
# was not returned, and order 3 is in the next quarter.
TESTS[10] = (
    """\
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
""",
    [
        (2, "Bob", 150, 22, "JAPAN", "Dori 2", "22-2", "second"),
        (1, "Ann", 100, 11, "FRANCE", "Rue 1", "16-1", "first"),
    ],
)

# German stock: part 10 is worth 2 * 100 + 1 * 50 = 250, part 11 is worth 100
# and part 12 is worth 0.01. The threshold is 350.01 * 0.0001 = 0.035, so part
# 12 is left out. Part 13 is only in France.
TESTS[11] = (
    """\
INSERT INTO nation (n_nationkey, n_name) VALUES (1, 'GERMANY'), (2, 'FRANCE');
INSERT INTO supplier (s_suppkey, s_nationkey) VALUES (1, 1), (2, 1), (3, 2);
INSERT INTO partsupp (ps_partkey, ps_suppkey, ps_availqty, ps_supplycost) VALUES
    (10, 1, 100, 2), (10, 2, 50, 1), (11, 1, 10, 10), (12, 2, 1, 0.01), (13, 3, 100, 100);
""",
    [(10, 250), (11, 100)],
)

# Late lines received in 1994: three by mail, two of them for urgent or high
# orders, and one by ship for a medium one. The other four each miss a
# condition: by air, received on time, shipped after the commit date, 1995.
TESTS[12] = (
    """\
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
""",
    [("MAIL", 2, 1), ("SHIP", 0, 1)],
)

# Customer 1 has two orders that count (the third is a special request),
# customer 2 has one, and customers 3 and 4 have none.
TESTS[13] = (
    """\
INSERT INTO customer (c_custkey) VALUES (1), (2), (3), (4);
INSERT INTO orders (o_orderkey, o_custkey, o_comment) VALUES
    (1, 1, 'deliver quickly'),
    (2, 1, 'no hurry'),
    (3, 1, 'has special packaging requests'),
    (4, 2, 'deliver quickly');
""",
    [(0, 2), (2, 1), (1, 1)],
)

# September: 90 of promotional parts out of 90 + 210 is 30%. The last line
# shipped in October.
TESTS[14] = (
    """\
INSERT INTO part (p_partkey, p_type) VALUES (1, 'PROMO BRUSHED TIN'), (2, 'STANDARD BRUSHED TIN');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_extendedprice, l_discount, l_shipdate)
VALUES
    (1, 1, 1, 100, 0.10, '1995-09-01'),
    (1, 2, 2, 210, 0.00, '1995-09-15'),
    (2, 1, 1, 500, 0.00, '1995-10-01');
""",
    [(30,)],
)

# First quarter: suppliers 1 (100 + 50) and 2 (300 * 0.5) tie at 150 and both
# are returned. Supplier 3 sold 100, and supplier 4 sold more but in April.
TESTS[15] = (
    """\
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
""",
    [
        (1, "Supplier 1", "Rue 1", "16-1", 150),
        (2, "Supplier 2", "Weg 2", "17-2", 150),
    ],
)

# Parts 1 and 2 look the same and share supplier 1, so they have two suppliers
# together; supplier 3 has complaints. Part 3 is Brand#45, part 4 is medium
# polished and part 5 is a size nobody asked for.
TESTS[16] = (
    """\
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
""",
    [
        ("Brand#12", "SMALL PLATED STEEL", 14, 2),
        ("Brand#23", "LARGE PLATED TIN", 49, 1),
    ],
)

# Part 1's orders average (1 + 2 + 30 + 47) / 4 = 20 pieces, so an order below
# 4 is small: (70 + 140) / 7 = 30 a year. Part 2 comes in another container.
TESTS[17] = (
    """\
INSERT INTO part (p_partkey, p_brand, p_container) VALUES
    (1, 'Brand#23', 'MED BOX'), (2, 'Brand#23', 'LG BOX');
INSERT INTO lineitem (l_orderkey, l_linenumber, l_partkey, l_quantity, l_extendedprice) VALUES
    (1, 1, 1, 1, 70),
    (2, 1, 1, 2, 140),
    (3, 1, 1, 30, 2100),
    (4, 1, 1, 47, 3290),
    (5, 1, 2, 1, 700),
    (6, 1, 2, 99, 7000);
""",
    [(30,)],
)

# Order 1 has 200 + 150 = 350 pieces and order 3 has 301; order 2 has only 200.
# The most expensive order comes first.
TESTS[18] = (
    """\
INSERT INTO customer (c_custkey, c_name) VALUES (1, 'Ann'), (2, 'Bob');
INSERT INTO orders (o_orderkey, o_custkey, o_orderdate, o_totalprice) VALUES
    (1, 1, '1995-01-10', 1000), (2, 1, '1995-01-20', 3000), (3, 2, '1995-01-30', 2000);
INSERT INTO lineitem (l_orderkey, l_linenumber, l_quantity) VALUES
    (1, 1, 200), (1, 2, 150), (2, 1, 100), (2, 2, 100), (3, 1, 301);
""",
    [
        ("Bob", 2, 3, date(1995, 1, 30), 2000, 301),
        ("Ann", 1, 1, date(1995, 1, 10), 1000, 350),
    ],
)

# One line for each of the three kinds of part: 90 + 200 + 150 = 440. The rest
# each miss a condition: too many pieces, by truck, not in person, too large.
TESTS[19] = (
    """\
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
""",
    [(440,)],
)

# Stock of the forest part must be over half of what was shipped in 1994.
# Supplier 1: 100 > 75. Supplier 2: 50 < 60. Supplier 4: 60 > 50, since 1995
# does not count. Supplier 3 is French, and part 2 is not a forest part.
TESTS[20] = (
    """\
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
""",
    [("Supplier 1", "Road 1"), ("Supplier 4", "Road 4")],
)

# A supplier kept an order waiting if it alone was late and others took part.
# Supplier 1 did so in order 1, and supplier 3 in orders 5 and 6. In order 2
# both were late, order 3 has one supplier and order 4 is still open.
TESTS[21] = (
    """\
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
""",
    [("Supplier 3", 2), ("Supplier 1", 1)],
)

# The positive balances in these countries average (100 + 900 + 1000 + 800 +
# 750) / 5 = 710; the -50 and country 99 do not count. Above it and without an
# order: 900 and 1000 in country 13, and 800 in country 31. Customer 5 ordered.
TESTS[22] = (
    """\
INSERT INTO customer (c_custkey, c_phone, c_acctbal) VALUES
    (1, '13-111', 100),
    (2, '13-222', 900),
    (3, '13-333', 1000),
    (4, '31-444', 800),
    (5, '31-555', 750),
    (6, '13-666', -50),
    (7, '99-777', 5000);
INSERT INTO orders (o_orderkey, o_custkey) VALUES (1, 5);
""",
    [("13", 2, 1900), ("31", 1, 800)],
)
