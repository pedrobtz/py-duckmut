-- https://github.com/MaykThewessen/birdcurve-dashboard/commit/d7e954ce65b7b5b729ce34dfff243ff0c8560d2a
-- MIT; see README.md
--
-- The last day of a range, here 2 January, was compared as its midnight, so all but its first
-- row were missing. The project passes both bounds as parameters.

-- tables
CREATE TABLE ts_4hourly (timestamp_utc TIMESTAMP, fcr_up DOUBLE);
INSERT INTO ts_4hourly VALUES
    ('2025-12-31 20:00', 1.0), ('2026-01-01 00:00', 2.0), ('2026-01-01 12:00', 3.0),
    ('2026-01-02 00:00', 4.0), ('2026-01-02 08:00', 5.0), ('2026-01-02 20:00', 6.0),
    ('2026-01-03 00:00', 7.0), ('2026-01-03 04:00', 8.0);

-- fixed
SELECT timestamp_utc AS dt, fcr_up
FROM ts_4hourly
WHERE timestamp_utc >= TIMESTAMP '2026-01-01' AND timestamp_utc < TIMESTAMP '2026-01-03'
ORDER BY timestamp_utc;

-- faulty
SELECT timestamp_utc AS dt, fcr_up
FROM ts_4hourly
WHERE timestamp_utc >= TIMESTAMP '2026-01-01' AND timestamp_utc <= TIMESTAMP '2026-01-02'
ORDER BY timestamp_utc;
