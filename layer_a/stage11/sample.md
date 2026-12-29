# 75 survivors from two public projects, seed 20261229

## 1. c6a5d1babd0c

`wowperf`. Query, line 23: text, `'NPC' -> 'NPC_duckmut'`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE ((side = 'ours') AND  ... LEFT JOIN actors AS a ON (((a.report_code = t.report_code) AND (a.fight_id = t.fight_id) AND (a.actor_id = t.source_id) AND (a.actor_type = [-'NPC'-]{+'NPC_duckmut'+}) AND (a.game_id > 0))))), met AS ((SELECT ability_id FROM hits) UNION (SELECT d.killing_ability_id FROM (death_kinds AS d INNER JOIN pulls  ... AS i ON ((i.ability_id = m.ability_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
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

## 2. a0c4682dcc93

`sydney-bus-reliability`. View `service_day`, line 246: text, `'saturday' -> 'saturday_duckmut'`

Read by 30 tests, such as `tests/analysis/test_marts_sql.py::test_service_day_picks_the_snapshot_the_merger_used`

The change, as DuckDB prints it:

```text
WITH "days" AS (SELECT DISTINCT service_date FROM fact_trip WHERE (service_date >= CAST('2026-09-17' AS date))) SELECT "days".service_date,  ... ROM calendar_exclusion WHERE (exclusion_type = 'public_holiday')))) THEN ('public_holiday') WHEN ((isodow("days".service_date) = 6)) THEN ('[-saturday-]{+saturday_duckmut+}') WHEN ((isodow("days".service_date) = 7)) THEN ('sunday') WHEN (("days".service_date = ANY(SELECT "day" FROM term_weekday))) THEN ('term_weekday') ELSE 'holiday_weekday' END AS day_type FROM "days"
```

Original:

```text
   1  WITH "days" AS (SELECT DISTINCT service_date FROM fact_trip WHERE (service_date >= CAST('2026-09-17' AS date))) SELECT "days".service_date, COALESCE((SELECT max(valid_from) FROM "snapshot" WHERE (check_date <= "days".service_date)), (SELECT min(valid_from) FROM "snapshot")) AS stop_time_valid_from, COALESCE((SELECT max(valid_from) FROM "snapshot" WHERE (has_trips AND (check_date <= "days".service_date))), (SELECT min(valid_from) FROM "snapshot" WHERE has_trips)) AS trip_valid_from, (NOT EXISTS(SELECT 1 FROM "snapshot" WHERE (check_date <= "days".service_date))) AS timetable_borrowed, CASE  WHEN (("days".service_date = ANY(SELECT "day" FROM calendar_exclusion WHERE (exclusion_type = 'public_holiday')))) THEN ('public_holiday') WHEN ((isodow("days".service_date) = 6)) THEN ('saturday') WHEN ((isodow("days".service_date) = 7)) THEN ('sunday') WHEN (("days".service_date = ANY(SELECT "day" FROM term_weekday))) THEN ('term_weekday') ELSE 'holiday_weekday' END AS day_type FROM "days"
```

## 3. 56e1b94a0864

`sydney-bus-reliability`. View `dim_trip`, line 108: order_reverse, `ORDER BY key 1: DESC -> ASC`

Read by 30 tests, such as `tests/analysis/test_marts_sql.py::test_school_trip_follows_its_route`

The change, as DuckDB prints it:

```text
SELECT * EXCLUDE (valid_from) FROM dim_trip_all QUALIFY (row_number() OVER (PARTITION BY trip_id ORDER BY valid_from [-DESC-]{+ASC+}) = 1)
```

Original:

```text
   1  SELECT * EXCLUDE (valid_from) FROM dim_trip_all QUALIFY (row_number() OVER (PARTITION BY trip_id ORDER BY valid_from DESC) = 1)
```

## 4. 1f6690375099

`wowperf`. Query, line 7: text, `'NPC' -> 'NPC_duckmut'`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON ((( ... OIN actors AS a ON (((a.report_code = d.report_code) AND (a.fight_id = d.fight_id) AND (a.actor_id = d.target_id)))) WHERE ((a.actor_type = [-'NPC'-]{+'NPC_duckmut'+}) AND (a.sub_type = 'Boss') AND (CAST(d.subtracts AS BOOLEAN) IS DISTINCT FROM true) AND (f.encounter_id = $1) AND (f.difficulty = $2))), de ... e = f.report_code) AND (d.fight_id = f.fight_id)))) WHERE ((f.encounter_id = $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id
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

## 5. 5463f1cc4734

`wowperf`. Query, line 1: text, `'#' -> '#_duckmut'`

Read by 46 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, outcome, reach_ms FROM boss_pulls WHERE ((encounter_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = 'others') AND (((report_code || [-'#'-]{+'#_duckmut'+}) || fight_id) = ANY(SELECT unnest($4))))) AND true) ORDER BY COLUMNS(*)
```

Original:

```text
   1  SELECT report_code, fight_id, outcome, reach_ms FROM boss_pulls WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?)))) AND TRUE ORDER BY ALL
```

## 6. 3136a2911ba7

`sydney-bus-reliability`. View `dim_route`, line 101: column_swap, `valid_from -> agency_id`

Read by 21 tests, such as `tests/analysis/test_marts_sql.py::test_school_route_uses_the_declared_type`

The change, as DuckDB prints it:

```text
SELECT * EXCLUDE (valid_from) FROM dim_route_all QUALIFY (row_number() OVER (PARTITION BY route_id ORDER BY [-valid_from-]{+agency_id+} DESC) = 1)
```

Original:

```text
   1  SELECT * EXCLUDE (valid_from) FROM dim_route_all QUALIFY (row_number() OVER (PARTITION BY route_id ORDER BY valid_from DESC) = 1)
```

## 7. 5693d99df26e

`sydney-bus-reliability`. View `mart_trip`, line 708: column_swap, `call.scheduled_departure_utc -> call.scheduled_arrival_utc`

Read by 7 tests, such as `tests/analysis/test_marts_sql.py::test_mart_trip_classifies_every_trip`

The change, as DuckDB prints it:

```text
WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_ ... () FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent[-'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) FILTER (WHERE "call".is_last_stop) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_departure_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = '-]{+'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) FILTER (WHERE "call".is_last_stop) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_arrival_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = '+}CANCELED') AND (per_trip.n_judged = 0))) THEN ('cancelled') WHEN ((trip.final_status = 'CANCELED')) THEN ('incomplete') WHEN ((per_trip.judg ...  trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

Original:

```text
   1  WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_calls, count_star() FILTER (WHERE ("call".call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE "call".is_judged) AS n_judged, count_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) FILTER (WHERE "call".is_last_stop) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_departure_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = 'CANCELED') AND (per_trip.n_judged = 0))) THEN ('cancelled') WHEN ((trip.final_status = 'CANCELED')) THEN ('incomplete') WHEN ((per_trip.judged_at_first_stop AND (per_trip.unjudged_tail_s > 600))) THEN ('incomplete') WHEN ((per_trip.n_judged > 0)) THEN ('ran') ELSE 'unknown' END AS status, (trip.trip_id IS NOT NULL) AS reported, trip.final_status, (COALESCE(trip.canceled_polls, 0) > 0) AS ever_canceled, trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

## 8. 85d65e967e86

`sydney-bus-reliability`. View `scheduled_trip`, line 318: column_swap, `day.stop_time_valid_from -> day.trip_valid_from`

Read by 29 tests, such as `tests/analysis/test_marts_sql.py::test_scheduled_trip_reads_the_calendar_within_its_snapshot`

The change, as DuckDB prints it:

```text
WITH timetabled AS (SELECT active.service_date, trip.trip_id FROM (active_service AS active INNER JOIN dim_trip_all AS trip ON (((trip.valid ... day AS "day" USING (service_date)) WHERE EXISTS(SELECT 1 FROM dim_scheduled_stop_time_all AS stop_time WHERE ((stop_time.valid_from = "day".[-stop_time_valid_from-]{+trip_valid_from+}) AND (stop_time.trip_id = fact.trip_id)))), spine AS ((SELECT service_date, trip_id FROM timetabled) UNION (SELECT service_date, trip_id FR ... ip_id) = ANY(SELECT "row"(service_date, trip_id) FROM timetabled)) AS is_timetabled FROM (spine INNER JOIN dim_trip AS trip USING (trip_id))
```

Original:

```text
   1  WITH timetabled AS (SELECT active.service_date, trip.trip_id FROM (active_service AS active INNER JOIN dim_trip_all AS trip ON (((trip.valid_from = active.valid_from) AND (trip.service_id = active.service_id))))), reported AS (SELECT fact.service_date, fact.trip_id FROM (fact_trip AS fact INNER JOIN service_day AS "day" USING (service_date)) WHERE EXISTS(SELECT 1 FROM dim_scheduled_stop_time_all AS stop_time WHERE ((stop_time.valid_from = "day".stop_time_valid_from) AND (stop_time.trip_id = fact.trip_id)))), spine AS ((SELECT service_date, trip_id FROM timetabled) UNION (SELECT service_date, trip_id FROM reported)) SELECT spine.service_date, spine.trip_id, trip.route_id, trip.direction_id, ("row"(spine.service_date, spine.trip_id) = ANY(SELECT "row"(service_date, trip_id) FROM timetabled)) AS is_timetabled FROM (spine INNER JOIN dim_trip AS trip USING (trip_id))
```

## 9. 92263837cd0b

`wowperf`. Query, line 7: column_swap, `b.icon -> b.report_code`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE ((side = 'ours') AND  ... S f INNER JOIN pull_reach AS r ON (((r.report_code = f.report_code) AND (r.fight_id = f.fight_id))))), icons AS (SELECT b.ability_id, min(b.[-icon-]{+report_code+}) AS icon FROM abilities AS b WHERE (b.report_code = ANY(SELECT report_code FROM pulls)) GROUP BY b.ability_id), hits AS (SELECT t.ability_i ... AS i ON ((i.ability_id = m.ability_id))) LEFT JOIN hits AS h ON ((h.ability_id = m.ability_id))) GROUP BY m.ability_id ORDER BY m.ability_id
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

## 10. cc7b2c6fb79a

`sydney-bus-reliability`. View `mart_stop_hour`, line 570: text, `'skipped' -> 'skipped_duckmut'`

Read by 9 tests, such as `tests/analysis/test_marts_sql.py::test_mart_stop_hour_counts_every_call_status`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("ca ... rding) AS n_boarding_calls, count_star() FILTER (WHERE (call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE (call_status = [-'skipped'-]{+'skipped_duckmut'+})) AS n_skipped, count_star() FILTER (WHERE (call_status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (call_status = 'no_predi ... ate, stop_id, route_id, direction_id, service_hour)) LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

Original:

```text
   1  WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("call".delay_s > 359)) AS is_late FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id))), cell AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS n_scheduled_calls, count_star() FILTER (WHERE is_boarding) AS n_boarding_calls, count_star() FILTER (WHERE (call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE (call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE (call_status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (call_status = 'no_prediction')) AS n_no_prediction, count_star() FILTER (WHERE (call_status = 'absent')) AS n_absent, count_star() FILTER (WHERE is_judged) AS n_judged, count_star() FILTER (WHERE is_early) AS n_early, count_star() FILTER (WHERE is_late) AS n_late, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late))) AS n_on_time, count_star() FILTER (WHERE (is_judged AND (timepoint = '1'))) AS n_judged_timepoint, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late) AND (timepoint = '1'))) AS n_on_time_timepoint FROM calls GROUP BY ALL), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS scheduled_headway_n, sum(headway_s) AS scheduled_headway_sum_s, sum((headway_s * headway_s)) AS scheduled_headway_sq_s FROM headway WHERE (basis = 'scheduled') GROUP BY ALL), observed AS (SELECT headway.service_date, headway.stop_id, headway.route_id, headway.direction_id, headway.service_hour, count_star() AS observed_headway_n, sum(headway.headway_s) AS observed_headway_sum_s, sum((headway.headway_s * headway.headway_s)) AS observed_headway_sq_s, count_star() FILTER (WHERE (headway.headway_s < ((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n))) AS n_bunched FROM (headway LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour)) WHERE (headway.basis = 'observed') GROUP BY ALL) SELECT cell.*, CASE  WHEN ((scheduled.scheduled_headway_n IS NULL)) THEN (NULL) WHEN ((scheduled.scheduled_headway_sum_s <= (600 * scheduled.scheduled_headway_n))) THEN ('<=10') WHEN ((scheduled.scheduled_headway_sum_s <= (900 * scheduled.scheduled_headway_n))) THEN ('10-15') WHEN ((scheduled.scheduled_headway_sum_s <= (1200 * scheduled.scheduled_headway_n))) THEN ('15-20') WHEN ((scheduled.scheduled_headway_sum_s <= (1800 * scheduled.scheduled_headway_n))) THEN ('20-30') ELSE '>30' END AS frequency_band, COALESCE(scheduled.scheduled_headway_n, 0) AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) AS scheduled_headway_sum_s, COALESCE(scheduled.scheduled_headway_sq_s, 0) AS scheduled_headway_sq_s, COALESCE(observed.observed_headway_n, 0) AS observed_headway_n, COALESCE(observed.observed_headway_sum_s, 0) AS observed_headway_sum_s, COALESCE(observed.observed_headway_sq_s, 0) AS observed_headway_sq_s, COALESCE(observed.n_bunched, 0) AS n_bunched, (((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n) < 90) AS bunching_below_precision FROM ((cell LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour)) LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

## 11. 43730ba9da32

`wowperf`. Query, line 6: column_swap, `a.report_code -> a.actor_type`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON (((f.report_code = d.report_code) AND (f.fight_id = d.fight_id)))) INNER JOIN actors AS a ON (((a.[-report_code-]{+actor_type+} = d.report_code) AND (a.fight_id = d.fight_id) AND (a.actor_id = d.target_id)))) WHERE ((a.actor_type = 'NPC') AND (a.sub_type = 'Boss') AN ... e = m.report_code) AND (g.fight_id = m.fight_id) AND (m.at_ms >= g.at_ms)))) ORDER BY m.report_code, m.fight_id, m.kind, m.at_ms, m.phase_id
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

## 12. 8618e4a0c24f

`sydney-bus-reliability`. View `ordinary_route`, line 156: column_swap, `route_long_name -> route_short_name`

Read by 19 tests, such as `tests/analysis/test_marts_sql.py::test_ordinary_route_drops_school_and_rail_replacement`

The change, as DuckDB prints it:

```text
SELECT route_id, agency_id, route_short_name,{+ route_short_name AS+} route_long_name FROM dim_route WHERE ((route_type = '700') AND (NOT (agency_id IN ('7083', '7084'))))
```

Original:

```text
   1  SELECT route_id, agency_id, route_short_name, route_long_name FROM dim_route WHERE ((route_type = '700') AND (NOT (agency_id IN ('7083', '7084'))))
```

## 13. 82a0323594d7

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 22 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT d.phase_id, d.ability_id, d.report_code, d.fight_id, k.actor_id, d.in_phase_ms FROM ((SELECT * FROM phase_deaths WHERE ((encounter_id ... code = d.report_code) AND (k.fight_id = d.fight_id) AND (k.death_order = d.death_order)))) ORDER BY d.report_code, d.fight_id, d.death_order{+ DESC+}
```

Original:

```text
   1  SELECT d.phase_id, d.ability_id, d.report_code, d.fight_id, k.actor_id, d.in_phase_ms FROM (SELECT * FROM phase_deaths WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) d JOIN death_kinds k ON k.report_code = d.report_code AND k.fight_id = d.fight_id AND k.death_order = d.death_order ORDER BY d.report_code, d.fight_id, d.death_order
```

## 14. ec936eeadbae

`sydney-bus-reliability`. View `mart_stop_hour`, line 560: column_swap, `call.is_judged -> call.is_boarding`

Read by 9 tests, such as `tests/analysis/test_marts_sql.py::test_mart_stop_hour_counts_every_call_status`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".[-is_judged-]{+is_boarding+} AND ("call".delay_s > 359)) AS is_late FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id))), cell AS (SELECT servi ... ate, stop_id, route_id, direction_id, service_hour)) LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

Original:

```text
   1  WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("call".delay_s > 359)) AS is_late FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id))), cell AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS n_scheduled_calls, count_star() FILTER (WHERE is_boarding) AS n_boarding_calls, count_star() FILTER (WHERE (call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE (call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE (call_status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (call_status = 'no_prediction')) AS n_no_prediction, count_star() FILTER (WHERE (call_status = 'absent')) AS n_absent, count_star() FILTER (WHERE is_judged) AS n_judged, count_star() FILTER (WHERE is_early) AS n_early, count_star() FILTER (WHERE is_late) AS n_late, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late))) AS n_on_time, count_star() FILTER (WHERE (is_judged AND (timepoint = '1'))) AS n_judged_timepoint, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late) AND (timepoint = '1'))) AS n_on_time_timepoint FROM calls GROUP BY ALL), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS scheduled_headway_n, sum(headway_s) AS scheduled_headway_sum_s, sum((headway_s * headway_s)) AS scheduled_headway_sq_s FROM headway WHERE (basis = 'scheduled') GROUP BY ALL), observed AS (SELECT headway.service_date, headway.stop_id, headway.route_id, headway.direction_id, headway.service_hour, count_star() AS observed_headway_n, sum(headway.headway_s) AS observed_headway_sum_s, sum((headway.headway_s * headway.headway_s)) AS observed_headway_sq_s, count_star() FILTER (WHERE (headway.headway_s < ((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n))) AS n_bunched FROM (headway LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour)) WHERE (headway.basis = 'observed') GROUP BY ALL) SELECT cell.*, CASE  WHEN ((scheduled.scheduled_headway_n IS NULL)) THEN (NULL) WHEN ((scheduled.scheduled_headway_sum_s <= (600 * scheduled.scheduled_headway_n))) THEN ('<=10') WHEN ((scheduled.scheduled_headway_sum_s <= (900 * scheduled.scheduled_headway_n))) THEN ('10-15') WHEN ((scheduled.scheduled_headway_sum_s <= (1200 * scheduled.scheduled_headway_n))) THEN ('15-20') WHEN ((scheduled.scheduled_headway_sum_s <= (1800 * scheduled.scheduled_headway_n))) THEN ('20-30') ELSE '>30' END AS frequency_band, COALESCE(scheduled.scheduled_headway_n, 0) AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) AS scheduled_headway_sum_s, COALESCE(scheduled.scheduled_headway_sq_s, 0) AS scheduled_headway_sq_s, COALESCE(observed.observed_headway_n, 0) AS observed_headway_n, COALESCE(observed.observed_headway_sum_s, 0) AS observed_headway_sum_s, COALESCE(observed.observed_headway_sq_s, 0) AS observed_headway_sq_s, COALESCE(observed.n_bunched, 0) AS n_bunched, (((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n) < 90) AS bunching_below_precision FROM ((cell LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour)) LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

## 15. 606118b4ec33

`sydney-bus-reliability`. View `dim_stop`, line 115: order_reverse, `ORDER BY key 1: DESC -> ASC`

Read by 2 tests, such as `tests/analysis/test_marts_sql.py::test_an_unmoved_stop_is_not_stale`

The change, as DuckDB prints it:

```text
SELECT * EXCLUDE (valid_from) FROM dim_stop_all QUALIFY (row_number() OVER (PARTITION BY stop_id ORDER BY valid_from [-DESC-]{+ASC+}) = 1)
```

Original:

```text
   1  SELECT * EXCLUDE (valid_from) FROM dim_stop_all QUALIFY (row_number() OVER (PARTITION BY stop_id ORDER BY valid_from DESC) = 1)
```

## 16. c438e19b1d34

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT d.report_code, d.fight_id, d.target_id, (d.ts - f.start_ms), (min(c.ts) - f.start_ms) FROM ((deaths AS d INNER JOIN (SELECT f.report_ ... e = 'cast') AND (c.ts > (d.ts + $5))))) GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id{+ DESC+}, d.ts, d.target_id
```

Original:

```text
   1  SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, min(c.ts) - f.start_ms FROM deaths d JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = d.report_code AND f.fight_id = d.fight_id AND f.side = 'ours' LEFT JOIN casts c ON c.report_code = d.report_code AND c.fight_id = d.fight_id AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

## 17. caa81378274a

`sydney-bus-reliability`. View `route_league`, line 1061: column_swap, `mart.n_scheduled_calls -> mart.scheduled_headway_n`

Read by 2 tests, such as `tests/analysis/test_marts_sql.py::test_route_league_counts_trips_on_term_weekdays`

The change, as DuckDB prints it:

```text
WITH "days" AS (SELECT service_date FROM service_day WHERE (day_type = 'term_weekday')), cells AS (SELECT mart.route_id, mart.direction_id, period.period, count(DISTINCT mart.service_date) AS n_days, sum(mart.[-n_scheduled_calls-]{+scheduled_headway_n+}) AS n_scheduled_calls, sum(mart.n_judged) AS n_judged, sum(mart.n_on_time) AS n_on_time, sum((mart.n_no_prediction + mart.n_absent)) AS n_u ...  sd1_on_time_share FROM ((cells FULL JOIN trips USING (route_id, direction_id, period)) INNER JOIN ordinary_route AS route USING (route_id))
```

Original:

```text
   1  WITH "days" AS (SELECT service_date FROM service_day WHERE (day_type = 'term_weekday')), cells AS (SELECT mart.route_id, mart.direction_id, period.period, count(DISTINCT mart.service_date) AS n_days, sum(mart.n_scheduled_calls) AS n_scheduled_calls, sum(mart.n_judged) AS n_judged, sum(mart.n_on_time) AS n_on_time, sum((mart.n_no_prediction + mart.n_absent)) AS n_unknown_calls, sum(mart.scheduled_headway_n) AS scheduled_headway_n, sum(mart.scheduled_headway_sum_s) AS scheduled_headway_sum_s, sum(mart.scheduled_headway_sq_s) AS scheduled_headway_sq_s, sum(mart.observed_headway_n) AS observed_headway_n, sum(mart.observed_headway_sum_s) AS observed_headway_sum_s, sum(mart.observed_headway_sq_s) AS observed_headway_sq_s FROM ((mart_stop_hour AS mart INNER JOIN "days" USING (service_date)) INNER JOIN period USING (service_hour)) GROUP BY ALL), trips AS (SELECT trip.route_id, trip.direction_id, period.period, count_star() AS n_trips, count_star() FILTER (WHERE (trip.status = 'ran')) AS n_ran, count_star() FILTER (WHERE (trip.status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (trip.status = 'incomplete')) AS n_incomplete, count_star() FILTER (WHERE (trip.status = 'unknown')) AS n_unknown_trips, count_star() FILTER (WHERE (trip.first_stop_delay_s IS NOT NULL)) AS n_first_stop_judged, count_star() FILTER (WHERE (trip.first_stop_delay_s BETWEEN -59 AND 359)) AS n_first_stop_on_time FROM ((mart_trip AS trip INNER JOIN "days" USING (service_date)) INNER JOIN period ON ((period.service_hour = trip.start_service_hour))) GROUP BY ALL) SELECT route_id, route.route_short_name, direction_id, period, cells.* EXCLUDE (route_id, period, direction_id), trips.* EXCLUDE (route_id, period, direction_id), (cells.n_on_time / "nullif"(cells.n_judged, 0)) AS on_time_share, (cells.n_unknown_calls / "nullif"(cells.n_scheduled_calls, 0)) AS unknown_share, ((cells.observed_headway_sq_s / "nullif"((2 * cells.observed_headway_sum_s), 0)) - (cells.scheduled_headway_sq_s / "nullif"((2 * cells.scheduled_headway_sum_s), 0))) AS excess_wait_s, ((trips.n_cancelled + trips.n_incomplete) / "nullif"(trips.n_trips, 0)) AS sd7_rate, (trips.n_first_stop_on_time / "nullif"(trips.n_first_stop_judged, 0)) AS sd1_on_time_share FROM ((cells FULL JOIN trips USING (route_id, direction_id, period)) INNER JOIN ordinary_route AS route USING (route_id))
```

## 18. 170f2c56e1d9

`sydney-bus-reliability`. View `headway`, line 509: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 9 tests, such as `tests/analysis/test_marts_sql.py::test_mart_stop_hour_counts_every_call_status`

The change, as DuckDB prints it:

```text
WITH boarding AS (SELECT "call".* FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) WHERE "call".is_boarding), sc ... poch(lag(scheduled_departure_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id ORDER BY scheduled_departure_utc, trip_id{+ DESC+}))) AS headway_s FROM boarding), observed AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'observed' AS basis, (epoc ... atus = 'observed')) (SELECT * FROM scheduled WHERE (headway_s IS NOT NULL)) UNION ALL (SELECT * FROM observed WHERE (headway_s IS NOT NULL))
```

Original:

```text
   1  WITH boarding AS (SELECT "call".* FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) WHERE "call".is_boarding), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'scheduled' AS basis, (epoch(scheduled_departure_utc) - epoch(lag(scheduled_departure_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id ORDER BY scheduled_departure_utc, trip_id))) AS headway_s FROM boarding), observed AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'observed' AS basis, (epoch(event_observed_utc) - epoch(lag(event_observed_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id ORDER BY event_observed_utc, trip_id))) AS headway_s FROM boarding WHERE (call_status = 'observed')) (SELECT * FROM scheduled WHERE (headway_s IS NOT NULL)) UNION ALL (SELECT * FROM observed WHERE (headway_s IS NOT NULL))
```

## 19. f209da7f0061

`sydney-bus-reliability`. View `mart_trip`, line 694: text, `'no_prediction' -> 'no_prediction_duckmut'`

Read by 7 tests, such as `tests/analysis/test_marts_sql.py::test_mart_trip_classifies_every_trip`

The change, as DuckDB prints it:

```text
WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_ ... AS n_judged, count_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('[-no_prediction-]{+no_prediction_duckmut+}', 'absent'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequen ...  trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

Original:

```text
   1  WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_calls, count_star() FILTER (WHERE ("call".call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE "call".is_judged) AS n_judged, count_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) FILTER (WHERE "call".is_last_stop) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_departure_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = 'CANCELED') AND (per_trip.n_judged = 0))) THEN ('cancelled') WHEN ((trip.final_status = 'CANCELED')) THEN ('incomplete') WHEN ((per_trip.judged_at_first_stop AND (per_trip.unjudged_tail_s > 600))) THEN ('incomplete') WHEN ((per_trip.n_judged > 0)) THEN ('ran') ELSE 'unknown' END AS status, (trip.trip_id IS NOT NULL) AS reported, trip.final_status, (COALESCE(trip.canceled_polls, 0) > 0) AS ever_canceled, trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

## 20. 3a8d8fc2bab7

`wowperf`. Query, line 7: text, `'Boss' -> 'Boss_duckmut'`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON ((( ... eport_code = d.report_code) AND (a.fight_id = d.fight_id) AND (a.actor_id = d.target_id)))) WHERE ((a.actor_type = 'NPC') AND (a.sub_type = [-'Boss'-]{+'Boss_duckmut'+}) AND (CAST(d.subtracts AS BOOLEAN) IS DISTINCT FROM true) AND (f.encounter_id = $1) AND (f.difficulty = $2))), dealt AS (SELECT report_code ... e = f.report_code) AND (d.fight_id = f.fight_id)))) WHERE ((f.encounter_id = $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id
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

## 21. 3dc2116b1406

`sydney-bus-reliability`. View `route_context`, line 945: text, `'walk_population_800m' -> 'walk_population_800m_duckmut'`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_context_weights_stops_by_calls`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_i ... (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = [-'walk_population_800m'-]{+'walk_population_800m_duckmut'+})) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_ ... t_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

Original:

```text
   1  WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT * FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75 FROM cumulative GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share FROM stops GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

## 22. 3cb96e108bb1

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 1: ASC -> DESC`

Read by 51 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT f.size, i.item_level FROM (fights AS f LEFT JOIN pull_item_levels AS i ON (((i.report_code = f.report_code) AND (i.fight_id = f.fight_id)))) WHERE ((f.side = 'ours') AND (f.report_code = $1) AND (f.encounter_id = $2) AND (f.difficulty = $3)) ORDER BY f.fight_id{+ DESC+}
```

Original:

```text
   1  SELECT f.size, i.item_level FROM fights f LEFT JOIN pull_item_levels i ON i.report_code = f.report_code AND i.fight_id = f.fight_id WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? AND f.difficulty = ? ORDER BY f.fight_id
```

## 23. 2a2d8e6477f6

`wowperf`. Query, line 1: column_swap, `fight_id -> phase_id`

Read by 46 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, phase_id, is_intermission, spent_ms FROM phase_time WHERE ((encounter_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = 'others') AND (((report_code || '#') || [-fight_id-]{+phase_id+}) = ANY(SELECT unnest($4))))) AND (phase_id IS NOT NULL)) ORDER BY COLUMNS(*)
```

Original:

```text
   1  SELECT report_code, fight_id, phase_id, is_intermission, spent_ms FROM phase_time WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?)))) AND phase_id IS NOT NULL ORDER BY ALL
```

## 24. 178b7eb0de6c

`sydney-bus-reliability`. View `stop_geography_stale`, line 770: column_swap, `built.stop_lon -> built.distance_to_nearest_centre_m`

Read by 2 tests, such as `tests/analysis/test_marts_sql.py::test_an_unmoved_stop_is_not_stale`

The change, as DuckDB prints it:

```text
SELECT "current".stop_id, built.stop_lat AS built_lat, built.stop_lon AS built_lon, "current".stop_lat, "current".stop_lon, st_distance_sphere(st_point(built.stop_lat, built.[-stop_lon-]{+distance_to_nearest_centre_m+}), st_point("current".stop_lat, "current".stop_lon)) AS moved_m FROM (dim_stop AS "current" LEFT JOIN stop_geography AS built ON ((built.sto ... t.stop_id IS NULL) OR (st_distance_sphere(st_point(built.stop_lat, built.stop_lon), st_point("current".stop_lat, "current".stop_lon)) > 25))
```

Original:

```text
   1  SELECT "current".stop_id, built.stop_lat AS built_lat, built.stop_lon AS built_lon, "current".stop_lat, "current".stop_lon, st_distance_sphere(st_point(built.stop_lat, built.stop_lon), st_point("current".stop_lat, "current".stop_lon)) AS moved_m FROM (dim_stop AS "current" LEFT JOIN stop_geography AS built ON ((built.stop_id = "current".stop_id))) WHERE ((built.stop_id IS NULL) OR (st_distance_sphere(st_point(built.stop_lat, built.stop_lon), st_point("current".stop_lat, "current".stop_lon)) > 25))
```

## 25. eded3d1b24bd

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 1: ASC -> DESC`

Read by 46 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, death_order, at_ms, phase_id, in_phase_ms, ability_id, ability, own_ready FROM phase_deaths WHERE ((encounter_ ... SELECT unnest($3)))) OR ((side = 'others') AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))) AND true) ORDER BY COLUMNS(*){+ DESC+}
```

Original:

```text
   1  SELECT report_code, fight_id, death_order, at_ms, phase_id, in_phase_ms, ability_id, ability, own_ready FROM phase_deaths WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?)))) AND TRUE ORDER BY ALL
```

## 26. 3fc5254343ae

`wowperf`. Query, line 1: column_swap, `kill_start_ms -> board_start_ms`

Read by 51 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, encounter_id, difficulty, size, wcl_partition, guild_id, {+board_start_ms AS +}kill_start_ms, duration_ms, item_level, first_drawn_at, board_start_ms, guild_first_start_ms FROM reference_pulls
```

Original:

```text
   1  SELECT report_code, fight_id, encounter_id, difficulty, size, wcl_partition, guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at, board_start_ms, guild_first_start_ms FROM reference_pulls
```

## 27. cab61f8035e0

`wowperf`. View `positions`, line 2: text, `'cast' -> 'cast_duckmut'`

Read by 17 tests, such as `tests/lab/test_placement_rows.py::test_a_second_s_place_is_the_middle_of_its_rows_and_its_yards_those_since_the_last`

The change, as DuckDB prints it:

```text
(SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, [-'cast'-]{+'cast_duckmut'+} AS "source" FROM casts WHERE ((resource_actor = 1) AND (x IS NOT NULL) AND (y IS NOT NULL))) UNION ALL (SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS "source" FROM damage_taken WHERE ((resource_actor = 2) AND (x IS NOT NULL) AND (y IS NOT NULL)))
```

Original:

```text
   1  (SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS "source" FROM casts WHERE ((resource_actor = 1) AND (x IS NOT NULL) AND (y IS NOT NULL))) UNION ALL (SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS "source" FROM damage_taken WHERE ((resource_actor = 2) AND (x IS NOT NULL) AND (y IS NOT NULL)))
```

## 28. f067de49f1c7

`sydney-bus-reliability`. View `call_observation`, line 449: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 20 tests, such as `tests/analysis/test_marts_sql.py::test_call_observation_gives_every_call_one_status`

The change, as DuckDB prints it:

```text
WITH joined AS (SELECT "call".*, trip.final_status, trip.first_canceled_at_utc, stop.schedule_relationship, stop.is_reliable, stop.lost_trac ... ARTITION BY "call".service_date, "call".trip_id, "call".stop_sequence ORDER BY (stop.stop_id = "call".stop_id) DESC NULLS LAST, stop.stop_id{+ DESC+}) = 1)), usable AS (SELECT joined.*, CASE  WHEN (((schedule_relationship = 'SCHEDULED') AND (abs((epoch(event_predicted_utc) - epoch(event_s ... tracking) AND (last_update_at_utc >= (event_observed_utc - to_seconds(CAST(60 AS DOUBLE)))))) ELSE is_reliable END) AS is_judged FROM usable
```

Original:

```text
   1  WITH joined AS (SELECT "call".*, trip.final_status, trip.first_canceled_at_utc, stop.schedule_relationship, stop.is_reliable, stop.lost_tracking, stop.last_update_at_utc, (stop.trip_id IS NOT NULL) AS has_row, CASE  WHEN ("call".is_boarding) THEN ("call".scheduled_departure_utc) ELSE "call".scheduled_arrival_utc END AS event_scheduled_utc, CASE  WHEN ("call".is_boarding) THEN (stop.final_predicted_departure_utc) ELSE stop.final_predicted_arrival_utc END AS event_predicted_utc FROM ((scheduled_call AS "call" LEFT JOIN fact_trip AS trip USING (service_date, trip_id)) LEFT JOIN fact_trip_stop AS stop USING (service_date, trip_id, stop_sequence)) QUALIFY (row_number() OVER (PARTITION BY "call".service_date, "call".trip_id, "call".stop_sequence ORDER BY (stop.stop_id = "call".stop_id) DESC NULLS LAST, stop.stop_id) = 1)), usable AS (SELECT joined.*, CASE  WHEN (((schedule_relationship = 'SCHEDULED') AND (abs((epoch(event_predicted_utc) - epoch(event_scheduled_utc))) <= (6 * 3600)) AND ((final_status IS DISTINCT FROM 'CANCELED') OR (event_predicted_utc < first_canceled_at_utc)))) THEN (event_predicted_utc) ELSE NULL END AS event_observed_utc FROM joined) SELECT usable.* EXCLUDE (event_predicted_utc), CASE  WHEN ((schedule_relationship = 'SKIPPED')) THEN ('skipped') WHEN ((event_observed_utc IS NOT NULL)) THEN ('observed') WHEN ((final_status = 'CANCELED')) THEN ('cancelled') WHEN (has_row) THEN ('no_prediction') ELSE 'absent' END AS call_status, CAST((epoch(event_observed_utc) - epoch(event_scheduled_utc)) AS INTEGER) AS delay_s, ((event_observed_utc IS NOT NULL) AND CASE  WHEN (is_first_stop) THEN (((NOT lost_tracking) AND (last_update_at_utc >= (event_observed_utc - to_seconds(CAST(60 AS DOUBLE)))))) ELSE is_reliable END) AS is_judged FROM usable
```

## 29. 49d1d77fe0e5

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT w.report_code, w.fight_id, w.phase_id, (w.start_ms - f.start_ms) FROM (phase_windows AS w INNER JOIN (SELECT f.report_code, f.fight_i ...  (r.fight_id = f.fight_id))))) AS f ON (((f.report_code = w.report_code) AND (f.fight_id = w.fight_id)))) ORDER BY w.report_code, w.fight_id{+ DESC+}, w.seq
```

Original:

```text
   1  SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms FROM phase_windows w JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = w.report_code AND f.fight_id = w.fight_id ORDER BY w.report_code, w.fight_id, w.seq
```

## 30. 6343e9f79c8b

`wowperf`. Query, line 26: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, f.start_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE ((encount ... isits AS v ON (((v.report_code = h.report_code) AND (v.fight_id = h.fight_id) AND (h.ts >= v.start_ms)))) ORDER BY h.report_code, h.fight_id{+ DESC+}, h.target_id, h.ts, h.seq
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

## 31. 3985e9e1d0f8

`wowperf`. Query, line 16: text, `'NPC' -> 'NPC_duckmut'`

Read by 13 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms), hits AS (SELECT h. ... JOIN actors AS a ON (((a.report_code = h.report_code) AND (a.fight_id = h.fight_id) AND (a.actor_id = h.target_id)))) WHERE (a.actor_type = [-'NPC'-]{+'NPC_duckmut'+})) SELECT h.report_code, h.fight_id, h.actor_id, v.phase_id, COALESCE(((h.ts - v.start_ms) + v.lived_ms), (h.ts - h.start_ms)) AS in_phase_m ... _visits AS v ON (((v.report_code = h.report_code) AND (v.fight_id = h.fight_id) AND (h.ts >= v.start_ms)))) GROUP BY ALL ORDER BY COLUMNS(*)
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

## 32. 03109fea0ccb

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
SELECT p.report_code, p.fight_id, p.actor_id FROM players AS p WHERE ((p."role" = $1) AND (((p.report_code || '#') || p.fight_id) = ANY(SELECT unnest($2)))) ORDER BY p.report_code, p.fight_id, p.actor_id{+ DESC+}
```

Original:

```text
   1  SELECT p.report_code, p.fight_id, p.actor_id FROM players p WHERE p.role = ? AND p.report_code || '#' || p.fight_id IN (SELECT unnest(?)) ORDER BY p.report_code, p.fight_id, p.actor_id
```

## 33. e6042c069d3f

`sydney-bus-reliability`. View `route_clockface`, line 1011: order_reverse, `ORDER BY key 1: ASC -> DESC`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_clockface_allows_a_minute_of_drift`

The change, as DuckDB prints it:

```text
WITH first_stop AS (SELECT "call".service_date, "call".route_id, "call".direction_id, period.period, "call".departure_s, ("call".departure_s ...  OVER (PARTITION BY first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period ORDER BY first_stop.departure_s{+ DESC+})) % "cycle".headway_min) + "cycle".headway_min) % "cycle".headway_min) AS offset_min, "cycle".headway_min FROM (first_stop INNER JOIN "cycl ...  AND (worst.max_drift_min <= 1)), false) AS is_clockface FROM ("cycle" LEFT JOIN worst USING (service_date, route_id, direction_id, period))
```

Original:

```text
   1  WITH first_stop AS (SELECT "call".service_date, "call".route_id, "call".direction_id, period.period, "call".departure_s, ("call".departure_s // 60) AS departure_minute, ("call".departure_s - lag("call".departure_s) OVER (PARTITION BY "call".service_date, "call".route_id, "call".direction_id, period.period ORDER BY "call".departure_s)) AS headway_s FROM ((scheduled_call AS "call" INNER JOIN ordinary_route USING (route_id)) INNER JOIN period ON ((period.service_hour = ("call".departure_s // 3600)))) WHERE "call".is_first_stop), "cycle" AS (SELECT service_date, route_id, direction_id, period, count_star() AS n_departures, CAST(round((median(headway_s) / 60)) AS INTEGER) AS headway_min FROM first_stop GROUP BY ALL), drift AS (SELECT first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period, ((((first_stop.departure_minute - first_value(first_stop.departure_minute) OVER (PARTITION BY first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period ORDER BY first_stop.departure_s)) % "cycle".headway_min) + "cycle".headway_min) % "cycle".headway_min) AS offset_min, "cycle".headway_min FROM (first_stop INNER JOIN "cycle" USING (service_date, route_id, direction_id, period)) WHERE ("cycle".headway_min IN (15, 20, 30, 60))), worst AS (SELECT service_date, route_id, direction_id, period, max(least(offset_min, (headway_min - offset_min))) AS max_drift_min FROM drift GROUP BY ALL) SELECT "cycle".*, COALESCE((("cycle".headway_min IN (15, 20, 30, 60)) AND ("cycle".n_departures >= 2) AND (worst.max_drift_min <= 1)), false) AS is_clockface FROM ("cycle" LEFT JOIN worst USING (service_date, route_id, direction_id, period))
```

## 34. f543ed183ac8

`wowperf`. Query, line 19: column_swap, `g.giver_id -> g.fight_id`

Read by 13 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms), given AS (SELECT b ... t_id = b.fight_id) AND (a.actor_id = b.source_id))))) SELECT g.report_code, g.fight_id, g.target_id, g.ability_id, p.class_name, p.spec, (g.[-giver_id-]{+fight_id+} = g.target_id) AS is_own, g.start_ms, g.end_ms FROM (given AS g LEFT JOIN players AS p ON (((p.report_code = g.report_code) AND (p.fight_id ... g.start_ms) AND ((g.ability_id = ANY(SELECT unnest($5))) OR ((p.actor_id IS NOT NULL) AND (g.giver_id != g.target_id)))) ORDER BY COLUMNS(*)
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

## 35. 9882b6bb5e30

`wowperf`. Query, line 8: column_swap, `t.tick -> t.is_aoe`

Read by 26 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH pulls AS (SELECT f.report_code, f.fight_id, f.start_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM ((SELECT * FROM fights WHERE ((encount ... .report_code) AND (r.fight_id = f.fight_id))))), hits AS (SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id, (CAST(t.[-tick-]{+is_aoe+} AS BOOLEAN) IS NOT DISTINCT FROM true) AS tick, p.start_ms, CASE  WHEN ((t.resource_actor = 2)) THEN ((t.x / 100)) ELSE NULL END AS x, CASE ... code = h.report_code) AND (v.fight_id = h.fight_id) AND (h.ts >= v.start_ms)))) ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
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

## 36. 6e212399998a

`sydney-bus-reliability`. View `route_clockface`, line 980: column_swap, `call.departure_s -> call.trip_start_s`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_clockface_allows_a_minute_of_drift`

The change, as DuckDB prints it:

```text
WITH first_stop AS (SELECT "call".service_date, "call".route_id, "call".direction_id, period.period, "call".departure_s, ("call".[-departure_s-]{+trip_start_s+} // 60) AS departure_minute, ("call".departure_s - lag("call".departure_s) OVER (PARTITION BY "call".service_date, "call".route_id, "call".d ...  AND (worst.max_drift_min <= 1)), false) AS is_clockface FROM ("cycle" LEFT JOIN worst USING (service_date, route_id, direction_id, period))
```

Original:

```text
   1  WITH first_stop AS (SELECT "call".service_date, "call".route_id, "call".direction_id, period.period, "call".departure_s, ("call".departure_s // 60) AS departure_minute, ("call".departure_s - lag("call".departure_s) OVER (PARTITION BY "call".service_date, "call".route_id, "call".direction_id, period.period ORDER BY "call".departure_s)) AS headway_s FROM ((scheduled_call AS "call" INNER JOIN ordinary_route USING (route_id)) INNER JOIN period ON ((period.service_hour = ("call".departure_s // 3600)))) WHERE "call".is_first_stop), "cycle" AS (SELECT service_date, route_id, direction_id, period, count_star() AS n_departures, CAST(round((median(headway_s) / 60)) AS INTEGER) AS headway_min FROM first_stop GROUP BY ALL), drift AS (SELECT first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period, ((((first_stop.departure_minute - first_value(first_stop.departure_minute) OVER (PARTITION BY first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period ORDER BY first_stop.departure_s)) % "cycle".headway_min) + "cycle".headway_min) % "cycle".headway_min) AS offset_min, "cycle".headway_min FROM (first_stop INNER JOIN "cycle" USING (service_date, route_id, direction_id, period)) WHERE ("cycle".headway_min IN (15, 20, 30, 60))), worst AS (SELECT service_date, route_id, direction_id, period, max(least(offset_min, (headway_min - offset_min))) AS max_drift_min FROM drift GROUP BY ALL) SELECT "cycle".*, COALESCE((("cycle".headway_min IN (15, 20, 30, 60)) AND ("cycle".n_departures >= 2) AND (worst.max_drift_min <= 1)), false) AS is_clockface FROM ("cycle" LEFT JOIN worst USING (service_date, route_id, direction_id, period))
```

## 37. f0c1ac1de890

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 13 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p."role", p.item_level FROM (players AS p INNER JOIN fights AS f ON (((f ... ND (f.report_code = ANY(SELECT unnest($3))) AND (p."name" = $4) AND (p."server" IS NOT DISTINCT FROM $5)) ORDER BY p.report_code, f.start_ms{+ DESC+}, p.fight_id
```

Original:

```text
   1  SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role, p.item_level FROM players p JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id WHERE f.side = 'ours' AND f.encounter_id = ? AND f.difficulty = ? AND f.report_code IN (SELECT unnest(?)) AND p.name = ? AND p.server IS NOT DISTINCT FROM ? ORDER BY p.report_code, f.start_ms, p.fight_id
```

## 38. 123b134bd078

`wowperf`. View `pooled_defensives`, line 6: text, `'held' -> 'held_duckmut'`

Read by 2 tests, such as `tests/lab/test_views.py::test_defensive_states_are_pooled_per_player_and_ability_up_to_each_loss`

The change, as DuckDB prints it:

```text
SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name" AS ability_name, count_star() AS deaths, count_star() FILTER (WHERE (x.state = 'ready')) AS ready, count_star() FILTER (WHERE (x.state = [-'held'-]{+'held_duckmut'+})) AS held, count_star() FILTER (WHERE (x.state = 'faded')) AS faded, count_star() FILTER (WHERE (x.state = 'pressed')) AS pressed, count_st ...  d.before_loss GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name"
```

Original:

```text
   1  SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name" AS ability_name, count_star() AS deaths, count_star() FILTER (WHERE (x.state = 'ready')) AS ready, count_star() FILTER (WHERE (x.state = 'held')) AS held, count_star() FILTER (WHERE (x.state = 'faded')) AS faded, count_star() FILTER (WHERE (x.state = 'pressed')) AS pressed, count_star() FILTER (WHERE (x.state = 'cooldown')) AS cooldown, count_star() FILTER (WHERE (x.state = 'unjudged')) AS unjudged, count_star() FILTER (WHERE (x.state = 'unseen')) AS unseen FROM (((death_defensives AS x INNER JOIN death_kinds AS d ON (((d.report_code = x.report_code) AND (d.fight_id = x.fight_id) AND (d.actor_id = x.actor_id) AND (d.ts = x.ts)))) INNER JOIN fights AS f ON (((f.report_code = x.report_code) AND (f.fight_id = x.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = x.report_code) AND (p.fight_id = x.fight_id) AND (p.actor_id = x.actor_id)))) WHERE d.before_loss GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name"
```

## 39. 7a0127845b6d

`sydney-bus-reliability`. View `route_context`, line 959: text, `'distance_to_nearest_centre_m' -> 'distance_to_nearest_centre_m_duckmut'`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_context_weights_stops_by_calls`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_i ... ure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = [-'distance_to_nearest_centre_m'-]{+'distance_to_nearest_centre_m_duckmut'+})) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

Original:

```text
   1  WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT * FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75 FROM cumulative GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share FROM stops GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

## 40. f39e3ee65313

`wowperf`. Query, line 1: text, `'others' -> 'others_duckmut'`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT d.report_code, d.fight_id, d.target_id, (d.ts - f.start_ms), (min(c.ts) - f.start_ms) FROM ((deaths AS d INNER JOIN (SELECT f.report_ ...  FROM fights WHERE ((encounter_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = [-'others'-]{+'others_duckmut'+}) AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))))) AS f INNER JOIN pull_reach AS r ON (((r.report_code = f.report_code) ... ts > (d.ts + $5))))) GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

Original:

```text
   1  SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, min(c.ts) - f.start_ms FROM deaths d JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = d.report_code AND f.fight_id = d.fight_id AND f.side = 'ours' LEFT JOIN casts c ON c.report_code = d.report_code AND c.fight_id = d.fight_id AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

## 41. cec7441e314b

`wowperf`. Query, line 14: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms) SELECT c.report_cod ... ((f.report_code = c.report_code) AND (f.fight_id = c.fight_id) AND (c.ts <= (f.start_ms + s.alive_ms))))) ORDER BY c.report_code, c.fight_id{+ DESC+}, c.source_id, c.ts, c.seq
```

Original:

```text
   1  WITH
   2  seats AS (
   3    SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
   4           unnest(?) AS alive_ms
   5  )
   6  SELECT c.report_code, c.fight_id, c.source_id, c.ts - f.start_ms AS at_ms, c.ability_id,
   7         c.event_type = 'cast' AS is_press
   8  FROM casts c
   9  JOIN seats s
  10    ON s.report_code = c.report_code AND s.fight_id = c.fight_id AND s.actor_id = c.source_id
  11  JOIN fights f
  12    ON f.report_code = c.report_code AND f.fight_id = c.fight_id
  13   AND c.ts <= f.start_ms + s.alive_ms
  14  ORDER BY c.report_code, c.fight_id, c.source_id, c.ts, c.seq
```

## 42. 0a9c574a4999

`sydney-bus-reliability`. View `service_day`, line 244: text, `'public_holiday' -> 'public_holiday_duckmut'`

Read by 30 tests, such as `tests/analysis/test_marts_sql.py::test_service_day_picks_the_snapshot_the_merger_used`

The change, as DuckDB prints it:

```text
WITH "days" AS (SELECT DISTINCT service_date FROM fact_trip WHERE (service_date >= CAST('2026-09-17' AS date))) SELECT "days".service_date,  ... service_date))) AS timetable_borrowed, CASE  WHEN (("days".service_date = ANY(SELECT "day" FROM calendar_exclusion WHERE (exclusion_type = '[-public_holiday-]{+public_holiday_duckmut+}')))) THEN ('public_holiday') WHEN ((isodow("days".service_date) = 6)) THEN ('saturday') WHEN ((isodow("days".service_date) = 7)) THEN ('sunday') WHEN (("days".service_date = ANY(SELECT "day" FROM term_weekday))) THEN ('term_weekday') ELSE 'holiday_weekday' END AS day_type FROM "days"
```

Original:

```text
   1  WITH "days" AS (SELECT DISTINCT service_date FROM fact_trip WHERE (service_date >= CAST('2026-09-17' AS date))) SELECT "days".service_date, COALESCE((SELECT max(valid_from) FROM "snapshot" WHERE (check_date <= "days".service_date)), (SELECT min(valid_from) FROM "snapshot")) AS stop_time_valid_from, COALESCE((SELECT max(valid_from) FROM "snapshot" WHERE (has_trips AND (check_date <= "days".service_date))), (SELECT min(valid_from) FROM "snapshot" WHERE has_trips)) AS trip_valid_from, (NOT EXISTS(SELECT 1 FROM "snapshot" WHERE (check_date <= "days".service_date))) AS timetable_borrowed, CASE  WHEN (("days".service_date = ANY(SELECT "day" FROM calendar_exclusion WHERE (exclusion_type = 'public_holiday')))) THEN ('public_holiday') WHEN ((isodow("days".service_date) = 6)) THEN ('saturday') WHEN ((isodow("days".service_date) = 7)) THEN ('sunday') WHEN (("days".service_date = ANY(SELECT "day" FROM term_weekday))) THEN ('term_weekday') ELSE 'holiday_weekday' END AS day_type FROM "days"
```

## 43. 8864d4fd2aea

`sydney-bus-reliability`. View `route_context`, line 950: text, `'distance_to_nearest_centre_m' -> 'distance_to_nearest_centre_m_duckmut'`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_context_weights_stops_by_calls`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_i ... E (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = [-'distance_to_nearest_centre_m'-]{+'distance_to_nearest_centre_m_duckmut'+})) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) ... t_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

Original:

```text
   1  WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT * FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75 FROM cumulative GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share FROM stops GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

## 44. a29e0360430f

`wowperf`. Query, line 1: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 14 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p."role", p.item_level FROM players AS p WHERE ((((p.report_code || '#') || p.fight_id) = ANY(SELECT unnest($1))) AND (p.class_name = $2) AND (p.spec = $3)) ORDER BY p.report_code, p.fight_id{+ DESC+}, p.actor_id
```

Original:

```text
   1  SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role, p.item_level FROM players p WHERE p.report_code || '#' || p.fight_id IN (SELECT unnest(?)) AND p.class_name = ? AND p.spec = ? ORDER BY p.report_code, p.fight_id, p.actor_id
```

## 45. 16a68f622e16

`wowperf`. Query, line 17: text, `'#' -> '#_duckmut'`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON ((( ...  ORDER BY at_ms) AS dealt FROM hits), pulls AS (SELECT r.report_code, r.fight_id, r.reach_ms FROM pull_reach AS r WHERE (((r.report_code || [-'#'-]{+'#_duckmut'+}) || r.fight_id) = ANY(SELECT unnest($3)))), moments AS ((SELECT report_code, fight_id, 'step' AS kind, CAST(NULL AS INTEGER) AS phase_id, u ... e = m.report_code) AND (g.fight_id = m.fight_id) AND (m.at_ms >= g.at_ms)))) ORDER BY m.report_code, m.fight_id, m.kind, m.at_ms, m.phase_id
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

## 46. 69b4bfc4546a

`wowperf`. Query, line 15: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 5 tests, such as `tests/lab/test_placement_rows.py::test_the_raid_s_other_raiders_have_the_moments_their_own_page_would_show`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms) SELECT s.report_cod ... _id)))) WHERE ((a.actor_type = 'NPC') AND (NOT COALESCE(t.tick, false)) AND (b."name" IS NOT NULL)) ORDER BY s.report_code, s.fight_id, t.ts{+ DESC+}, t.seq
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

## 47. 8110d6f75cda

`sydney-bus-reliability`. View `coverage`, line 1153: column_swap, `areas.gccsa_name -> areas.sa2_name`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_coverage_reports_no_service_as_zero`

The change, as DuckDB prints it:

```text
WITH areas AS (SELECT DISTINCT sa2_code, sa2_name, gccsa_name FROM stop_geography WHERE (sa2_code IS NOT NULL)), day_types AS (SELECT day_ty ... INNER JOIN stop_geography AS geography USING (stop_id)) WHERE "call".is_boarding GROUP BY ALL) SELECT areas.sa2_code, areas.sa2_name, areas.{+sa2_name AS +}gccsa_name, periods.period, day_types.day_type, day_types.n_days, COALESCE(calls.n_calls, 0) AS n_calls, (COALESCE(calls.n_calls, 0) / day_t ... (areas CROSS JOIN (SELECT DISTINCT period FROM period) AS periods) CROSS JOIN day_types) LEFT JOIN calls USING (sa2_code, period, day_type))
```

Original:

```text
   1  WITH areas AS (SELECT DISTINCT sa2_code, sa2_name, gccsa_name FROM stop_geography WHERE (sa2_code IS NOT NULL)), day_types AS (SELECT day_type, count_star() AS n_days FROM service_day GROUP BY day_type), calls AS (SELECT geography.sa2_code, period.period, "day".day_type, count_star() AS n_calls FROM ((((scheduled_call AS "call" INNER JOIN ordinary_route USING (route_id)) INNER JOIN service_day AS "day" USING (service_date)) INNER JOIN period USING (service_hour)) INNER JOIN stop_geography AS geography USING (stop_id)) WHERE "call".is_boarding GROUP BY ALL) SELECT areas.sa2_code, areas.sa2_name, areas.gccsa_name, periods.period, day_types.day_type, day_types.n_days, COALESCE(calls.n_calls, 0) AS n_calls, (COALESCE(calls.n_calls, 0) / day_types.n_days) AS calls_per_day FROM (((areas CROSS JOIN (SELECT DISTINCT period FROM period) AS periods) CROSS JOIN day_types) LEFT JOIN calls USING (sa2_code, period, day_type))
```

## 48. c147ea607689

`sydney-bus-reliability`. View `service_day`, line 250: text, `'holiday_weekday' -> 'holiday_weekday_duckmut'`

Read by 30 tests, such as `tests/analysis/test_marts_sql.py::test_service_day_picks_the_snapshot_the_merger_used`

The change, as DuckDB prints it:

```text
WITH "days" AS (SELECT DISTINCT service_date FROM fact_trip WHERE (service_date >= CAST('2026-09-17' AS date))) SELECT "days".service_date,  ... w("days".service_date) = 7)) THEN ('sunday') WHEN (("days".service_date = ANY(SELECT "day" FROM term_weekday))) THEN ('term_weekday') ELSE '[-holiday_weekday-]{+holiday_weekday_duckmut+}' END AS day_type FROM "days"
```

Original:

```text
   1  WITH "days" AS (SELECT DISTINCT service_date FROM fact_trip WHERE (service_date >= CAST('2026-09-17' AS date))) SELECT "days".service_date, COALESCE((SELECT max(valid_from) FROM "snapshot" WHERE (check_date <= "days".service_date)), (SELECT min(valid_from) FROM "snapshot")) AS stop_time_valid_from, COALESCE((SELECT max(valid_from) FROM "snapshot" WHERE (has_trips AND (check_date <= "days".service_date))), (SELECT min(valid_from) FROM "snapshot" WHERE has_trips)) AS trip_valid_from, (NOT EXISTS(SELECT 1 FROM "snapshot" WHERE (check_date <= "days".service_date))) AS timetable_borrowed, CASE  WHEN (("days".service_date = ANY(SELECT "day" FROM calendar_exclusion WHERE (exclusion_type = 'public_holiday')))) THEN ('public_holiday') WHEN ((isodow("days".service_date) = 6)) THEN ('saturday') WHEN ((isodow("days".service_date) = 7)) THEN ('sunday') WHEN (("days".service_date = ANY(SELECT "day" FROM term_weekday))) THEN ('term_weekday') ELSE 'holiday_weekday' END AS day_type FROM "days"
```

## 49. 72ca3554993a

`wowperf`. View `positions`, line 6: column_swap, `fight_id -> target_id`

Read by 17 tests, such as `tests/lab/test_placement_rows.py::test_a_second_s_place_is_the_middle_of_its_rows_and_its_yards_those_since_the_last`

The change, as DuckDB prints it:

```text
(SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS "source" FROM casts WHERE ((resource_actor = 1) AND (x IS NOT NULL) AND (y IS NOT NULL))) UNION ALL (SELECT report_code, {+target_id AS +}fight_id, target_id AS actor_id, ts, x, y, 'hit' AS "source" FROM damage_taken WHERE ((resource_actor = 2) AND (x IS NOT NULL) AND (y IS NOT NULL)))
```

Original:

```text
   1  (SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS "source" FROM casts WHERE ((resource_actor = 1) AND (x IS NOT NULL) AND (y IS NOT NULL))) UNION ALL (SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS "source" FROM damage_taken WHERE ((resource_actor = 2) AND (x IS NOT NULL) AND (y IS NOT NULL)))
```

## 50. 7f3c4ef7b708

`wowperf`. Query, line 1: text, `'others' -> 'others_duckmut'`

Read by 46 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, outcome, reach_ms FROM boss_pulls WHERE ((encounter_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = [-'others'-]{+'others_duckmut'+}) AND (((report_code || '#') || fight_id) = ANY(SELECT unnest($4))))) AND true) ORDER BY COLUMNS(*)
```

Original:

```text
   1  SELECT report_code, fight_id, outcome, reach_ms FROM boss_pulls WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?)))) AND TRUE ORDER BY ALL
```

## 51. 6e6947782731

`wowperf`. Query, line 1: text, `'#' -> '#_duckmut'`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT d.report_code, d.fight_id, d.target_id, (d.ts - f.start_ms), (min(c.ts) - f.start_ms) FROM ((deaths AS d INNER JOIN (SELECT f.report_ ... d = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY(SELECT unnest($3)))) OR ((side = 'others') AND (((report_code || [-'#'-]{+'#_duckmut'+}) || fight_id) = ANY(SELECT unnest($4))))))) AS f INNER JOIN pull_reach AS r ON (((r.report_code = f.report_code) AND (r.fight_id = f.fight_ ... ts > (d.ts + $5))))) GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

Original:

```text
   1  SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, min(c.ts) - f.start_ms FROM deaths d JOIN (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) f ON f.report_code = d.report_code AND f.fight_id = d.fight_id AND f.side = 'ours' LEFT JOIN casts c ON c.report_code = d.report_code AND c.fight_id = d.fight_id AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms ORDER BY d.report_code, d.fight_id, d.ts, d.target_id
```

## 52. 507da2be6c2b

`sydney-bus-reliability`. View `dim_trip`, line 108: column_swap, `valid_from -> service_id`

Read by 30 tests, such as `tests/analysis/test_marts_sql.py::test_school_trip_follows_its_route`

The change, as DuckDB prints it:

```text
SELECT * EXCLUDE (valid_from) FROM dim_trip_all QUALIFY (row_number() OVER (PARTITION BY trip_id ORDER BY [-valid_from-]{+service_id+} DESC) = 1)
```

Original:

```text
   1  SELECT * EXCLUDE (valid_from) FROM dim_trip_all QUALIFY (row_number() OVER (PARTITION BY trip_id ORDER BY valid_from DESC) = 1)
```

## 53. 20bdad50dd7f

`sydney-bus-reliability`. View `ordinary_route`, line 159: text, `'7084' -> '7084_duckmut'`

Read by 19 tests, such as `tests/analysis/test_marts_sql.py::test_ordinary_route_drops_school_and_rail_replacement`

The change, as DuckDB prints it:

```text
SELECT route_id, agency_id, route_short_name, route_long_name FROM dim_route WHERE ((route_type = '700') AND (NOT (agency_id IN ('7083', '[-7084-]{+7084_duckmut+}'))))
```

Original:

```text
   1  SELECT route_id, agency_id, route_short_name, route_long_name FROM dim_route WHERE ((route_type = '700') AND (NOT (agency_id IN ('7083', '7084'))))
```

## 54. b0d920d23b48

`wowperf`. Query, line 36: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON ((( ...  g ON (((g.report_code = m.report_code) AND (g.fight_id = m.fight_id) AND (m.at_ms >= g.at_ms)))) ORDER BY m.report_code, m.fight_id, m.kind{+ DESC+}, m.at_ms, m.phase_id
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

## 55. fb1b8cd1e7cf

`wowperf`. Query, line 19: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 15 tests, such as `tests/lab/test_placement_rows.py::test_the_seconds_between_two_near_places_went_at_one_speed`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms) SELECT s.report_cod ... report_code) AND (a.fight_id = t.fight_id) AND (a.actor_id = t.source_id)))) WHERE (a.actor_type = 'NPC') ORDER BY s.report_code, s.fight_id{+ DESC+}, s.actor_id, t.ts, t.seq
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

## 56. f55af370deac

`wowperf`. Query, line 20: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms), hits AS (SELECT d. ... ) AND (h.ts >= w.start_ms)))) GROUP BY h.report_code, h.fight_id, h.game_id, w.seq, h.start_ms ORDER BY h.report_code, h.fight_id, h.game_id{+ DESC+}, min(h.ts)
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

## 57. 163b3b2804ed

`wowperf`. Query, line 1: column_swap, `r.reach_ms -> r.since_phase_ms`

Read by 14 tests, such as `tests/lab/test_cooldown_rows.py::test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it`

The change, as DuckDB prints it:

```text
SELECT report_code, fight_id, side, reach_ms FROM (SELECT f.report_code, f.fight_id, f.side, f.start_ms, (f.start_ms + r.[-reach_ms-]{+since_phase_ms+}) AS cut_ms, r.reach_ms FROM ((SELECT * FROM fights WHERE ((encounter_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code  ... )))))) AS f INNER JOIN pull_reach AS r ON (((r.report_code = f.report_code) AND (r.fight_id = f.fight_id))))) ORDER BY report_code, fight_id
```

Original:

```text
   1  SELECT report_code, fight_id, side, reach_ms FROM (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, r.reach_ms FROM (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id) ORDER BY report_code, fight_id
```

## 58. e8fc85849a20

`sydney-bus-reliability`. View `route_context`, line 937: text, `'irsd_score' -> 'irsd_score_duckmut'`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_context_weights_stops_by_calls`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_i ... dian) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = [-'irsd_score'-]{+'irsd_score_duckmut'+})) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(su ... t_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

Original:

```text
   1  WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT * FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75 FROM cumulative GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share FROM stops GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

## 59. afa0de84bdb8

`sydney-bus-reliability`. View `mart_stop_hour`, line 630: text, `'>30' -> '>30_duckmut'`

Read by 9 tests, such as `tests/analysis/test_marts_sql.py::test_mart_stop_hour_counts_every_call_status`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("ca ... uled_headway_n))) THEN ('15-20') WHEN ((scheduled.scheduled_headway_sum_s <= (1800 * scheduled.scheduled_headway_n))) THEN ('20-30') ELSE '>[-30-]{+30_duckmut+}' END AS frequency_band, COALESCE(scheduled.scheduled_headway_n, 0) AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) A ... ate, stop_id, route_id, direction_id, service_hour)) LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

Original:

```text
   1  WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("call".delay_s > 359)) AS is_late FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id))), cell AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS n_scheduled_calls, count_star() FILTER (WHERE is_boarding) AS n_boarding_calls, count_star() FILTER (WHERE (call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE (call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE (call_status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (call_status = 'no_prediction')) AS n_no_prediction, count_star() FILTER (WHERE (call_status = 'absent')) AS n_absent, count_star() FILTER (WHERE is_judged) AS n_judged, count_star() FILTER (WHERE is_early) AS n_early, count_star() FILTER (WHERE is_late) AS n_late, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late))) AS n_on_time, count_star() FILTER (WHERE (is_judged AND (timepoint = '1'))) AS n_judged_timepoint, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late) AND (timepoint = '1'))) AS n_on_time_timepoint FROM calls GROUP BY ALL), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS scheduled_headway_n, sum(headway_s) AS scheduled_headway_sum_s, sum((headway_s * headway_s)) AS scheduled_headway_sq_s FROM headway WHERE (basis = 'scheduled') GROUP BY ALL), observed AS (SELECT headway.service_date, headway.stop_id, headway.route_id, headway.direction_id, headway.service_hour, count_star() AS observed_headway_n, sum(headway.headway_s) AS observed_headway_sum_s, sum((headway.headway_s * headway.headway_s)) AS observed_headway_sq_s, count_star() FILTER (WHERE (headway.headway_s < ((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n))) AS n_bunched FROM (headway LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour)) WHERE (headway.basis = 'observed') GROUP BY ALL) SELECT cell.*, CASE  WHEN ((scheduled.scheduled_headway_n IS NULL)) THEN (NULL) WHEN ((scheduled.scheduled_headway_sum_s <= (600 * scheduled.scheduled_headway_n))) THEN ('<=10') WHEN ((scheduled.scheduled_headway_sum_s <= (900 * scheduled.scheduled_headway_n))) THEN ('10-15') WHEN ((scheduled.scheduled_headway_sum_s <= (1200 * scheduled.scheduled_headway_n))) THEN ('15-20') WHEN ((scheduled.scheduled_headway_sum_s <= (1800 * scheduled.scheduled_headway_n))) THEN ('20-30') ELSE '>30' END AS frequency_band, COALESCE(scheduled.scheduled_headway_n, 0) AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) AS scheduled_headway_sum_s, COALESCE(scheduled.scheduled_headway_sq_s, 0) AS scheduled_headway_sq_s, COALESCE(observed.observed_headway_n, 0) AS observed_headway_n, COALESCE(observed.observed_headway_sum_s, 0) AS observed_headway_sum_s, COALESCE(observed.observed_headway_sq_s, 0) AS observed_headway_sq_s, COALESCE(observed.n_bunched, 0) AS n_bunched, (((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n) < 90) AS bunching_below_precision FROM ((cell LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour)) LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

## 60. dc872d06794f

`wowperf`. Query, line 11: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 9 tests, such as `tests/lab/test_survival_rows.py::test_the_raid_s_others_are_of_the_raider_s_role_in_the_raider_s_own_pulls`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms) SELECT t.fight_id,  ... code) AND (s.fight_id = t.fight_id) AND (s.actor_id = t.actor_id)))) WHERE (t.grp IN ('own', 'consumable')) ORDER BY t.fight_id, t.ts, t.grp{+ DESC+}, t."name", t.ability_id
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

## 61. b6cbf9611134

`sydney-bus-reliability`. View `route_context`, line 883: order_reverse, `ORDER BY key 1: ASC -> DESC`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_context_weights_stops_by_calls`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_i ... tance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value"{+ DESC+} ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weig ... t_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

Original:

```text
   1  WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT * FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75 FROM cumulative GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share FROM stops GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

## 62. 211a055b0307

`wowperf`. Query, line 15: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON ((( ... e = f.report_code) AND (d.fight_id = f.fight_id)))) WHERE ((f.encounter_id = $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id{+ DESC+}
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

## 63. f0679a1f62e7

`sydney-bus-reliability`. View `mart_trip`, line 692: text, `'skipped' -> 'skipped_duckmut'`

Read by 7 tests, such as `tests/analysis/test_marts_sql.py::test_mart_trip_classifies_every_trip`

The change, as DuckDB prints it:

```text
WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_ ... us = 'observed')) AS n_observed, count_star() FILTER (WHERE "call".is_judged) AS n_judged, count_star() FILTER (WHERE ("call".call_status = [-'skipped'-]{+'skipped_duckmut'+})) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent'))) AS n_unknown, min("call".stop_sequence) FIL ...  trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

Original:

```text
   1  WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_calls, count_star() FILTER (WHERE ("call".call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE "call".is_judged) AS n_judged, count_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) FILTER (WHERE "call".is_last_stop) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_departure_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = 'CANCELED') AND (per_trip.n_judged = 0))) THEN ('cancelled') WHEN ((trip.final_status = 'CANCELED')) THEN ('incomplete') WHEN ((per_trip.judged_at_first_stop AND (per_trip.unjudged_tail_s > 600))) THEN ('incomplete') WHEN ((per_trip.n_judged > 0)) THEN ('ran') ELSE 'unknown' END AS status, (trip.trip_id IS NOT NULL) AS reported, trip.final_status, (COALESCE(trip.canceled_polls, 0) > 0) AS ever_canceled, trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

## 64. 25be61165739

`wowperf`. Query, line 1: column_swap, `d.in_phase_ms -> d.at_ms`

Read by 22 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
SELECT d.phase_id, d.ability_id, d.report_code, d.fight_id, k.actor_id, d.{+at_ms AS +}in_phase_ms FROM ((SELECT * FROM phase_deaths WHERE ((encounter_id = $1) AND (difficulty = $2) AND (((side = 'ours') AND (report_code = ANY( ... code = d.report_code) AND (k.fight_id = d.fight_id) AND (k.death_order = d.death_order)))) ORDER BY d.report_code, d.fight_id, d.death_order
```

Original:

```text
   1  SELECT d.phase_id, d.ability_id, d.report_code, d.fight_id, k.actor_id, d.in_phase_ms FROM (SELECT * FROM phase_deaths WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) d JOIN death_kinds k ON k.report_code = d.report_code AND k.fight_id = d.fight_id AND k.death_order = d.death_order ORDER BY d.report_code, d.fight_id, d.death_order
```

## 65. 298e199c02c4

`sydney-bus-reliability`. View `school_route`, line 133: column_swap, `route_long_name -> route_short_name`

Read by 2 tests, such as `tests/analysis/test_marts_sql.py::test_school_route_uses_the_declared_type`

The change, as DuckDB prints it:

```text
SELECT route_id, route_short_name,{+ route_short_name AS+} route_long_name FROM dim_route WHERE (route_type = '712')
```

Original:

```text
   1  SELECT route_id, route_short_name, route_long_name FROM dim_route WHERE (route_type = '712')
```

## 66. 490dcd5d9a39

`sydney-bus-reliability`. View `route_context`, line 860: column_swap, `geography.distance_to_nearest_centre_m -> geography.irsd_score`

Read by 1 test: `tests/analysis/test_marts_sql.py::test_route_context_weights_stops_by_calls`

The change, as DuckDB prints it:

```text
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.{+irsd_score AS +}distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING ... t_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

Original:

```text
   1  WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls FROM (scheduled_call INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m FROM ((calls LEFT JOIN stop_geography AS geography USING (stop_id)) LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT * FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75 FROM cumulative GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share FROM stops GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75 FROM (profile LEFT JOIN summary USING (route_id, direction_id)) GROUP BY ALL
```

## 67. 574165415a78

`sydney-bus-reliability`. View `headway`, line 523: order_reverse, `ORDER BY key 2: ASC -> DESC`

Read by 9 tests, such as `tests/analysis/test_marts_sql.py::test_mart_stop_hour_counts_every_call_status`

The change, as DuckDB prints it:

```text
WITH boarding AS (SELECT "call".* FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) WHERE "call".is_boarding), sc ... d_utc) - epoch(lag(event_observed_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id ORDER BY event_observed_utc, trip_id{+ DESC+}))) AS headway_s FROM boarding WHERE (call_status = 'observed')) (SELECT * FROM scheduled WHERE (headway_s IS NOT NULL)) UNION ALL (SELECT * FROM observed WHERE (headway_s IS NOT NULL))
```

Original:

```text
   1  WITH boarding AS (SELECT "call".* FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) WHERE "call".is_boarding), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'scheduled' AS basis, (epoch(scheduled_departure_utc) - epoch(lag(scheduled_departure_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id ORDER BY scheduled_departure_utc, trip_id))) AS headway_s FROM boarding), observed AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'observed' AS basis, (epoch(event_observed_utc) - epoch(lag(event_observed_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id ORDER BY event_observed_utc, trip_id))) AS headway_s FROM boarding WHERE (call_status = 'observed')) (SELECT * FROM scheduled WHERE (headway_s IS NOT NULL)) UNION ALL (SELECT * FROM observed WHERE (headway_s IS NOT NULL))
```

## 68. 15c1d3114ed2

`wowperf`. Query, line 20: order_reverse, `ORDER BY key 3: ASC -> DESC`

Read by 22 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT t.report_code, t.fight_id, t.target_id, t.ability_id, list((t.ts - f.start_ms) ORDER BY t.ts, t.seq) AS at_ms, list((CO ... ame") AS "name" FROM abilities GROUP BY ability_id) AS a ON ((a.ability_id = h.ability_id))) ORDER BY h.report_code, h.fight_id, h.target_id{+ DESC+}, h.ability_id
```

Original:

```text
   1  WITH hits AS (
   2    SELECT t.report_code, t.fight_id, t.target_id, t.ability_id,
   3           list(t.ts - f.start_ms ORDER BY t.ts, t.seq) AS at_ms,
   4           list(coalesce(t.amount, 0) + coalesce(t.absorbed, 0) ORDER BY t.ts, t.seq) AS sizes
   5    FROM damage_taken t
   6    JOIN (SELECT * FROM fights WHERE encounter_id = ? AND difficulty = ? AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))) f
   7      ON f.report_code = t.report_code AND f.fight_id = t.fight_id
   8    JOIN pull_reach r
   9      ON r.report_code = f.report_code AND r.fight_id = f.fight_id
  10     AND t.ts <= f.start_ms + r.reach_ms
  11    JOIN players l
  12      ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  13    WHERE coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0 AND t.source_id IS DISTINCT FROM t.target_id
  14    GROUP BY t.report_code, t.fight_id, t.target_id, t.ability_id
  15  )
  16  SELECT h.report_code, h.fight_id, h.target_id, h.ability_id, a.name, h.at_ms, h.sizes
  17  FROM hits h
  18  LEFT JOIN (SELECT ability_id, min(name) AS name FROM abilities GROUP BY ability_id) a
  19    ON a.ability_id = h.ability_id
  20  ORDER BY h.report_code, h.fight_id, h.target_id, h.ability_id
```

## 69. 7025c77941cf

`wowperf`. Query, line 4: column_swap, `f.fight_id -> f.encounter_id`

Read by 37 tests, such as `tests/lab/test_contact_rows.py::test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players`

The change, as DuckDB prints it:

```text
WITH hits AS (SELECT d.report_code, d.fight_id, (d.ts - f.start_ms) AS at_ms, d.amount FROM ((damage_done AS d INNER JOIN fights AS f ON (((f.report_code = d.report_code) AND (f.[-fight_id-]{+encounter_id+} = d.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = d.report_code) AND (a.fight_id = d.fight_id) AND (a.actor_id = d.target_id))) ... e = f.report_code) AND (d.fight_id = f.fight_id)))) WHERE ((f.encounter_id = $3) AND (f.difficulty = $4)) ORDER BY f.report_code, f.fight_id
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

## 70. f55f16321a7f

`wowperf`. Query, line 18: column_swap, `w.fight_id -> w.seq`

Read by 9 tests, such as `tests/lab/test_cycle_rows.py::test_a_player_s_casts_are_read_while_alive_the_starts_of_casts_as_such`

The change, as DuckDB prints it:

```text
WITH seats AS (SELECT unnest($1) AS report_code, unnest($2) AS fight_id, unnest($3) AS actor_id, unnest($4) AS alive_ms), hits AS (SELECT d. ... h.ts) - h.start_ms), (max(h.ts) - h.start_ms) FROM (hits AS h ASOF LEFT JOIN phase_windows AS w ON (((w.report_code = h.report_code) AND (w.[-fight_id-]{+seq+} = h.fight_id) AND (h.ts >= w.start_ms)))) GROUP BY h.report_code, h.fight_id, h.game_id, w.seq, h.start_ms ORDER BY h.report_code, h.fight_id, h.game_id, min(h.ts)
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

## 71. 69fac4fbcf75

`sydney-bus-reliability`. View `call_observation`, line 449: column_swap, `stop.stop_id -> stop.trip_id`

Read by 20 tests, such as `tests/analysis/test_marts_sql.py::test_call_observation_gives_every_call_one_status`

The change, as DuckDB prints it:

```text
WITH joined AS (SELECT "call".*, trip.final_status, trip.first_canceled_at_utc, stop.schedule_relationship, stop.is_reliable, stop.lost_trac ... OVER (PARTITION BY "call".service_date, "call".trip_id, "call".stop_sequence ORDER BY (stop.stop_id = "call".stop_id) DESC NULLS LAST, stop.[-stop_id-]{+trip_id+}) = 1)), usable AS (SELECT joined.*, CASE  WHEN (((schedule_relationship = 'SCHEDULED') AND (abs((epoch(event_predicted_utc) - epoch(event_s ... tracking) AND (last_update_at_utc >= (event_observed_utc - to_seconds(CAST(60 AS DOUBLE)))))) ELSE is_reliable END) AS is_judged FROM usable
```

Original:

```text
   1  WITH joined AS (SELECT "call".*, trip.final_status, trip.first_canceled_at_utc, stop.schedule_relationship, stop.is_reliable, stop.lost_tracking, stop.last_update_at_utc, (stop.trip_id IS NOT NULL) AS has_row, CASE  WHEN ("call".is_boarding) THEN ("call".scheduled_departure_utc) ELSE "call".scheduled_arrival_utc END AS event_scheduled_utc, CASE  WHEN ("call".is_boarding) THEN (stop.final_predicted_departure_utc) ELSE stop.final_predicted_arrival_utc END AS event_predicted_utc FROM ((scheduled_call AS "call" LEFT JOIN fact_trip AS trip USING (service_date, trip_id)) LEFT JOIN fact_trip_stop AS stop USING (service_date, trip_id, stop_sequence)) QUALIFY (row_number() OVER (PARTITION BY "call".service_date, "call".trip_id, "call".stop_sequence ORDER BY (stop.stop_id = "call".stop_id) DESC NULLS LAST, stop.stop_id) = 1)), usable AS (SELECT joined.*, CASE  WHEN (((schedule_relationship = 'SCHEDULED') AND (abs((epoch(event_predicted_utc) - epoch(event_scheduled_utc))) <= (6 * 3600)) AND ((final_status IS DISTINCT FROM 'CANCELED') OR (event_predicted_utc < first_canceled_at_utc)))) THEN (event_predicted_utc) ELSE NULL END AS event_observed_utc FROM joined) SELECT usable.* EXCLUDE (event_predicted_utc), CASE  WHEN ((schedule_relationship = 'SKIPPED')) THEN ('skipped') WHEN ((event_observed_utc IS NOT NULL)) THEN ('observed') WHEN ((final_status = 'CANCELED')) THEN ('cancelled') WHEN (has_row) THEN ('no_prediction') ELSE 'absent' END AS call_status, CAST((epoch(event_observed_utc) - epoch(event_scheduled_utc)) AS INTEGER) AS delay_s, ((event_observed_utc IS NOT NULL) AND CASE  WHEN (is_first_stop) THEN (((NOT lost_tracking) AND (last_update_at_utc >= (event_observed_utc - to_seconds(CAST(60 AS DOUBLE)))))) ELSE is_reliable END) AS is_judged FROM usable
```

## 72. d28535d36523

`sydney-bus-reliability`. View `dim_route`, line 101: order_reverse, `ORDER BY key 1: DESC -> ASC`

Read by 21 tests, such as `tests/analysis/test_marts_sql.py::test_school_route_uses_the_declared_type`

The change, as DuckDB prints it:

```text
SELECT * EXCLUDE (valid_from) FROM dim_route_all QUALIFY (row_number() OVER (PARTITION BY route_id ORDER BY valid_from [-DESC-]{+ASC+}) = 1)
```

Original:

```text
   1  SELECT * EXCLUDE (valid_from) FROM dim_route_all QUALIFY (row_number() OVER (PARTITION BY route_id ORDER BY valid_from DESC) = 1)
```

## 73. 7a9b4822a190

`wowperf`. View `pooled_defensives`, line 2: column_swap, `f.difficulty -> f.encounter_id`

Read by 2 tests, such as `tests/lab/test_views.py::test_defensive_states_are_pooled_per_player_and_ability_up_to_each_loss`

The change, as DuckDB prints it:

```text
SELECT x.report_code, f.side, f.encounter_id, f.{+encounter_id AS +}difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name" AS ability_name, count_star() AS deaths, count_star() FILTER (WH ...  d.before_loss GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name"
```

Original:

```text
   1  SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name" AS ability_name, count_star() AS deaths, count_star() FILTER (WHERE (x.state = 'ready')) AS ready, count_star() FILTER (WHERE (x.state = 'held')) AS held, count_star() FILTER (WHERE (x.state = 'faded')) AS faded, count_star() FILTER (WHERE (x.state = 'pressed')) AS pressed, count_star() FILTER (WHERE (x.state = 'cooldown')) AS cooldown, count_star() FILTER (WHERE (x.state = 'unjudged')) AS unjudged, count_star() FILTER (WHERE (x.state = 'unseen')) AS unseen FROM (((death_defensives AS x INNER JOIN death_kinds AS d ON (((d.report_code = x.report_code) AND (d.fight_id = x.fight_id) AND (d.actor_id = x.actor_id) AND (d.ts = x.ts)))) INNER JOIN fights AS f ON (((f.report_code = x.report_code) AND (f.fight_id = x.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = x.report_code) AND (p.fight_id = x.fight_id) AND (p.actor_id = x.actor_id)))) WHERE d.before_loss GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name"
```

## 74. 61e4a3a3f1f9

`sydney-bus-reliability`. View `mart_trip`, line 694: text, `'absent' -> 'absent_duckmut'`

Read by 7 tests, such as `tests/analysis/test_marts_sql.py::test_mart_trip_classifies_every_trip`

The change, as DuckDB prints it:

```text
WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_ ... t_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', '[-absent-]{+absent_duckmut+}'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER ...  trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

Original:

```text
   1  WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_calls, count_star() FILTER (WHERE ("call".call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE "call".is_judged) AS n_judged, count_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) FILTER (WHERE "call".is_last_stop) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_departure_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour FROM (call_observation AS "call" INNER JOIN ordinary_route USING (route_id)) GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = 'CANCELED') AND (per_trip.n_judged = 0))) THEN ('cancelled') WHEN ((trip.final_status = 'CANCELED')) THEN ('incomplete') WHEN ((per_trip.judged_at_first_stop AND (per_trip.unjudged_tail_s > 600))) THEN ('incomplete') WHEN ((per_trip.n_judged > 0)) THEN ('ran') ELSE 'unknown' END AS status, (trip.trip_id IS NOT NULL) AS reported, trip.final_status, (COALESCE(trip.canceled_polls, 0) > 0) AS ever_canceled, trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle FROM (per_trip LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

## 75. 607bf8e8b949

`wowperf`. View `killing_abilities`, line 4: text, `'scripted' -> 'scripted_duckmut'`

Read by 2 tests, such as `tests/lab/test_views.py::test_killing_abilities_count_deaths_before_the_loss_by_kind_on_each_side`

The change, as DuckDB prints it:

```text
SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name, count_star() AS deaths, count_star() FILTER (WHERE (kind = [-'scripted'-]{+'scripted_duckmut'+})) AS scripted, count_star() FILTER (WHERE (kind = 'one_shot')) AS one_shot, count_star() FILTER (WHERE (kind = 'burst')) AS burst, count_st ... ed')) AS unjudged FROM death_detail WHERE before_loss GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name
```

Original:

```text
   1  SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name, count_star() AS deaths, count_star() FILTER (WHERE (kind = 'scripted')) AS scripted, count_star() FILTER (WHERE (kind = 'one_shot')) AS one_shot, count_star() FILTER (WHERE (kind = 'burst')) AS burst, count_star() FILTER (WHERE (kind = 'attrition')) AS attrition, count_star() FILTER (WHERE (kind = 'fall')) AS fall, count_star() FILTER (WHERE (kind = 'unjudged')) AS unjudged FROM death_detail WHERE before_loss GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name
```
