# 50 survivors from `wowperf`, seed 20261229

## 1. 1648054aaca6

Query, line 12: join_type, `INNER JOIN -> FULL JOIN`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... _code = s.report_code) AND (p.fight_id = s.fight_id) AND (p.actor_id = s.actor_id) AND (p."role" = 'tank')))) [-INNER-]{+FULL+} JOIN fights AS f ON (((f.report_code = s.report_code) AND (f.fight_id = s.fight_id)))) INNER JOIN damage_take ... _id = t.source_id)))) WHERE (a.actor_type = 'NPC') ORDER BY s.report_code, s.fight_id, s.actor_id, t.ts, t.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, s.actor_id, t.ts - f.start_ms, a.game_id,
   7         coalesce(a.sub_type = 'Boss', false)
   8  FROM seats s
   9  JOIN players p
  10    ON p.report_code = s.report_code AND p.fight_id = s.fight_id AND p.actor_id = s.actor_id
  11   AND p.role = 'tank'
  12  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  13  JOIN damage_taken t
  14    ON t.report_code = s.report_code AND t.fight_id = s.fight_id AND t.target_id = s.actor_id
  15   AND t.ability_id = 1 AND t.ts <= f.start_ms + s.alive_ms
  16  JOIN actors a
  17    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  18  WHERE a.actor_type = 'NPC'
  19  ORDER BY s.report_code, s.fight_id, s.actor_id, t.ts, t.seq
```

## 2. 9af19dc73359

Query, line 3: filter_drop, `drop condition 1 of 3`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, f.start_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE (([-encounter_id = $1) AND (-]difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = 'others') AND ( ... ight_id = h.fight_id) AND (h.ts >= v.start_ms)))) ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  hits AS (
   7    SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id,
   8           t.tick IS TRUE AS tick, p.start_ms,
   9           CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
  10           CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y,
  11           coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) AS size,
  12           CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
  13           CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS max_health
  14    FROM damage_taken t
  15    JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  16    JOIN players l
  17      ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  18    WHERE t.ability_id IN (SELECT unnest(?)) AND coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0
  19  )
  20  SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
  21         coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.tick, h.x, h.y,
  22         h.size, h.health, h.max_health
  23  FROM hits h
  24  ASOF LEFT JOIN phase_visits v
  25    ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
  26  ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

## 3. 3c35f69a2583

Query, line 13: comparison, `= -> >=`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... id)))) WHERE (NOT EXISTS(SELECT 1 FROM buff_bands AS b WHERE ((b.report_code = s.report_code) AND (b.fight_id [-=-]{+>=+} s.fight_id) AND (b.source_id = s.actor_id) AND (b.ability_id = x.ability_id) AND ((b.target_id = s.actor_id) OR (b.start_ms > f.start_ms)))))
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT DISTINCT s.report_code, s.fight_id, s.actor_id, x.ability_id
   7  FROM seats s
   8  JOIN auras x
   9    ON x.report_code = s.report_code AND x.fight_id = s.fight_id AND x.actor_id = s.actor_id
  10  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  11  WHERE NOT EXISTS (
  12    SELECT 1 FROM buff_bands b
  13    WHERE b.report_code = s.report_code AND b.fight_id = s.fight_id
  14      AND b.source_id = s.actor_id AND b.ability_id = x.ability_id
  15      AND (b.target_id = s.actor_id OR b.start_ms > f.start_ms)
  16  )
```

## 4. 3ae31d4131ae

View `main.target_damage`, line 19: comparison, `= -> <=`

Read by 1 tests, such as `tests/lab/test_views.py::test_a_target_s_damage_counts_shields_once_by_phase_up_to_the_loss`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, d.ts, d.target_id, (COALESCE(d.amount, 0) + COALESCE(d.absorbe ... )), false) AS is_boss, sum(p.damage) AS damage FROM (((phased AS p INNER JOIN fights AS f ON (((f.report_code [-=-]{+<=+} p.report_code) AND (f.fight_id = p.fight_id)))) INNER JOIN pull_reach AS r ON (((r.report_code = p.report_cod ...  r.reach_ms))) GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id, a.game_id
```

Original:

```text
   1  WITH hits AS (SELECT d.report_code, d.fight_id, d.ts, d.target_id, (COALESCE(d.amount, 0) + COALESCE(d.absorbed, 0)) AS damage FROM damage_done AS d WHERE (CAST(d.subtracts AS BOOLEAN) IS DISTINCT FROM true)), phased AS (SELECT h.report_code, h.fight_id, h.ts, h.target_id, h.damage, w.phase_id FROM (hits AS h ASOF LEFT JOIN phase_windows AS w ON (((w.report_code = h.report_code) AND (w.fight_id = h.fight_id) AND (h.ts >= w.start_ms))))) SELECT p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id, a.game_id, any_value(a."name") AS "name", COALESCE(bool_or((a.sub_type = 'Boss')), false) AS is_boss, sum(p.damage) AS damage FROM (((phased AS p INNER JOIN fights AS f ON (((f.report_code = p.report_code) AND (f.fight_id = p.fight_id)))) INNER JOIN pull_reach AS r ON (((r.report_code = p.report_code) AND (r.fight_id = p.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = p.report_code) AND (a.fight_id = p.fight_id) AND (a.actor_id = p.target_id)))) WHERE ((a.actor_type = 'NPC') AND (p.ts <= (f.start_ms + r.reach_ms))) GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id, a.game_id
```

## 5. 680765825d4d

Query, line 10: null_as_value, `= -> IS NOT DISTINCT FROM`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... ss'), false) FROM ((((seats AS s INNER JOIN players AS p ON (((p.report_code = s.report_code) AND (p.fight_id [-=-]{+IS NOT DISTINCT FROM+} s.fight_id) AND (p.actor_id = s.actor_id) AND (p."role" = 'tank')))) INNER JOIN fights AS f ON (((f.report_co ... _id = t.source_id)))) WHERE (a.actor_type = 'NPC') ORDER BY s.report_code, s.fight_id, s.actor_id, t.ts, t.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, s.actor_id, t.ts - f.start_ms, a.game_id,
   7         coalesce(a.sub_type = 'Boss', false)
   8  FROM seats s
   9  JOIN players p
  10    ON p.report_code = s.report_code AND p.fight_id = s.fight_id AND p.actor_id = s.actor_id
  11   AND p.role = 'tank'
  12  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  13  JOIN damage_taken t
  14    ON t.report_code = s.report_code AND t.fight_id = s.fight_id AND t.target_id = s.actor_id
  15   AND t.ability_id = 1 AND t.ts <= f.start_ms + s.alive_ms
  16  JOIN actors a
  17    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  18  WHERE a.actor_type = 'NPC'
  19  ORDER BY s.report_code, s.fight_id, s.actor_id, t.ts, t.seq
```

## 6. 5cae6ad1b08c

Query, line 42: comparison, `= -> >=`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM figh ... LTER (WHERE (NOT h.tick))) ELSE NULL END AS high_share FROM ((met AS m LEFT JOIN icons AS i ON ((i.ability_id [-=-]{+>=+} m.ability_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  icons AS (
   7    SELECT b.ability_id, min(b.icon) AS icon
   8    FROM abilities b
   9    WHERE b.report_code IN (SELECT report_code FROM pulls)
  10    GROUP BY b.ability_id
  11  ),
  12  hits AS (
  13    SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
  14           CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
  15                     AND t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) > 0
  16                THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
  17                     / t.max_hit_points END AS share
  18    FROM damage_taken t
  19    JOIN pulls p
  20      ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  21    LEFT JOIN actors a
  22      ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  23     AND a.actor_type = 'NPC' AND a.game_id > 0
  24  ),
  25  met AS (
  26    SELECT ability_id FROM hits
  27    UNION
  28    SELECT d.killing_ability_id
  29    FROM death_kinds d
  30    JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  31    WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
  32  )
  33  SELECT m.ability_id, any_value(i.icon) AS icon,
  34         coalesce(list(DISTINCT h.caster ORDER BY h.caster)
  35                  FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
  36         coalesce(bool_or(h.tick), false) AS over_time,
  37         median(h.share) FILTER (WHERE NOT h.tick) AS share,
  38         CASE WHEN count(h.share) FILTER (WHERE NOT h.tick) >= 10
  39              THEN quantile_cont(h.share, 0.9) FILTER (WHERE NOT h.tick)
  40         END AS high_share
  41  FROM met m
  42  LEFT JOIN icons i ON i.ability_id = m.ability_id
  43  LEFT JOIN hits h ON h.ability_id = m.ability_id
  44  GROUP BY m.ability_id
  45  ORDER BY m.ability_id
```

## 7. f8761d98e345

Query, line 9: join_type, `INNER JOIN -> LEFT JOIN`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... M ((((seats AS s INNER JOIN fights AS f ON (((f.report_code = s.report_code) AND (f.fight_id = s.fight_id)))) [-INNER-]{+LEFT+} JOIN enemy_casts AS c ON (((c.report_code = s.report_code) AND (c.fight_id = s.fight_id)))) INNER JOIN actors ... ))) WHERE ((c.event_type = 'cast') AND (b."name" IS NOT NULL)) ORDER BY s.report_code, s.fight_id, c.ts, c.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, b.name, c.ts - f.start_ms, c.ability_id
   7  FROM seats s
   8  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9  JOIN enemy_casts c ON c.report_code = s.report_code AND c.fight_id = s.fight_id
  10  JOIN actors a
  11    ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.source_id
  12   AND a.actor_type = 'NPC' AND a.game_id <> 0
  13  JOIN abilities b ON b.report_code = c.report_code AND b.ability_id = c.ability_id
  14  WHERE c.event_type = 'cast' AND b.name IS NOT NULL
  15  ORDER BY s.report_code, s.fight_id, c.ts, c.seq
```

## 8. a7415213844d

Query, line 11: null_as_value, `= -> IS NOT DISTINCT FROM`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ...  AND (c.fight_id = s.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = c.report_code) AND (a.fight_id [-=-]{+IS NOT DISTINCT FROM+} c.fight_id) AND (a.actor_id = c.source_id) AND (a.actor_type = 'NPC') AND (a.game_id != 0)))) INNER JOIN abil ... ))) WHERE ((c.event_type = 'cast') AND (b."name" IS NOT NULL)) ORDER BY s.report_code, s.fight_id, c.ts, c.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, b.name, c.ts - f.start_ms, c.ability_id
   7  FROM seats s
   8  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9  JOIN enemy_casts c ON c.report_code = s.report_code AND c.fight_id = s.fight_id
  10  JOIN actors a
  11    ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.source_id
  12   AND a.actor_type = 'NPC' AND a.game_id <> 0
  13  JOIN abilities b ON b.report_code = c.report_code AND b.ability_id = c.ability_id
  14  WHERE c.event_type = 'cast' AND b.name IS NOT NULL
  15  ORDER BY s.report_code, s.fight_id, c.ts, c.seq
```

## 9. ce616005b969

Query, line 11: join_type, `INNER JOIN -> LEFT JOIN`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... id, ((p.ts - f.start_ms) // 1000) AS "second", (avg(p.x) / 100) AS x, (avg(p.y) / 100) AS y FROM ((seats AS s [-INNER-]{+LEFT+} JOIN fights AS f ON (((f.report_code = s.report_code) AND (f.fight_id = s.fight_id)))) INNER JOIN positions A ... >= min(from_ms)) AND ((at_ms + 5000) <= min(least(alive_ms, COALESCE(end_ms, alive_ms))))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  
   3  seats AS (
   4    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   5           unnest(?) AS alive_ms
   6  ),
   7  places AS (
   8    SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // 1000 AS second,
   9           avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  10    FROM seats s
  11    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  12    JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
  13     AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  14    GROUP BY ALL
  15  ),
  16  steps AS (
  17    SELECT *, second - lag(second) OVER one AS since,
  18           sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  19    FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
  20  ),
  21  paces AS (
  22    SELECT report_code, fight_id, actor_id,
  23           unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  24    FROM steps WHERE since <= 3
  25  ),
  26  windows AS (
  27    SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
  28           w.end_ms - f.start_ms AS end_ms, v.lived_ms
  29    FROM phase_windows w
  30    JOIN phase_visits v
  31      ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  32    JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
  33  ),
  34  placed AS (
  35    SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
  36           p.second * 1000 - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  37    FROM paces p
  38    JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
  39     AND s.actor_id = p.actor_id
  40    LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
  41     AND p.second * 1000 >= w.start_ms AND p.second * 1000 < w.end_ms
  42  )
  43  SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // 5000)::INTEGER AS win,
  44         (min(second * 1000 - in_phase_ms) + win * 5000)::INTEGER AS at_ms,
  45         5 * avg(yards) FILTER (yards < 14) AS yards,
  46         max(yards) AS fastest, arg_max(second, (yards, -second))::INTEGER AS fastest_at
  47  FROM placed
  48  GROUP BY report_code, fight_id, actor_id, phase_id, win
  49  HAVING count(*) FILTER (yards < 14) >= 3 AND at_ms >= min(from_ms)
  50     AND at_ms + 5000 <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
  51  ORDER BY ALL
```

## 10. b7380538cc92

Query, line 26: order_drop, `drop ORDER BY key 2`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, f.start_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT ... ort_code = h.report_code) AND (v.fight_id = h.fight_id) AND (h.ts >= v.start_ms)))) ORDER BY h.report_code, h.[-fight_id, h.-]target_id, h.ts, h.seq
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  hits AS (
   7    SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id,
   8           t.tick IS TRUE AS tick, p.start_ms,
   9           CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
  10           CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y,
  11           coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) AS size,
  12           CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
  13           CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS max_health
  14    FROM damage_taken t
  15    JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  16    JOIN players l
  17      ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  18    WHERE t.ability_id IN (SELECT unnest(?)) AND coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0
  19  )
  20  SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
  21         coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.tick, h.x, h.y,
  22         h.size, h.health, h.max_health
  23  FROM hits h
  24  ASOF LEFT JOIN phase_visits v
  25    ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
  26  ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

## 11. 8b264b94a1ac

Query, line 13: comparison, `= -> >=`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, f.start_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT ... or = 2)) THEN ((t.hit_points + COALESCE(t.amount, 0))) ELSE NULL END AS health, CASE  WHEN ((t.resource_actor [-=-]{+>=+} 2)) THEN (t.max_hit_points) ELSE NULL END AS max_health FROM ((damage_taken AS t INNER JOIN pulls AS p ON ((( ... ight_id = h.fight_id) AND (h.ts >= v.start_ms)))) ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  hits AS (
   7    SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id,
   8           t.tick IS TRUE AS tick, p.start_ms,
   9           CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
  10           CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y,
  11           coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) AS size,
  12           CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
  13           CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS max_health
  14    FROM damage_taken t
  15    JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  16    JOIN players l
  17      ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  18    WHERE t.ability_id IN (SELECT unnest(?)) AND coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0
  19  )
  20  SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
  21         coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.tick, h.x, h.y,
  22         h.size, h.health, h.max_health
  23  FROM hits h
  24  ASOF LEFT JOIN phase_visits v
  25    ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
  26  ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

## 12. 43d622ae0b24

Query, line 3: logic, `AND -> OR`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH dead AS (SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.killing_ability_id AS ability_id FROM (SELECT * FROM death_detail WHERE ((encounter_id = $1) AND (difficulty = $2) AND [-(((-]{+((+}side = 'ours') [-AND-]{+OR+} (report_code = ANY(SELECT unnest($3[-))))-]{+)))+} OR ((side = 'others') AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))))) AS d WHERE (d.bef ...  AND d.ts) AND ((COALESCE(t.amount, 0) + COALESCE(t.absorbed, 0)) > 0)))) FROM dead AS d GROUP BY d.ability_id
```

Original:

```text
   1  WITH dead AS (
   2    SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.killing_ability_id AS ability_id
   3    FROM (SELECT * FROM death_detail WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) d
   4    WHERE d.before_loss AND d.killing_ability_id IN (SELECT unnest(?))
   5  )
   6  SELECT d.ability_id, count(*), count(*) FILTER (WHERE EXISTS (
   7           SELECT 1 FROM damage_taken t
   8           WHERE t.report_code = d.report_code AND t.fight_id = d.fight_id
   9             AND t.target_id = d.actor_id AND t.ability_id = d.ability_id
  10             AND t.tick IS NOT TRUE AND t.ts BETWEEN d.ts - ? AND d.ts AND coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0
  11         ))
  12  FROM dead d
  13  GROUP BY d.ability_id
```

## 13. 7c111fe93d5f

Query, line 4: join_type, `INNER JOIN -> FULL JOIN`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, f.start_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT ... nnest($3)))) OR ((side = 'others') AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))))) AS f [-INNER-]{+FULL+} JOIN pull_reach AS r ON (((r.report_code = f.report_code) AND (r.fight_id = f.fight_id))))), hits AS (SELECT  ... ight_id = h.fight_id) AND (h.ts >= v.start_ms)))) ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  hits AS (
   7    SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id,
   8           t.tick IS TRUE AS tick, p.start_ms,
   9           CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
  10           CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y,
  11           coalesce(t.amount, 0) + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) AS size,
  12           CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
  13           CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS max_health
  14    FROM damage_taken t
  15    JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  16    JOIN players l
  17      ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  18    WHERE t.ability_id IN (SELECT unnest(?)) AND coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0
  19  )
  20  SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
  21         coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.tick, h.x, h.y,
  22         h.size, h.health, h.max_health
  23  FROM hits h
  24  ASOF LEFT JOIN phase_visits v
  25    ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
  26  ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
```

## 14. e66f489de9c2

Query, line 6: comparison, `= -> <=`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d ...  AND (f.fight_id = d.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = d.report_code) AND (a.fight_id [-=-]{+<=+} d.fight_id) AND (a.actor_id = d.target_id)))) WHERE ((a.actor_type = 'NPC') AND (a.sub_type = 'Boss') AND (CA ... t_id = f.fight_id)))) WHERE ((f.encounter_id = $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id
```

Original:

```text
   1  WITH hits AS (
   2    SELECT d.report_code, d.fight_id, d.ts - f.start_ms AS at_ms, d.amount
   3    FROM damage_done d
   4    JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
   5    JOIN actors a
   6      ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
   7    WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
   8      AND f.encounter_id = ? AND f.difficulty = ?
   9  ),
  10  dealt AS (SELECT report_code, fight_id, sum(amount) AS dealt FROM hits GROUP BY ALL)
  11  SELECT f.report_code, f.fight_id, f.size, coalesce(d.dealt, 0)::BIGINT, f.boss_percentage
  12  FROM fights f
  13  LEFT JOIN dealt d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
  14  WHERE f.encounter_id = ? AND f.difficulty = ?
  15  ORDER BY f.report_code, f.fight_id
```

## 15. 428f127eceaa

Query, line 11: comparison, `= -> <=`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... .y) / 100) AS y FROM ((seats AS s INNER JOIN fights AS f ON (((f.report_code = s.report_code) AND (f.fight_id [-=-]{+<=+} s.fight_id)))) INNER JOIN positions AS p ON (((p.report_code = s.report_code) AND (p.fight_id = s.fight_id) A ... >= min(from_ms)) AND ((at_ms + 5000) <= min(least(alive_ms, COALESCE(end_ms, alive_ms))))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  
   3  seats AS (
   4    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   5           unnest(?) AS alive_ms
   6  ),
   7  places AS (
   8    SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // 1000 AS second,
   9           avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  10    FROM seats s
  11    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  12    JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
  13     AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  14    GROUP BY ALL
  15  ),
  16  steps AS (
  17    SELECT *, second - lag(second) OVER one AS since,
  18           sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  19    FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
  20  ),
  21  paces AS (
  22    SELECT report_code, fight_id, actor_id,
  23           unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  24    FROM steps WHERE since <= 3
  25  ),
  26  windows AS (
  27    SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
  28           w.end_ms - f.start_ms AS end_ms, v.lived_ms
  29    FROM phase_windows w
  30    JOIN phase_visits v
  31      ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  32    JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
  33  ),
  34  placed AS (
  35    SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
  36           p.second * 1000 - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  37    FROM paces p
  38    JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
  39     AND s.actor_id = p.actor_id
  40    LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
  41     AND p.second * 1000 >= w.start_ms AND p.second * 1000 < w.end_ms
  42  )
  43  SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // 5000)::INTEGER AS win,
  44         (min(second * 1000 - in_phase_ms) + win * 5000)::INTEGER AS at_ms,
  45         5 * avg(yards) FILTER (yards < 14) AS yards,
  46         max(yards) AS fastest, arg_max(second, (yards, -second))::INTEGER AS fastest_at
  47  FROM placed
  48  GROUP BY report_code, fight_id, actor_id, phase_id, win
  49  HAVING count(*) FILTER (yards < 14) >= 3 AND at_ms >= min(from_ms)
  50     AND at_ms + 5000 <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
  51  ORDER BY ALL
```

## 16. f8f889ab0196

View `main.pooled_defensives`, line 9: comparison, `= -> <=`

Read by 2 tests, such as `tests/lab/test_views.py::test_defensive_states_are_pooled_per_player_and_ability_up_to_each_loss`

The change, as DuckDB prints it:

```text
SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability ... ) AS faded, count_star() FILTER (WHERE (x.state = 'pressed')) AS pressed, count_star() FILTER (WHERE (x.state [-=-]{+<=+} 'cooldown')) AS cooldown, count_star() FILTER (WHERE (x.state = 'unjudged')) AS unjudged, count_star() FILTER ... rt_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name"
```

Original:

```text
   1  SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name" AS ability_name, count_star() AS deaths, count_star() FILTER (WHERE (x.state = 'ready')) AS ready, count_star() FILTER (WHERE (x.state = 'held')) AS held, count_star() FILTER (WHERE (x.state = 'faded')) AS faded, count_star() FILTER (WHERE (x.state = 'pressed')) AS pressed, count_star() FILTER (WHERE (x.state = 'cooldown')) AS cooldown, count_star() FILTER (WHERE (x.state = 'unjudged')) AS unjudged, count_star() FILTER (WHERE (x.state = 'unseen')) AS unseen FROM (((death_defensives AS x INNER JOIN death_kinds AS d ON (((d.report_code = x.report_code) AND (d.fight_id = x.fight_id) AND (d.actor_id = x.actor_id) AND (d.ts = x.ts)))) INNER JOIN fights AS f ON (((f.report_code = x.report_code) AND (f.fight_id = x.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = x.report_code) AND (p.fight_id = x.fight_id) AND (p.actor_id = x.actor_id)))) WHERE d.before_loss GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name"
```

## 17. c7f1bc4500be

View `main.death_detail`, line 8: join_type, `INNER JOIN -> RIGHT JOIN`

Read by 55 tests, such as `tests/lab/test_views.py::test_a_death_reads_with_its_player_its_ability_and_its_moment_into_the_pull`

The change, as DuckDB prints it:

```text
SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id, p."name", p."server", p.cl ... AS ability_name, d.max_hit_points, d.killing_hit, d.window_damage, d.took_ms, d.hits FROM (((death_kinds AS d [-INNER-]{+RIGHT+} JOIN fights AS f ON (((f.report_code = d.report_code) AND (f.fight_id = d.fight_id)))) LEFT JOIN players AS p ... ))) LEFT JOIN abilities AS a ON (((a.report_code = d.report_code) AND (a.ability_id = d.killing_ability_id))))
```

Original:

```text
   1  SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id, p."name", p."server", p.class_name, p.spec, p."role", d.death_order, d.ts, (d.ts - f.start_ms) AS at_ms, d.before_loss, d.is_loss, d.kind, d.killing_ability_id, a."name" AS ability_name, d.max_hit_points, d.killing_hit, d.window_damage, d.took_ms, d.hits FROM (((death_kinds AS d INNER JOIN fights AS f ON (((f.report_code = d.report_code) AND (f.fight_id = d.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = d.report_code) AND (p.fight_id = d.fight_id) AND (p.actor_id = d.actor_id)))) LEFT JOIN abilities AS a ON (((a.report_code = d.report_code) AND (a.ability_id = d.killing_ability_id))))
```

## 18. c31081c33a18

Query, line 7: join_type, `INNER JOIN -> LEFT JOIN`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id) SELECT t.report_code, t.fight_id, a.g ... amage_taken AS t ON (((t.report_code = p.report_code) AND (t.fight_id = p.fight_id) AND (t.ability_id = 1)))) [-INNER-]{+LEFT+} JOIN actors AS a ON (((a.report_code = t.report_code) AND (a.fight_id = t.fight_id) AND (a.actor_id = t.sourc ... source_actor = 2) AND (t.x IS NOT NULL) AND (t.y IS NOT NULL)) ORDER BY t.report_code, t.fight_id, t.ts, t.seq
```

Original:

```text
   1  WITH pulls AS (SELECT unnest(?) AS report_code, unnest(?) AS fight_id)
   2  SELECT t.report_code, t.fight_id, a.game_id, t.ts - f.start_ms, t.x / 100, t.y / 100
   3  FROM pulls p
   4  JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
   5  JOIN damage_taken t
   6    ON t.report_code = p.report_code AND t.fight_id = p.fight_id AND t.ability_id = 1
   7  JOIN actors a
   8    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
   9  WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss'
  10    AND t.resource_actor = 2 AND t.x IS NOT NULL AND t.y IS NOT NULL
  11  ORDER BY t.report_code, t.fight_id, t.ts, t.seq
```

## 19. 70d77aa9763d

Query, line 1: comparison, `= -> >=`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT d.report_code, d.fight_id, d.target_id, (d.ts - f.start_ms), (min(c.ts) - f.start_ms) FROM ((deaths AS  ... er_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side [-=-]{+>=+} 'others') AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))))) AS f INNER JOIN pull_reach AS ... d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

Original:

```text
   1  SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, min(c.ts) - f.start_ms FROM deaths d JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = d.report_code AND f.fight_id = d.fight_id AND f.side = 'ours' LEFT JOIN casts c ON c.report_code = d.report_code AND c.fight_id = d.fight_id AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

## 20. 3aa250539a28

Query, line 3: filter_drop, `drop condition 2 of 4`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE ((side = 'ours'[-) AND (encounter_id = $1-]) AND (difficulty = $2) AND (report_code = ANY(SELECT unnest($3))))) AS f INNER JOIN pull_reach AS r ON (((r.r ... lity_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  icons AS (
   7    SELECT b.ability_id, min(b.icon) AS icon
   8    FROM abilities b
   9    WHERE b.report_code IN (SELECT report_code FROM pulls)
  10    GROUP BY b.ability_id
  11  ),
  12  hits AS (
  13    SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
  14           CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
  15                     AND t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) > 0
  16                THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
  17                     / t.max_hit_points END AS share
  18    FROM damage_taken t
  19    JOIN pulls p
  20      ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  21    LEFT JOIN actors a
  22      ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  23     AND a.actor_type = 'NPC' AND a.game_id > 0
  24  ),
  25  met AS (
  26    SELECT ability_id FROM hits
  27    UNION
  28    SELECT d.killing_ability_id
  29    FROM death_kinds d
  30    JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  31    WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
  32  )
  33  SELECT m.ability_id, any_value(i.icon) AS icon,
  34         coalesce(list(DISTINCT h.caster ORDER BY h.caster)
  35                  FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
  36         coalesce(bool_or(h.tick), false) AS over_time,
  37         median(h.share) FILTER (WHERE NOT h.tick) AS share,
  38         CASE WHEN count(h.share) FILTER (WHERE NOT h.tick) >= 10
  39              THEN quantile_cont(h.share, 0.9) FILTER (WHERE NOT h.tick)
  40         END AS high_share
  41  FROM met m
  42  LEFT JOIN icons i ON i.ability_id = m.ability_id
  43  LEFT JOIN hits h ON h.ability_id = m.ability_id
  44  GROUP BY m.ability_id
  45  ORDER BY m.ability_id
```

## 21. 31f5d011b5f2

Query, line 18: logic, `AND -> OR`

Read by 14 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id), lived AS (SE ...  0) AS BIGINT) AS spent_ms FROM (lived AS l LEFT JOIN phase_windows AS w ON (((w.report_code = l.report_code) [-AND-]{+OR+} (w.fight_id = l.fight_id)))) GROUP BY l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH seats AS (
   2    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id
   3  ),
   4  lived AS (
   5    SELECT s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms,
   6           least(r.reach_ms, coalesce(min(d.ts) - f.start_ms, r.reach_ms)) AS alive_ms
   7    FROM seats s
   8    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9    JOIN pull_reach r ON r.report_code = s.report_code AND r.fight_id = s.fight_id
  10    LEFT JOIN death_kinds d
  11      ON d.report_code = s.report_code AND d.fight_id = s.fight_id AND d.actor_id = s.actor_id
  12    GROUP BY s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms
  13  )
  14  SELECT l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id,
  15         coalesce(sum(greatest(least(w.end_ms, l.start_ms + l.alive_ms) - w.start_ms, 0)), 0)
  16           ::BIGINT AS spent_ms
  17  FROM lived l
  18  LEFT JOIN phase_windows w ON w.report_code = l.report_code AND w.fight_id = l.fight_id
  19  GROUP BY l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id
  20  ORDER BY ALL
```

## 22. f7d4722230a0

Query, line 9: comparison, `= -> <=`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... AS s INNER JOIN auras AS x ON (((x.report_code = s.report_code) AND (x.fight_id = s.fight_id) AND (x.actor_id [-=-]{+<=+} s.actor_id)))) INNER JOIN fights AS f ON (((f.report_code = s.report_code) AND (f.fight_id = s.fight_id)))) W ... s.actor_id) AND (b.ability_id = x.ability_id) AND ((b.target_id = s.actor_id) OR (b.start_ms > f.start_ms)))))
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT DISTINCT s.report_code, s.fight_id, s.actor_id, x.ability_id
   7  FROM seats s
   8  JOIN auras x
   9    ON x.report_code = s.report_code AND x.fight_id = s.fight_id AND x.actor_id = s.actor_id
  10  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  11  WHERE NOT EXISTS (
  12    SELECT 1 FROM buff_bands b
  13    WHERE b.report_code = s.report_code AND b.fight_id = s.fight_id
  14      AND b.source_id = s.actor_id AND b.ability_id = x.ability_id
  15      AND (b.target_id = s.actor_id OR b.start_ms > f.start_ms)
  16  )
```

## 23. b4ad48c4b686

Query, line 32: comparison, `= -> <=`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... .report_code) AND (v.fight_id = w.fight_id) AND (v.seq = w.seq)))) INNER JOIN fights AS f ON (((f.report_code [-=-]{+<=+} w.report_code) AND (f.fight_id = w.fight_id))))), placed AS (SELECT p.*, s.alive_ms, w.phase_id, COALESCE(w.s ... >= min(from_ms)) AND ((at_ms + 5000) <= min(least(alive_ms, COALESCE(end_ms, alive_ms))))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  
   3  seats AS (
   4    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   5           unnest(?) AS alive_ms
   6  ),
   7  places AS (
   8    SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // 1000 AS second,
   9           avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  10    FROM seats s
  11    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  12    JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
  13     AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  14    GROUP BY ALL
  15  ),
  16  steps AS (
  17    SELECT *, second - lag(second) OVER one AS since,
  18           sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  19    FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
  20  ),
  21  paces AS (
  22    SELECT report_code, fight_id, actor_id,
  23           unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  24    FROM steps WHERE since <= 3
  25  ),
  26  windows AS (
  27    SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
  28           w.end_ms - f.start_ms AS end_ms, v.lived_ms
  29    FROM phase_windows w
  30    JOIN phase_visits v
  31      ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  32    JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
  33  ),
  34  placed AS (
  35    SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
  36           p.second * 1000 - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  37    FROM paces p
  38    JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
  39     AND s.actor_id = p.actor_id
  40    LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
  41     AND p.second * 1000 >= w.start_ms AND p.second * 1000 < w.end_ms
  42  )
  43  SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // 5000)::INTEGER AS win,
  44         (min(second * 1000 - in_phase_ms) + win * 5000)::INTEGER AS at_ms,
  45         5 * avg(yards) FILTER (yards < 14) AS yards,
  46         max(yards) AS fastest, arg_max(second, (yards, -second))::INTEGER AS fastest_at
  47  FROM placed
  48  GROUP BY report_code, fight_id, actor_id, phase_id, win
  49  HAVING count(*) FILTER (yards < 14) >= 3 AND at_ms >= min(from_ms)
  50     AND at_ms + 5000 <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
  51  ORDER BY ALL
```

## 24. 7366020dc238

Query, line 2: arithmetic, `- -> +`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts [---]{+++} f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON (((f.report_code = d.report_ ... t_id = m.fight_id) AND (m.at_ms >= g.at_ms)))) ORDER BY m.report_code, m.fight_id, m.kind, m.at_ms, m.phase_id
```

Original:

```text
   1  WITH hits AS (
   2    SELECT d.report_code, d.fight_id, d.ts - f.start_ms AS at_ms, d.amount
   3    FROM damage_done d
   4    JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
   5    JOIN actors a
   6      ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
   7    WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
   8      AND f.encounter_id = ? AND f.difficulty = ?
   9  ),
  10  going AS (
  11    SELECT DISTINCT report_code, fight_id, at_ms,
  12           sum(amount) OVER (PARTITION BY report_code, fight_id ORDER BY at_ms) AS dealt
  13    FROM hits
  14  ),
  15  pulls AS (
  16    SELECT r.report_code, r.fight_id, r.reach_ms FROM pull_reach r
  17    WHERE r.report_code || '#' || r.fight_id IN (SELECT unnest(?))
  18  ),
  19  moments AS (
  20    SELECT report_code, fight_id, 'step' AS kind, NULL::INTEGER AS phase_id,
  21           unnest(range(0, reach_ms, 5000)) AS at_ms
  22    FROM pulls
  23    UNION ALL
  24    SELECT report_code, fight_id, 'end', NULL, reach_ms FROM pulls
  25    UNION ALL
  26    SELECT p.report_code, p.fight_id, 'opening', o.phase_id, o.opened_at_ms
  27    FROM pulls p
  28    JOIN phase_openings o ON o.report_code = p.report_code AND o.fight_id = p.fight_id
  29    WHERE o.opened_at_ms < p.reach_ms
  30  )
  31  SELECT m.report_code, m.fight_id, m.kind, m.phase_id, m.at_ms::BIGINT,
  32         coalesce(g.dealt, 0)::BIGINT
  33  FROM moments m
  34  ASOF LEFT JOIN going g
  35    ON g.report_code = m.report_code AND g.fight_id = m.fight_id AND m.at_ms >= g.at_ms
  36  ORDER BY m.report_code, m.fight_id, m.kind, m.at_ms, m.phase_id
```

## 25. cd32e93be381

Query, line 12: comparison, `= -> >=`

Read by 7 tests, such as `tests/lab/test_placement_rows.py::test_a_second_s_place_is_the_middle_of_its_rows_and_its_yards_those_since_the_last`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... f.report_code = s.report_code) AND (f.fight_id = s.fight_id)))) INNER JOIN positions AS p ON (((p.report_code [-=-]{+>=+} s.report_code) AND (p.fight_id = s.fight_id) AND (p.actor_id = s.actor_id) AND (p.ts BETWEEN f.start_ms AND ( ...  "second", x, y, CASE  WHEN ((since <= 3)) THEN ((moved / since)) ELSE NULL END FROM steps ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  
   3  seats AS (
   4    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   5           unnest(?) AS alive_ms
   6  ),
   7  places AS (
   8    SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // 1000 AS second,
   9           avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  10    FROM seats s
  11    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  12    JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
  13     AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  14    GROUP BY ALL
  15  ),
  16  steps AS (
  17    SELECT *, second - lag(second) OVER one AS since,
  18           sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  19    FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
  20  ),
  21  paces AS (
  22    SELECT report_code, fight_id, actor_id,
  23           unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  24    FROM steps WHERE since <= 3
  25  ) SELECT report_code, fight_id, actor_id, second, x, y, CASE WHEN since <= 3 THEN moved / since END FROM steps ORDER BY ALL
```

## 26. 86a068e36b68

Query, line 5: comparison, `= -> >=`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... .fight_id) AND (v.seq = w.seq)))) INNER JOIN fights AS f ON (((f.report_code = w.report_code) AND (f.fight_id [-=-]{+>=+} w.fight_id)))) WHERE ("row"(w.report_code, w.fight_id) = ANY(SELECT "row"(report_code, fight_id) FROM seats)) ORDER BY w.report_code, w.fight_id, w.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  ) SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms, w.end_ms - f.start_ms, v.lived_ms FROM phase_windows w JOIN phase_visits v ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id WHERE (w.report_code, w.fight_id) IN (SELECT (report_code, fight_id) FROM seats) ORDER BY w.report_code, w.fight_id, w.seq
```

## 27. bec731d63cea

Query, line 9: null_as_value, `= -> IS NOT DISTINCT FROM`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... report_code, s.fight_id, s.actor_id, x.ability_id FROM ((seats AS s INNER JOIN auras AS x ON (((x.report_code [-=-]{+IS NOT DISTINCT FROM+} s.report_code) AND (x.fight_id = s.fight_id) AND (x.actor_id = s.actor_id)))) INNER JOIN fights AS f ON (((f. ... s.actor_id) AND (b.ability_id = x.ability_id) AND ((b.target_id = s.actor_id) OR (b.start_ms > f.start_ms)))))
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT DISTINCT s.report_code, s.fight_id, s.actor_id, x.ability_id
   7  FROM seats s
   8  JOIN auras x
   9    ON x.report_code = s.report_code AND x.fight_id = s.fight_id AND x.actor_id = s.actor_id
  10  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  11  WHERE NOT EXISTS (
  12    SELECT 1 FROM buff_bands b
  13    WHERE b.report_code = s.report_code AND b.fight_id = s.fight_id
  14      AND b.source_id = s.actor_id AND b.ability_id = x.ability_id
  15      AND (b.target_id = s.actor_id OR b.start_ms > f.start_ms)
  16  )
```

## 28. b901c627f0a4

Query, line 13: logic, `AND -> OR`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d ...  0) AS BIGINT), f.boss_percentage FROM (fights AS f LEFT JOIN dealt AS d ON (((d.report_code = f.report_code) [-AND-]{+OR+} (d.fight_id = f.fight_id)))) WHERE ((f.encounter_id = $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id
```

Original:

```text
   1  WITH hits AS (
   2    SELECT d.report_code, d.fight_id, d.ts - f.start_ms AS at_ms, d.amount
   3    FROM damage_done d
   4    JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
   5    JOIN actors a
   6      ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
   7    WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
   8      AND f.encounter_id = ? AND f.difficulty = ?
   9  ),
  10  dealt AS (SELECT report_code, fight_id, sum(amount) AS dealt FROM hits GROUP BY ALL)
  11  SELECT f.report_code, f.fight_id, f.size, coalesce(d.dealt, 0)::BIGINT, f.boss_percentage
  12  FROM fights f
  13  LEFT JOIN dealt d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
  14  WHERE f.encounter_id = ? AND f.difficulty = ?
  15  ORDER BY f.report_code, f.fight_id
```

## 29. 0720915a0ca4

Query, line 1: null_as_value, `= -> IS NOT DISTINCT FROM`

Read by 46 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, outcome, reach_ms FROM boss_pulls WHERE ((encounter_id = $1) AND (difficulty [-=-]{+IS NOT DISTINCT FROM+} $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = 'others') AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))) AND true) ORDER BY COLUMNS(*)
```

Original:

```text
   1  SELECT report_code, fight_id, outcome, reach_ms FROM boss_pulls WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?)))) AND TRUE ORDER BY ALL
```

## 30. e44469530ade

Query, line 11: comparison, `= -> >=`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... ) AS to_ms FROM (((buff_bands AS b INNER JOIN seats AS s ON (((s.report_code = b.report_code) AND (s.fight_id [-=-]{+>=+} b.fight_id) AND (s.actor_id = b.target_id)))) INNER JOIN fights AS f ON (((f.report_code = b.report_code) AND ... AND (least((b.end_ms - f.start_ms), s.alive_ms) > greatest((b.start_ms - f.start_ms), 0))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT b.report_code, b.fight_id, b.target_id, b.ability_id,
   7         greatest(b.start_ms - f.start_ms, 0) AS from_ms,
   8         least(b.end_ms - f.start_ms, s.alive_ms) AS to_ms
   9  FROM buff_bands b
  10  JOIN seats s
  11    ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.target_id
  12  JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
  13  LEFT JOIN actors a
  14    ON a.report_code = b.report_code AND a.fight_id = b.fight_id AND a.actor_id = b.source_id
  15  WHERE coalesce(a.pet_owner, b.source_id) = b.target_id
  16    AND b.ability_id NOT IN (SELECT unnest(?))
  17    AND least(b.end_ms - f.start_ms, s.alive_ms) > greatest(b.start_ms - f.start_ms, 0)
  18  ORDER BY ALL
```

## 31. 798796858b11

Query, line 1: comparison, `= -> >=`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, bool_or(kill) AS killed, min(boss_percentage) FILTER (WHERE (NOT kill)) AS best FROM fights WHERE ((side = 'ours') AND (encounter_id = $1) AND (difficulty [-=-]{+>=+} $2) AND (report_code = ANY(SELECT unnest($3)))) GROUP BY report_code
```

Original:

```text
   1  SELECT report_code, bool_or(kill) AS killed, min(boss_percentage) FILTER (WHERE NOT kill) AS best FROM fights WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?)) GROUP BY report_code
```

## 32. c20a3a071732

Query, line 1: filter_drop, `drop condition 2 of 2`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT c.report_code, c.fight_id, c.source_id, c.ability_id, (c.ts - f.start_ms) FROM (casts AS c INNER JOIN ( ... d))))) AS f ON (((f.report_code = c.report_code) AND (f.fight_id = c.fight_id) AND (c.ts < f.cut_ms)))) WHERE [-((-]{+(+}c.event_type = 'cast')[- AND (c.ability_id = ANY(SELECT unnest($5))))-] ORDER BY c.report_code, c.fight_id, c.ts, c.seq
```

Original:

```text
   1  SELECT c.report_code, c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms FROM casts c JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = c.report_code AND f.fight_id = c.fight_id AND c.ts < f.cut_ms WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) ORDER BY c.report_code, c.fight_id, c.ts, c.seq
```

## 33. f56ddeec5986

Query, line 3: comparison, `= -> >=`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE ((side = 'ours') AND (encounter_id [-=-]{+>=+} $1) AND (difficulty = $2) AND (report_code = ANY(SELECT unnest($3))))) AS f INNER JOIN pull_reach AS r ON ((( ... lity_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  icons AS (
   7    SELECT b.ability_id, min(b.icon) AS icon
   8    FROM abilities b
   9    WHERE b.report_code IN (SELECT report_code FROM pulls)
  10    GROUP BY b.ability_id
  11  ),
  12  hits AS (
  13    SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
  14           CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
  15                     AND t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) > 0
  16                THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
  17                     / t.max_hit_points END AS share
  18    FROM damage_taken t
  19    JOIN pulls p
  20      ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  21    LEFT JOIN actors a
  22      ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  23     AND a.actor_type = 'NPC' AND a.game_id > 0
  24  ),
  25  met AS (
  26    SELECT ability_id FROM hits
  27    UNION
  28    SELECT d.killing_ability_id
  29    FROM death_kinds d
  30    JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  31    WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
  32  )
  33  SELECT m.ability_id, any_value(i.icon) AS icon,
  34         coalesce(list(DISTINCT h.caster ORDER BY h.caster)
  35                  FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
  36         coalesce(bool_or(h.tick), false) AS over_time,
  37         median(h.share) FILTER (WHERE NOT h.tick) AS share,
  38         CASE WHEN count(h.share) FILTER (WHERE NOT h.tick) >= 10
  39              THEN quantile_cont(h.share, 0.9) FILTER (WHERE NOT h.tick)
  40         END AS high_share
  41  FROM met m
  42  LEFT JOIN icons i ON i.ability_id = m.ability_id
  43  LEFT JOIN hits h ON h.ability_id = m.ability_id
  44  GROUP BY m.ability_id
  45  ORDER BY m.ability_id
```

## 34. 6156b7dbe99f

Query, line 8: comparison, `= -> >=`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... d, b."name", (t.ts - f.start_ms), t.ability_id FROM ((((seats AS s INNER JOIN fights AS f ON (((f.report_code [-=-]{+>=+} s.report_code) AND (f.fight_id = s.fight_id)))) INNER JOIN damage_taken AS t ON (((t.report_code = s.report_c ...  AND (NOT COALESCE(t.tick, false)) AND (b."name" IS NOT NULL)) ORDER BY s.report_code, s.fight_id, t.ts, t.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, b.name, t.ts - f.start_ms, t.ability_id
   7  FROM seats s
   8  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9  JOIN damage_taken t
  10    ON t.report_code = s.report_code AND t.fight_id = s.fight_id AND t.target_id = s.actor_id
  11  JOIN actors a
  12    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  13  JOIN abilities b ON b.report_code = t.report_code AND b.ability_id = t.ability_id
  14  WHERE a.actor_type = 'NPC' AND NOT coalesce(t.tick, false) AND b.name IS NOT NULL
  15  ORDER BY s.report_code, s.fight_id, t.ts, t.seq
```

## 35. febd2237ab6c

Query, line 12: null_as_value, `<> -> IS DISTINCT FROM`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... _code) AND (a.fight_id = c.fight_id) AND (a.actor_id = c.source_id) AND (a.actor_type = 'NPC') AND (a.game_id [-!=-]{+IS DISTINCT FROM+} 0)))) INNER JOIN abilities AS b ON (((b.report_code = c.report_code) AND (b.ability_id = c.ability_id)))) WHERE ((c.event_type = 'cast') AND (b."name" IS NOT NULL)) ORDER BY s.report_code, s.fight_id, c.ts, c.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, b.name, c.ts - f.start_ms, c.ability_id
   7  FROM seats s
   8  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9  JOIN enemy_casts c ON c.report_code = s.report_code AND c.fight_id = s.fight_id
  10  JOIN actors a
  11    ON a.report_code = c.report_code AND a.fight_id = c.fight_id AND a.actor_id = c.source_id
  12   AND a.actor_type = 'NPC' AND a.game_id <> 0
  13  JOIN abilities b ON b.report_code = c.report_code AND b.ability_id = c.ability_id
  14  WHERE c.event_type = 'cast' AND b.name IS NOT NULL
  15  ORDER BY s.report_code, s.fight_id, c.ts, c.seq
```

## 36. 6f6061423067

Query, line 16: null_as_value, `= -> IS NOT DISTINCT FROM`

Read by 13 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ...  (((f.report_code = b.report_code) AND (f.fight_id = b.fight_id)))) LEFT JOIN actors AS a ON (((a.report_code [-=-]{+IS NOT DISTINCT FROM+} b.report_code) AND (a.fight_id = b.fight_id) AND (a.actor_id = b.source_id))))) SELECT g.report_code, g.fight ...  = ANY(SELECT unnest($5))) OR ((p.actor_id IS NOT NULL) AND (g.giver_id != g.target_id)))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  ),
   6  given AS (
   7    SELECT b.report_code, b.fight_id, b.target_id, b.ability_id,
   8           coalesce(a.pet_owner, b.source_id) AS giver_id,
   9           greatest(b.start_ms - f.start_ms, 0) AS start_ms,
  10           least(b.end_ms - f.start_ms, s.alive_ms) AS end_ms
  11    FROM buff_bands b
  12    JOIN seats s
  13      ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.target_id
  14    JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
  15    LEFT JOIN actors a
  16      ON a.report_code = b.report_code AND a.fight_id = b.fight_id AND a.actor_id = b.source_id
  17  )
  18  SELECT g.report_code, g.fight_id, g.target_id, g.ability_id, p.class_name, p.spec,
  19         g.giver_id = g.target_id AS is_own, g.start_ms, g.end_ms
  20  FROM given g
  21  LEFT JOIN players p
  22    ON p.report_code = g.report_code AND p.fight_id = g.fight_id AND p.actor_id = g.giver_id
  23  WHERE g.end_ms > g.start_ms
  24    AND (g.ability_id IN (SELECT unnest(?))
  25         OR (p.actor_id IS NOT NULL AND g.giver_id <> g.target_id))
  26  ORDER BY ALL
```

## 37. d2b78fe4675c

Query, line 9: comparison, `= -> <=`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ...  t.grp, t.ability_id, t."name", t.state FROM (death_defensives AS t INNER JOIN seats AS s ON (((s.report_code [-=-]{+<=+} t.report_code) AND (s.fight_id = t.fight_id) AND (s.actor_id = t.actor_id)))) WHERE (t.grp IN ('own', 'consumable')) ORDER BY t.fight_id, t.ts, t.grp, t."name", t.ability_id
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT t.fight_id, t.ts, t.grp, t.ability_id, t.name, t.state
   7  FROM death_defensives t
   8  JOIN seats s
   9    ON s.report_code = t.report_code AND s.fight_id = t.fight_id AND s.actor_id = t.actor_id
  10  WHERE t.grp IN ('own', 'consumable')
  11  ORDER BY t.fight_id, t.ts, t.grp, t.name, t.ability_id
```

## 38. 7bc3d782a3c2

Query, line 13: filter_drop, `drop condition 4 of 4`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... positions AS p ON (((p.report_code = s.report_code) AND (p.fight_id = s.fight_id) AND (p.actor_id = s.actor_id[-) AND (p.ts BETWEEN f.start_ms AND (f.start_ms + s.alive_ms)))))-]{+))))+} GROUP BY ALL), steps AS (SELECT *, ("second" - lag("second") OVER (PARTITION BY report_code, fight_id, actor_ ... >= min(from_ms)) AND ((at_ms + 5000) <= min(least(alive_ms, COALESCE(end_ms, alive_ms))))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  
   3  seats AS (
   4    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   5           unnest(?) AS alive_ms
   6  ),
   7  places AS (
   8    SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // 1000 AS second,
   9           avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  10    FROM seats s
  11    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  12    JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
  13     AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  14    GROUP BY ALL
  15  ),
  16  steps AS (
  17    SELECT *, second - lag(second) OVER one AS since,
  18           sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  19    FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
  20  ),
  21  paces AS (
  22    SELECT report_code, fight_id, actor_id,
  23           unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  24    FROM steps WHERE since <= 3
  25  ),
  26  windows AS (
  27    SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
  28           w.end_ms - f.start_ms AS end_ms, v.lived_ms
  29    FROM phase_windows w
  30    JOIN phase_visits v
  31      ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  32    JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
  33  ),
  34  placed AS (
  35    SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
  36           p.second * 1000 - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  37    FROM paces p
  38    JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
  39     AND s.actor_id = p.actor_id
  40    LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
  41     AND p.second * 1000 >= w.start_ms AND p.second * 1000 < w.end_ms
  42  )
  43  SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // 5000)::INTEGER AS win,
  44         (min(second * 1000 - in_phase_ms) + win * 5000)::INTEGER AS at_ms,
  45         5 * avg(yards) FILTER (yards < 14) AS yards,
  46         max(yards) AS fastest, arg_max(second, (yards, -second))::INTEGER AS fastest_at
  47  FROM placed
  48  GROUP BY report_code, fight_id, actor_id, phase_id, win
  49  HAVING count(*) FILTER (yards < 14) >= 3 AND at_ms >= min(from_ms)
  50     AND at_ms + 5000 <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
  51  ORDER BY ALL
```

## 39. a5f71e8d1d17

Query, line 11: filter_drop, `drop condition 3 of 3`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... ROM (((buff_bands AS b INNER JOIN seats AS s ON (((s.report_code = b.report_code) AND (s.fight_id = b.fight_id[-) AND (s.actor_id = b.target_id-])))) INNER JOIN fights AS f ON (((f.report_code = b.report_code) AND (f.fight_id = b.fight_id)))) LEFT JOIN ac ... AND (least((b.end_ms - f.start_ms), s.alive_ms) > greatest((b.start_ms - f.start_ms), 0))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT b.report_code, b.fight_id, b.target_id, b.ability_id,
   7         greatest(b.start_ms - f.start_ms, 0) AS from_ms,
   8         least(b.end_ms - f.start_ms, s.alive_ms) AS to_ms
   9  FROM buff_bands b
  10  JOIN seats s
  11    ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.target_id
  12  JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
  13  LEFT JOIN actors a
  14    ON a.report_code = b.report_code AND a.fight_id = b.fight_id AND a.actor_id = b.source_id
  15  WHERE coalesce(a.pet_owner, b.source_id) = b.target_id
  16    AND b.ability_id NOT IN (SELECT unnest(?))
  17    AND least(b.end_ms - f.start_ms, s.alive_ms) > greatest(b.start_ms - f.start_ms, 0)
  18  ORDER BY ALL
```

## 40. 4b3b1f6dad22

Query, line 21: join_type, `LEFT JOIN -> FULL JOIN`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM figh ...  JOIN pulls AS p ON (((p.report_code = t.report_code) AND (p.fight_id = t.fight_id) AND (t.ts <= p.cut_ms)))) [-LEFT-]{+FULL+} JOIN actors AS a ON (((a.report_code = t.report_code) AND (a.fight_id = t.fight_id) AND (a.actor_id = t.sourc ... lity_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  icons AS (
   7    SELECT b.ability_id, min(b.icon) AS icon
   8    FROM abilities b
   9    WHERE b.report_code IN (SELECT report_code FROM pulls)
  10    GROUP BY b.ability_id
  11  ),
  12  hits AS (
  13    SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
  14           CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
  15                     AND t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) > 0
  16                THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
  17                     / t.max_hit_points END AS share
  18    FROM damage_taken t
  19    JOIN pulls p
  20      ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  21    LEFT JOIN actors a
  22      ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  23     AND a.actor_type = 'NPC' AND a.game_id > 0
  24  ),
  25  met AS (
  26    SELECT ability_id FROM hits
  27    UNION
  28    SELECT d.killing_ability_id
  29    FROM death_kinds d
  30    JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  31    WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
  32  )
  33  SELECT m.ability_id, any_value(i.icon) AS icon,
  34         coalesce(list(DISTINCT h.caster ORDER BY h.caster)
  35                  FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
  36         coalesce(bool_or(h.tick), false) AS over_time,
  37         median(h.share) FILTER (WHERE NOT h.tick) AS share,
  38         CASE WHEN count(h.share) FILTER (WHERE NOT h.tick) >= 10
  39              THEN quantile_cont(h.share, 0.9) FILTER (WHERE NOT h.tick)
  40         END AS high_share
  41  FROM met m
  42  LEFT JOIN icons i ON i.ability_id = m.ability_id
  43  LEFT JOIN hits h ON h.ability_id = m.ability_id
  44  GROUP BY m.ability_id
  45  ORDER BY m.ability_id
```

## 41. 2d57ec64233d

Query, line 5: join_type, `INNER JOIN -> RIGHT JOIN`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... N phase_visits AS v ON (((v.report_code = w.report_code) AND (v.fight_id = w.fight_id) AND (v.seq = w.seq)))) [-INNER-]{+RIGHT+} JOIN fights AS f ON (((f.report_code = w.report_code) AND (f.fight_id = w.fight_id)))) WHERE ("row"(w.report_code, w.fight_id) = ANY(SELECT "row"(report_code, fight_id) FROM seats)) ORDER BY w.report_code, w.fight_id, w.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  ) SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms, w.end_ms - f.start_ms, v.lived_ms FROM phase_windows w JOIN phase_visits v ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id WHERE (w.report_code, w.fight_id) IN (SELECT (report_code, fight_id) FROM seats) ORDER BY w.report_code, w.fight_id, w.seq
```

## 42. 09209102c13d

Query, line 6: aggregate, `min() -> max()`

Read by 14 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id), lived AS (SELECT s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms, least(r.reach_ms, COALESCE(([-min-]{+max+}(d.ts) - f.start_ms), r.reach_ms)) AS alive_ms FROM (((seats AS s INNER JOIN fights AS f ON (((f.report_code = ... _id)))) GROUP BY l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH seats AS (
   2    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id
   3  ),
   4  lived AS (
   5    SELECT s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms,
   6           least(r.reach_ms, coalesce(min(d.ts) - f.start_ms, r.reach_ms)) AS alive_ms
   7    FROM seats s
   8    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9    JOIN pull_reach r ON r.report_code = s.report_code AND r.fight_id = s.fight_id
  10    LEFT JOIN death_kinds d
  11      ON d.report_code = s.report_code AND d.fight_id = s.fight_id AND d.actor_id = s.actor_id
  12    GROUP BY s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms
  13  )
  14  SELECT l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id,
  15         coalesce(sum(greatest(least(w.end_ms, l.start_ms + l.alive_ms) - w.start_ms, 0)), 0)
  16           ::BIGINT AS spent_ms
  17  FROM lived l
  18  LEFT JOIN phase_windows w ON w.report_code = l.report_code AND w.fight_id = l.fight_id
  19  GROUP BY l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id
  20  ORDER BY ALL
```

## 43. b5c3fb067f10

Query, line 31: comparison, `= -> >=`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ...  f.start_ms) AS end_ms, v.lived_ms FROM ((phase_windows AS w INNER JOIN phase_visits AS v ON (((v.report_code [-=-]{+>=+} w.report_code) AND (v.fight_id = w.fight_id) AND (v.seq = w.seq)))) INNER JOIN fights AS f ON (((f.report_cod ... >= min(from_ms)) AND ((at_ms + 5000) <= min(least(alive_ms, COALESCE(end_ms, alive_ms))))) ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  
   3  seats AS (
   4    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   5           unnest(?) AS alive_ms
   6  ),
   7  places AS (
   8    SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // 1000 AS second,
   9           avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  10    FROM seats s
  11    JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  12    JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
  13     AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  14    GROUP BY ALL
  15  ),
  16  steps AS (
  17    SELECT *, second - lag(second) OVER one AS since,
  18           sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  19    FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
  20  ),
  21  paces AS (
  22    SELECT report_code, fight_id, actor_id,
  23           unnest(range(second - since + 1, second + 1)) AS second, moved / since AS yards
  24    FROM steps WHERE since <= 3
  25  ),
  26  windows AS (
  27    SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
  28           w.end_ms - f.start_ms AS end_ms, v.lived_ms
  29    FROM phase_windows w
  30    JOIN phase_visits v
  31      ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  32    JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
  33  ),
  34  placed AS (
  35    SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
  36           p.second * 1000 - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  37    FROM paces p
  38    JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
  39     AND s.actor_id = p.actor_id
  40    LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
  41     AND p.second * 1000 >= w.start_ms AND p.second * 1000 < w.end_ms
  42  )
  43  SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // 5000)::INTEGER AS win,
  44         (min(second * 1000 - in_phase_ms) + win * 5000)::INTEGER AS at_ms,
  45         5 * avg(yards) FILTER (yards < 14) AS yards,
  46         max(yards) AS fastest, arg_max(second, (yards, -second))::INTEGER AS fastest_at
  47  FROM placed
  48  GROUP BY report_code, fight_id, actor_id, phase_id, win
  49  HAVING count(*) FILTER (yards < 14) >= 3 AND at_ms >= min(from_ms)
  50     AND at_ms + 5000 <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
  51  ORDER BY ALL
```

## 44. 3212706dfbfb

Query, line 1: comparison, `= -> <=`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec FROM (players AS p INNER JOIN (SELECT f.rep ... ll_reach AS r ON (((r.report_code = f.report_code) AND (r.fight_id = f.fight_id))))) AS f ON (((f.report_code [-=-]{+<=+} p.report_code) AND (f.fight_id = p.fight_id)))) ORDER BY p.report_code, p.fight_id, p.actor_id
```

Original:

```text
   1  SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec FROM players p JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id ORDER BY p.report_code, p.fight_id, p.actor_id
```

## 45. 314c229bfabb

Query, line 9: comparison, `= -> <=`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... e, d.fight_id, a.game_id, d.ts, f.start_ms FROM ((damage_done AS d INNER JOIN fights AS f ON (((f.report_code [-=-]{+<=+} d.report_code) AND (f.fight_id = d.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = d.report_code) A ... report_code, h.fight_id, h.game_id, w.seq, h.start_ms ORDER BY h.report_code, h.fight_id, h.game_id, min(h.ts)
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  ),
   6  hits AS (
   7    SELECT d.report_code, d.fight_id, a.game_id, d.ts, f.start_ms
   8    FROM damage_done d
   9    JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
  10    JOIN actors a
  11      ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
  12     AND a.actor_type = 'NPC' AND a.sub_type = 'Boss'
  13    WHERE (d.report_code, d.fight_id) IN (SELECT (report_code, fight_id) FROM seats)
  14  )
  15  SELECT h.report_code, h.fight_id, h.game_id, min(h.ts) - h.start_ms, max(h.ts) - h.start_ms
  16  FROM hits h
  17  ASOF LEFT JOIN phase_windows w
  18    ON w.report_code = h.report_code AND w.fight_id = h.fight_id AND h.ts >= w.start_ms
  19  GROUP BY h.report_code, h.fight_id, h.game_id, w.seq, h.start_ms
  20  ORDER BY h.report_code, h.fight_id, h.game_id, min(h.ts)
```

## 46. 6a4f45f48221

Query, line 10: comparison, `= -> <=`

Read by 13 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... AS h INNER JOIN seats AS s ON (((s.report_code = h.report_code) AND (s.fight_id = h.fight_id) AND (s.actor_id [-=-]{+<=+} h.actor_id)))) INNER JOIN fights AS f ON (((f.report_code = h.report_code) AND (f.fight_id = h.fight_id) AND  ... de = h.report_code) AND (v.fight_id = h.fight_id) AND (h.ts >= v.start_ms)))) GROUP BY ALL ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  ),
   6  hits AS (
   7    SELECT h.report_code, h.fight_id, h.actor_id, h.ts, f.start_ms, a.game_id, h.damage
   8    FROM player_hits h
   9    JOIN seats s
  10      ON s.report_code = h.report_code AND s.fight_id = h.fight_id AND s.actor_id = h.actor_id
  11    JOIN fights f
  12      ON f.report_code = h.report_code AND f.fight_id = h.fight_id
  13     AND h.ts <= f.start_ms + s.alive_ms
  14    JOIN actors a
  15      ON a.report_code = h.report_code AND a.fight_id = h.fight_id AND a.actor_id = h.target_id
  16    WHERE a.actor_type = 'NPC'
  17  )
  18  SELECT h.report_code, h.fight_id, h.actor_id, v.phase_id,
  19         coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms) AS in_phase_ms,
  20         h.game_id, sum(h.damage)::BIGINT AS damage
  21  FROM hits h
  22  ASOF LEFT JOIN phase_visits v
  23    ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
  24  GROUP BY ALL
  25  ORDER BY ALL
```

## 47. 5aa63a6dee2d

Query, line 15: comparison, `= -> >=`

Read by 13 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ...  <= (f.start_ms + s.alive_ms))))) INNER JOIN actors AS a ON (((a.report_code = h.report_code) AND (a.fight_id [-=-]{+>=+} h.fight_id) AND (a.actor_id = h.target_id)))) WHERE (a.actor_type = 'NPC')) SELECT h.report_code, h.fight_id, ... de = h.report_code) AND (v.fight_id = h.fight_id) AND (h.ts >= v.start_ms)))) GROUP BY ALL ORDER BY COLUMNS(*)
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  ),
   6  hits AS (
   7    SELECT h.report_code, h.fight_id, h.actor_id, h.ts, f.start_ms, a.game_id, h.damage
   8    FROM player_hits h
   9    JOIN seats s
  10      ON s.report_code = h.report_code AND s.fight_id = h.fight_id AND s.actor_id = h.actor_id
  11    JOIN fights f
  12      ON f.report_code = h.report_code AND f.fight_id = h.fight_id
  13     AND h.ts <= f.start_ms + s.alive_ms
  14    JOIN actors a
  15      ON a.report_code = h.report_code AND a.fight_id = h.fight_id AND a.actor_id = h.target_id
  16    WHERE a.actor_type = 'NPC'
  17  )
  18  SELECT h.report_code, h.fight_id, h.actor_id, v.phase_id,
  19         coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms) AS in_phase_ms,
  20         h.game_id, sum(h.damage)::BIGINT AS damage
  21  FROM hits h
  22  ASOF LEFT JOIN phase_visits v
  23    ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
  24  GROUP BY ALL
  25  ORDER BY ALL
```

## 48. 7917ed43f427

Query, line 13: filter_drop, `drop condition 1 of 2`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS ... = t.report_code) AND (a.fight_id = t.fight_id) AND (a.actor_id = t.source_id)))) INNER JOIN abilities AS b ON [-(((b.report_code = t.report_code) AND (-]{+((+}b.ability_id = t.ability_id[-))))-]{+)))+} WHERE ((a.actor_type = 'NPC') AND (NOT COALESCE(t.tick, false)) AND (b."name" IS NOT NULL)) ORDER BY s.report_code, s.fight_id, t.ts, t.seq
```

Original:

```text
   1  WITH 
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT s.report_code, s.fight_id, b.name, t.ts - f.start_ms, t.ability_id
   7  FROM seats s
   8  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
   9  JOIN damage_taken t
  10    ON t.report_code = s.report_code AND t.fight_id = s.fight_id AND t.target_id = s.actor_id
  11  JOIN actors a
  12    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  13  JOIN abilities b ON b.report_code = t.report_code AND b.ability_id = t.ability_id
  14  WHERE a.actor_type = 'NPC' AND NOT coalesce(t.tick, false) AND b.name IS NOT NULL
  15  ORDER BY s.report_code, s.fight_id, t.ts, t.seq
```

## 49. 7069248e9b96

Query, line 22: logic, `AND -> OR`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM figh ... p.fight_id = t.fight_id) AND (t.ts <= p.cut_ms)))) LEFT JOIN actors AS a ON (((a.report_code = t.report_code) [-AND-]{+OR+} (a.fight_id = t.fight_id) [-AND-]{+OR+} (a.actor_id = t.source_id) [-AND-]{+OR+} (a.actor_type = 'NPC') [-AND-]{+OR+} (a.game_id > 0))))), met AS ((SELECT ability_id FROM hits) UNION (SELECT d.killing_ability_id FROM (death_kin ... lity_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
```

Original:

```text
   1  WITH pulls AS (
   2    SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
   3    FROM (SELECT * FROM fights WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))) f
   4    JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
   5  ),
   6  icons AS (
   7    SELECT b.ability_id, min(b.icon) AS icon
   8    FROM abilities b
   9    WHERE b.report_code IN (SELECT report_code FROM pulls)
  10    GROUP BY b.ability_id
  11  ),
  12  hits AS (
  13    SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
  14           CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
  15                     AND t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0) > 0
  16                THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
  17                     / t.max_hit_points END AS share
  18    FROM damage_taken t
  19    JOIN pulls p
  20      ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  21    LEFT JOIN actors a
  22      ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
  23     AND a.actor_type = 'NPC' AND a.game_id > 0
  24  ),
  25  met AS (
  26    SELECT ability_id FROM hits
  27    UNION
  28    SELECT d.killing_ability_id
  29    FROM death_kinds d
  30    JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  31    WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
  32  )
  33  SELECT m.ability_id, any_value(i.icon) AS icon,
  34         coalesce(list(DISTINCT h.caster ORDER BY h.caster)
  35                  FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
  36         coalesce(bool_or(h.tick), false) AS over_time,
  37         median(h.share) FILTER (WHERE NOT h.tick) AS share,
  38         CASE WHEN count(h.share) FILTER (WHERE NOT h.tick) >= 10
  39              THEN quantile_cont(h.share, 0.9) FILTER (WHERE NOT h.tick)
  40         END AS high_share
  41  FROM met m
  42  LEFT JOIN icons i ON i.ability_id = m.ability_id
  43  LEFT JOIN hits h ON h.ability_id = m.ability_id
  44  GROUP BY m.ability_id
  45  ORDER BY m.ability_id
```

## 50. 975774dee865

Query, line 14: comparison, `= -> <=`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d ...  JOIN dealt AS d ON (((d.report_code = f.report_code) AND (d.fight_id = f.fight_id)))) WHERE ((f.encounter_id [-=-]{+<=+} $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id
```

Original:

```text
   1  WITH hits AS (
   2    SELECT d.report_code, d.fight_id, d.ts - f.start_ms AS at_ms, d.amount
   3    FROM damage_done d
   4    JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
   5    JOIN actors a
   6      ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
   7    WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
   8      AND f.encounter_id = ? AND f.difficulty = ?
   9  ),
  10  dealt AS (SELECT report_code, fight_id, sum(amount) AS dealt FROM hits GROUP BY ALL)
  11  SELECT f.report_code, f.fight_id, f.size, coalesce(d.dealt, 0)::BIGINT, f.boss_percentage
  12  FROM fights f
  13  LEFT JOIN dealt d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
  14  WHERE f.encounter_id = ? AND f.difficulty = ?
  15  ORDER BY f.report_code, f.fight_id
```
