-- https://github.com/laithalsaadoon/claude-sql/commit/dbac4783ad3710a68221c1ae4ecac4b50421343f
-- Apache-2.0; see LICENSE-Apache-2.0
-- This file was changed: README.md says how the query differs from the project's.
--
-- A pair of messages that was classified again was counted once for each time, not only as it
-- was classified last.

-- tables
CREATE TABLE trajectory (
    session_id VARCHAR, prev_uuid VARCHAR, curr_uuid VARCHAR, curr_sentiment VARCHAR,
    classified_at TIMESTAMP
);
INSERT INTO trajectory VALUES
    ('s1', 'a', 'b', 'neutral', '2026-05-01'), ('s1', 'a', 'b', 'negative', '2026-05-03'),
    ('s1', 'b', 'c', 'positive', '2026-05-01'), ('s2', 'a', 'b', 'positive', NULL),
    ('s2', 'a', 'b', 'neutral', '2026-05-02'), ('s2', NULL, 'a', 'neutral', '2026-05-02');

-- fixed
SELECT *, curr_sentiment AS sentiment
FROM trajectory
QUALIFY row_number() OVER (
    PARTITION BY session_id, prev_uuid, curr_uuid ORDER BY classified_at DESC NULLS LAST
) = 1;

-- faulty
SELECT *, curr_sentiment AS sentiment
FROM trajectory;
