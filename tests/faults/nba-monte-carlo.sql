-- https://github.com/matsonj/nba-monte-carlo/commit/fbae8ed84996535fb4976a647f2b6a14bf01ccf4
-- MIT; see README.md
--
-- The sixth team of a conference counted as one that has to play for its place.

-- tables
CREATE TABLE wins (scenario_id INTEGER, conf VARCHAR, winning_team VARCHAR, wins INTEGER);
INSERT INTO wins
SELECT scenario, conf, conf || team, 60 - 3 * team + scenario
FROM range(1, 3) s(scenario), (VALUES ('East'), ('West')) c(conf), range(1, 13) t(team);

-- fixed
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY scenario_id, conf ORDER BY wins DESC) AS season_rank
    FROM wins
)
SELECT *,
    CASE WHEN season_rank <= 10 THEN 1 ELSE 0 END AS made_playoffs,
    CASE WHEN season_rank BETWEEN 7 AND 10 THEN 1 ELSE 0 END AS made_play_in
FROM ranked;

-- faulty
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY scenario_id, conf ORDER BY wins DESC) AS season_rank
    FROM wins
)
SELECT *,
    CASE WHEN season_rank <= 10 THEN 1 ELSE 0 END AS made_playoffs,
    CASE WHEN season_rank BETWEEN 6 AND 10 THEN 1 ELSE 0 END AS made_play_in
FROM ranked;
