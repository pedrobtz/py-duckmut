-- https://github.com/candelahq/candela/commit/6af7d31bdbf88a9731d1625b87a3e6919d3b4fbe
-- Apache-2.0; see LICENSE-Apache-2.0
-- This file was changed: README.md says how the query differs from the project's.
--
-- Without a project to filter by, the list had no traces, not those of every project.

-- tables
-- parameters: [{"project": ""}, {"project": "api"}]
CREATE TABLE spans (
    span_id VARCHAR NOT NULL, trace_id VARCHAR NOT NULL, start_time TIMESTAMP NOT NULL,
    project_id VARCHAR DEFAULT ''
);
INSERT INTO spans VALUES
    ('1', 't1', '2026-07-01 10:00', 'web'), ('2', 't1', '2026-07-01 10:01', 'web'),
    ('3', 't2', '2026-07-01 11:00', 'api'), ('4', 't3', '2026-07-01 12:00', ''),
    ('5', 't4', '2026-06-30 12:00', 'api');

-- fixed
SELECT trace_id, MIN(start_time) AS start_time, COUNT(*) AS spans
FROM spans
WHERE ($project = '' OR project_id = $project) AND start_time >= TIMESTAMP '2026-07-01' AND start_time <= TIMESTAMP '2026-07-02'
GROUP BY trace_id
ORDER BY MIN(start_time) DESC;

-- faulty
SELECT trace_id, MIN(start_time) AS start_time, COUNT(*) AS spans
FROM spans
WHERE project_id = $project AND start_time >= TIMESTAMP '2026-07-01' AND start_time <= TIMESTAMP '2026-07-02'
GROUP BY trace_id
ORDER BY MIN(start_time) DESC;
