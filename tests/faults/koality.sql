-- https://github.com/ottogroup/koality/commit/d73249b2e081a01b42d638bb4e407c810789baf6
-- MIT; see README.md
--
-- A day whose rows have no value counted as a day without rows, so a check that should fail
-- could pass as one without data.

-- tables
CREATE TABLE orders (day DATE, amount DOUBLE);
INSERT INTO orders VALUES
    ('2026-12-15', 3.0), ('2026-12-16', NULL), ('2026-12-16', NULL), ('2026-12-17', 4.0);

-- fixed
SELECT IF(COUNT(*) > 0, '', 'orders') AS empty_table
FROM orders
WHERE day = DATE '2026-12-16';

-- faulty
SELECT IF(COUNTIF(amount IS NOT NULL) > 0, '', 'orders') AS empty_table
FROM orders
WHERE day = DATE '2026-12-16';
