-- https://github.com/brownjuly2003-code/agentflow/commit/28025a5ad06219dce623aa76bcc6148e919b564e
-- MIT; see README.md
--
-- The number of orders counted the cancelled ones, which the revenue and the average leave out.

-- tables
CREATE TABLE orders_v2 (
    tenant_id VARCHAR NOT NULL DEFAULT 'default', order_id VARCHAR, status VARCHAR,
    created_at TIMESTAMP, PRIMARY KEY (tenant_id, order_id)
);
INSERT INTO orders_v2 VALUES
    ('a', '1', 'created', '2026-06-28 10:10'), ('a', '2', 'cancelled', '2026-06-28 10:20'),
    ('a', '3', 'delivered', '2026-06-28 10:30'), ('b', '1', 'cancelled', '2026-06-28 10:40'),
    ('b', '2', 'created', '2026-06-28 08:00'), ('b', '3', 'cancelled', '2026-06-28 08:30');

-- fixed
SELECT COUNT(*) AS value
FROM orders_v2
WHERE status != 'cancelled' AND created_at >= TIMESTAMP '2026-06-28 10:00';

-- faulty
SELECT COUNT(*) AS value
FROM orders_v2
WHERE created_at >= TIMESTAMP '2026-06-28 10:00';
