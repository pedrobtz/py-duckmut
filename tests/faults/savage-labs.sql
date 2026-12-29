-- https://github.com/robsavage619/savage-labs/commit/9dffa33a59f812832e04cf28089befa3f98368af
-- MIT; see README.md
--
-- A night's sleep was joined to the recovery of the same date, not to its own. A night with two
-- sessions gave each of them the recovery of both.

-- tables
CREATE TABLE sleep (
    id VARCHAR PRIMARY KEY, night_date DATE NOT NULL, hours DOUBLE, is_nap BOOLEAN DEFAULT FALSE
);
INSERT INTO sleep VALUES
    ('s1', '2026-09-09', 7.5, FALSE), ('s2', '2026-09-10', 5.0, FALSE),
    ('s3', '2026-09-10', 2.5, FALSE), ('s4', '2026-09-11', 8.0, NULL),
    ('s5', '2026-09-11', 0.5, TRUE), ('s6', '2026-09-12', 6.0, FALSE);
CREATE TABLE recovery (
    id VARCHAR PRIMARY KEY, sleep_id VARCHAR, date DATE NOT NULL, spo2 DOUBLE
);
INSERT INTO recovery VALUES
    ('r1', 's1', '2026-09-09', 95.0), ('r2', 's2', '2026-09-10', 96.0),
    ('r3', 's3', '2026-09-10', 93.0), ('r4', 's4', '2026-09-11', 97.0);

-- fixed
SELECT s.night_date, r.spo2, s.hours
FROM sleep s LEFT JOIN recovery r ON r.sleep_id = s.id
WHERE s.night_date >= DATE '2026-09-09'
  AND COALESCE(s.is_nap, FALSE) = FALSE
ORDER BY s.night_date;

-- faulty
SELECT s.night_date, r.spo2, s.hours
FROM sleep s LEFT JOIN recovery r ON r.date = s.night_date
WHERE s.night_date >= DATE '2026-09-09'
  AND COALESCE(s.is_nap, FALSE) = FALSE
ORDER BY s.night_date;
