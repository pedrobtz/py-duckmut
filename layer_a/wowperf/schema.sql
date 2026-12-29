CREATE TABLE abilities(report_code VARCHAR, ability_id BIGINT, "name" VARCHAR, icon VARCHAR);

CREATE TABLE actors(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, game_id BIGINT, "name" VARCHAR, actor_type VARCHAR, sub_type VARCHAR, pet_owner INTEGER);

CREATE TABLE add_lives(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, game_id BIGINT, instance INTEGER, arrival_ms BIGINT, death_ms BIGINT, wave INTEGER, state_at_loss VARCHAR);

CREATE TABLE auras(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, ability_id BIGINT, "name" VARCHAR, start_ms BIGINT, end_ms BIGINT);

CREATE TABLE buff_bands(report_code VARCHAR, fight_id INTEGER, source_id INTEGER, target_id INTEGER, ability_id BIGINT, start_ms BIGINT, end_ms BIGINT);

CREATE TABLE casts(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, source_id INTEGER, target_id INTEGER, target_instance INTEGER, ability_id BIGINT, hit_points BIGINT, max_hit_points BIGINT, resource_actor INTEGER, x INTEGER, y INTEGER);

CREATE TABLE damage_done(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, source_id INTEGER, source_instance INTEGER, target_id INTEGER, target_instance INTEGER, ability_id BIGINT, amount BIGINT, absorbed BIGINT, overkill BIGINT, mitigated BIGINT, unmitigated_amount BIGINT, hit_type INTEGER, tick BOOLEAN, is_aoe BOOLEAN, support_id INTEGER, subtracts BOOLEAN);

CREATE TABLE damage_taken(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, source_id INTEGER, source_instance INTEGER, target_id INTEGER, ability_id BIGINT, amount BIGINT, unmitigated_amount BIGINT, absorbed BIGINT, mitigated BIGINT, overkill BIGINT, hit_type INTEGER, tick BOOLEAN, is_aoe BOOLEAN, buffs VARCHAR, resource_actor INTEGER, hit_points BIGINT, max_hit_points BIGINT, x INTEGER, y INTEGER);

CREATE TABLE death_defensives(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, ts BIGINT, grp VARCHAR, owner_id INTEGER, ability_id BIGINT, "name" VARCHAR, state VARCHAR, "seconds" DOUBLE);

CREATE TABLE death_healer_cooldowns(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, ts BIGINT, healer_id INTEGER, ability_id BIGINT, "name" VARCHAR, cooldown_seconds DOUBLE, state VARCHAR, press_ts BIGINT);

CREATE TABLE death_healers(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, ts BIGINT, healer_id INTEGER, died_ts BIGINT, at_player INTEGER, at_self INTEGER, at_other_players INTEGER, at_non_players INTEGER, untargeted INTEGER, last_at_player_ts BIGINT, listed INTEGER);

CREATE TABLE death_kinds(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, ts BIGINT, death_order INTEGER, before_loss BOOLEAN, is_loss BOOLEAN, kind VARCHAR, max_hit_points BIGINT, killing_hit BIGINT, window_damage BIGINT, took_ms BIGINT, hits INTEGER, killing_ability_id BIGINT, loss_reason VARCHAR);

CREATE TABLE deaths(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, target_id INTEGER, killer_id INTEGER, killer_instance INTEGER, killing_ability_id BIGINT);

CREATE TABLE debuffs(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, ability_id BIGINT, source_id INTEGER, source_instance INTEGER, target_id INTEGER, target_instance INTEGER, stack INTEGER);

CREATE TABLE eggs(report_code VARCHAR, fight_id INTEGER, series INTEGER, carrier_id INTEGER, applied_ms BIGINT, pickup_ms BIGINT, pickup_x DOUBLE, pickup_y DOUBLE, "quarter" VARCHAR, also_quarters VARCHAR[], end_ms BIGINT, outcome VARCHAR, cause VARCHAR, cause_read VARCHAR);

CREATE TABLE eggs_hatched_after_stage_one(report_code VARCHAR, fight_id INTEGER, carrier_id INTEGER, applied_ms BIGINT);

CREATE TABLE enemy_cast_positions(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, source_id INTEGER, source_instance INTEGER, target_id INTEGER, ability_id BIGINT, resource_actor INTEGER, x INTEGER, y INTEGER, facing INTEGER);

CREATE TABLE enemy_casts(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, source_id INTEGER, source_instance INTEGER, target_id INTEGER, ability_id BIGINT);

CREATE TABLE enemy_deaths(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, source_id INTEGER, target_id INTEGER, target_instance INTEGER, killer_id INTEGER, killing_ability_id BIGINT, ability_id BIGINT);

CREATE TABLE enemy_debuff_bands(report_code VARCHAR, fight_id INTEGER, owner_id INTEGER, ability_id BIGINT, target_game_id BIGINT, target_instance INTEGER, start_ms BIGINT, end_ms BIGINT);

CREATE TABLE fights(report_code VARCHAR, fight_id INTEGER, side VARCHAR, encounter_id INTEGER, boss_name VARCHAR, difficulty INTEGER, size INTEGER, kill BOOLEAN, fight_percentage DOUBLE, boss_percentage DOUBLE, last_phase INTEGER, start_ms BIGINT, end_ms BIGINT, report_start_ms BIGINT, wcl_partition INTEGER, partition_source VARCHAR, wipe_call_suicide VARCHAR, wipe_call_lead_ms BIGINT);

CREATE TABLE findings(report_code VARCHAR, fight_id INTEGER, seq INTEGER, finding_id VARCHAR, title VARCHAR, detail VARCHAR, confidence VARCHAR, seconds_lost DOUBLE, evidence VARCHAR, facts VARCHAR, pull_index INTEGER, ability_id BIGINT, ability_name VARCHAR, quantifier VARCHAR, player_slug VARCHAR);

CREATE TABLE guild_first_kills(encounter_id INTEGER, difficulty INTEGER, wcl_partition INTEGER, size INTEGER, guild_id BIGINT, kill_start_ms BIGINT);

CREATE TABLE healing(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, source_id INTEGER, target_id INTEGER, ability_id BIGINT, amount BIGINT, soaked_ability_id BIGINT, attacker_id INTEGER);

CREATE TABLE interrupts(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, source_id INTEGER, target_id INTEGER, target_instance INTEGER, ability_id BIGINT, interrupted_ability_id BIGINT);

CREATE TABLE lab_schema("version" INTEGER);

CREATE TABLE mechanic_pulls(report_code VARCHAR, fight_id INTEGER, mechanic VARCHAR, "version" INTEGER);

CREATE TABLE partitions(encounter_id INTEGER, wcl_partition INTEGER, "name" VARCHAR);

CREATE TABLE phase_windows(report_code VARCHAR, fight_id INTEGER, seq INTEGER, phase_id INTEGER, "name" VARCHAR, is_intermission BOOLEAN, start_ms BIGINT, end_ms BIGINT);

CREATE TABLE players(report_code VARCHAR, fight_id INTEGER, actor_id INTEGER, "name" VARCHAR, "server" VARCHAR, class_name VARCHAR, spec VARCHAR, item_level INTEGER, "role" VARCHAR);

CREATE TABLE pull_reach(report_code VARCHAR, fight_id INTEGER, outcome VARCHAR, reach_ms BIGINT, phase_id INTEGER, phase_name VARCHAR, since_phase_ms BIGINT);

CREATE TABLE reference_kills(report_code VARCHAR, fight_id INTEGER, encounter_id INTEGER, difficulty INTEGER, wcl_partition INTEGER, bracket INTEGER, guild_id BIGINT, board_item_level DOUBLE, duration_ms BIGINT, deaths INTEGER, kill_start_ms BIGINT, first_drawn_at VARCHAR);

CREATE TABLE resurrections(report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, source_id INTEGER, target_id INTEGER, ability_id BIGINT);

CREATE TABLE upkeep_pulls(report_code VARCHAR, fight_id INTEGER, "version" INTEGER, debuff_orphans INTEGER, debuff_closed_at_end INTEGER, debuff_unresolved INTEGER, buff_from_before INTEGER, buff_orphans INTEGER, buff_closed_at_end INTEGER);

CREATE VIEW boss_adds AS SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.actor_id, l.game_id, a."name", l.instance, l.arrival_ms, l.death_ms, l.wave, l.state_at_loss FROM ((add_lives AS l INNER JOIN fights AS f ON (((f.report_code = l.report_code) AND (f.fight_id = l.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = l.report_code) AND (a.fight_id = l.fight_id) AND (a.actor_id = l.actor_id))));

CREATE VIEW caster_places AS SELECT report_code, fight_id, seq, ts, event_type, source_id, source_instance, target_id, ability_id, CASE  WHEN ((resource_actor = 1)) THEN (x) ELSE NULL END AS x, CASE  WHEN ((resource_actor = 1)) THEN (y) ELSE NULL END AS y, CASE  WHEN ((resource_actor = 1)) THEN (fmod((fmod(((-(facing)) / 100), (2 * pi())) + (2 * pi())), (2 * pi()))) ELSE NULL END AS direction FROM enemy_cast_positions;

CREATE VIEW death_detail AS SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id, p."name", p."server", p.class_name, p.spec, p."role", d.death_order, d.ts, (d.ts - f.start_ms) AS at_ms, d.before_loss, d.is_loss, d.kind, d.killing_ability_id, a."name" AS ability_name, d.max_hit_points, d.killing_hit, d.window_damage, d.took_ms, d.hits FROM (((death_kinds AS d INNER JOIN fights AS f ON (((f.report_code = d.report_code) AND (f.fight_id = d.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = d.report_code) AND (p.fight_id = d.fight_id) AND (p.actor_id = d.actor_id)))) LEFT JOIN abilities AS a ON (((a.report_code = d.report_code) AND (a.ability_id = d.killing_ability_id))));

CREATE VIEW egg_detail AS SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series, p."name" AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e."quarter", e.also_quarters, e.end_ms, e.outcome, e.cause, (h.applied_ms IS NOT NULL) AS hatched_after_stage_one FROM (((eggs AS e INNER JOIN fights AS f ON (((f.report_code = e.report_code) AND (f.fight_id = e.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = e.report_code) AND (p.fight_id = e.fight_id) AND (p.actor_id = e.carrier_id)))) LEFT JOIN eggs_hatched_after_stage_one AS h ON (((h.report_code = e.report_code) AND (h.fight_id = e.fight_id) AND (h.carrier_id = e.carrier_id) AND (h.applied_ms = e.applied_ms))));

CREATE VIEW killing_abilities AS SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name, count_star() AS deaths, count_star() FILTER (WHERE (kind = 'scripted')) AS scripted, count_star() FILTER (WHERE (kind = 'one_shot')) AS one_shot, count_star() FILTER (WHERE (kind = 'burst')) AS burst, count_star() FILTER (WHERE (kind = 'attrition')) AS attrition, count_star() FILTER (WHERE (kind = 'fall')) AS fall, count_star() FILTER (WHERE (kind = 'unjudged')) AS unjudged FROM death_detail WHERE before_loss GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name;

CREATE VIEW phase_openings AS SELECT w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id, min(w."name") AS "name", (min(w.start_ms) - f.start_ms) AS opened_at_ms FROM (phase_windows AS w INNER JOIN fights AS f ON (((f.report_code = w.report_code) AND (f.fight_id = w.fight_id)))) GROUP BY w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id, f.start_ms;

CREATE VIEW phase_time AS WITH reached AS (SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.difficulty, r.reach_ms, (f.start_ms + r.reach_ms) AS cut_ms FROM (fights AS f INNER JOIN pull_reach AS r ON (((r.report_code = f.report_code) AND (r.fight_id = f.fight_id))))), windowed AS (SELECT c.report_code, c.fight_id, w.phase_id, min(w."name") AS phase_name, bool_or(w.is_intermission) AS is_intermission, sum(greatest((least(w.end_ms, c.cut_ms) - w.start_ms), 0)) AS spent_ms FROM (phase_windows AS w INNER JOIN reached AS c ON (((c.report_code = w.report_code) AND (c.fight_id = w.fight_id)))) GROUP BY c.report_code, c.fight_id, w.phase_id) (SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, w.phase_id, w.phase_name, w.spent_ms, w.is_intermission FROM (reached AS c INNER JOIN windowed AS w ON (((w.report_code = c.report_code) AND (w.fight_id = c.fight_id)))) WHERE (w.spent_ms > 0)) UNION ALL (SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, NULL, NULL, (c.reach_ms - COALESCE(sum(w.spent_ms), 0)), NULL FROM (reached AS c LEFT JOIN windowed AS w ON (((w.report_code = c.report_code) AND (w.fight_id = c.fight_id)))) GROUP BY c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, c.reach_ms HAVING ((c.reach_ms - COALESCE(sum(w.spent_ms), 0)) > 0));

CREATE VIEW phase_visits AS SELECT w.report_code, w.fight_id, w.seq, w.phase_id, w.start_ms, CAST(COALESCE(sum((w.end_ms - w.start_ms)) OVER (PARTITION BY w.report_code, w.fight_id, w.phase_id ORDER BY w.seq ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS BIGINT) AS lived_ms FROM phase_windows AS w;

CREATE VIEW player_hits AS WITH credited AS ((SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.source_id AS actor_id, (COALESCE(d.amount, 0) + COALESCE(d.absorbed, 0)) AS damage FROM damage_done AS d) UNION ALL (SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.support_id, (-((COALESCE(d.amount, 0) + COALESCE(d.absorbed, 0)))) FROM damage_done AS d WHERE (CAST(d.subtracts AS BOOLEAN) IS NOT DISTINCT FROM true))) SELECT c.report_code, c.fight_id, c.ts, c.target_id, COALESCE(o.pet_owner, c.actor_id) AS actor_id, c.damage FROM (credited AS c LEFT JOIN actors AS o ON (((o.report_code = c.report_code) AND (o.fight_id = c.fight_id) AND (o.actor_id = c.actor_id))));

CREATE VIEW player_pulls AS SELECT p.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", count_star() AS pulls, arg_max(p."role", f.start_ms) AS "role" FROM (players AS p INNER JOIN fights AS f ON (((f.report_code = p.report_code) AND (f.fight_id = p.fight_id)))) GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server";

CREATE VIEW pooled_defensives AS SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name" AS ability_name, count_star() AS deaths, count_star() FILTER (WHERE (x.state = 'ready')) AS ready, count_star() FILTER (WHERE (x.state = 'held')) AS held, count_star() FILTER (WHERE (x.state = 'faded')) AS faded, count_star() FILTER (WHERE (x.state = 'pressed')) AS pressed, count_star() FILTER (WHERE (x.state = 'cooldown')) AS cooldown, count_star() FILTER (WHERE (x.state = 'unjudged')) AS unjudged, count_star() FILTER (WHERE (x.state = 'unseen')) AS unseen FROM (((death_defensives AS x INNER JOIN death_kinds AS d ON (((d.report_code = x.report_code) AND (d.fight_id = x.fight_id) AND (d.actor_id = x.actor_id) AND (d.ts = x.ts)))) INNER JOIN fights AS f ON (((f.report_code = x.report_code) AND (f.fight_id = x.fight_id)))) LEFT JOIN players AS p ON (((p.report_code = x.report_code) AND (p.fight_id = x.fight_id) AND (p.actor_id = x.actor_id)))) WHERE d.before_loss GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p."name", p."server", x.grp, x.owner_id, x.ability_id, x."name";

CREATE VIEW positions AS (SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS "source" FROM casts WHERE ((resource_actor = 1) AND (x IS NOT NULL) AND (y IS NOT NULL))) UNION ALL (SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS "source" FROM damage_taken WHERE ((resource_actor = 2) AND (x IS NOT NULL) AND (y IS NOT NULL)));

CREATE VIEW pull_item_levels AS SELECT p.report_code, p.fight_id, avg(p.item_level) AS item_level FROM players AS p GROUP BY p.report_code, p.fight_id;

CREATE VIEW reference_pulls AS SELECT k.report_code, k.fight_id, f.encounter_id, f.difficulty, f.size, k.wcl_partition, k.guild_id, (f.report_start_ms + f.start_ms) AS kill_start_ms, (f.end_ms - f.start_ms) AS duration_ms, i.item_level, k.board_item_level, k.first_drawn_at, k.kill_start_ms AS board_start_ms, g.kill_start_ms AS guild_first_start_ms FROM (((reference_kills AS k INNER JOIN fights AS f ON (((f.report_code = k.report_code) AND (f.fight_id = k.fight_id)))) INNER JOIN pull_item_levels AS i ON (((i.report_code = k.report_code) AND (i.fight_id = k.fight_id)))) LEFT JOIN guild_first_kills AS g ON (((g.encounter_id = k.encounter_id) AND (g.difficulty = k.difficulty) AND (g.wcl_partition = k.wcl_partition) AND (g.size = f.size) AND (g.guild_id = k.guild_id)))) WHERE ((f.side = 'others') AND f.kill AND (i.item_level IS NOT NULL));

CREATE VIEW stage_one_arrivals AS WITH first_stage AS (SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms, arg_min(end_ms, seq) AS end_ms FROM phase_windows WHERE ((phase_id = 1) AND (NOT is_intermission)) GROUP BY report_code, fight_id) SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id, count_star() AS arrived FROM (((add_lives AS l INNER JOIN fights AS f ON (((f.report_code = l.report_code) AND (f.fight_id = l.fight_id)))) INNER JOIN first_stage AS s ON (((s.report_code = l.report_code) AND (s.fight_id = l.fight_id)))) INNER JOIN pull_reach AS r ON (((r.report_code = l.report_code) AND (r.fight_id = l.fight_id)))) WHERE (((f.start_ms + l.arrival_ms) >= s.start_ms) AND ((f.start_ms + l.arrival_ms) < s.end_ms) AND (l.arrival_ms <= r.reach_ms)) GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id;

CREATE VIEW target_damage AS WITH hits AS (SELECT d.report_code, d.fight_id, d.ts, d.target_id, (COALESCE(d.amount, 0) + COALESCE(d.absorbed, 0)) AS damage FROM damage_done AS d WHERE (CAST(d.subtracts AS BOOLEAN) IS DISTINCT FROM true)), phased AS (SELECT h.report_code, h.fight_id, h.ts, h.target_id, h.damage, w.phase_id FROM (hits AS h ASOF LEFT JOIN phase_windows AS w ON (((w.report_code = h.report_code) AND (w.fight_id = h.fight_id) AND (h.ts >= w.start_ms))))) SELECT p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id, a.game_id, any_value(a."name") AS "name", COALESCE(bool_or((a.sub_type = 'Boss')), false) AS is_boss, sum(p.damage) AS damage FROM (((phased AS p INNER JOIN fights AS f ON (((f.report_code = p.report_code) AND (f.fight_id = p.fight_id)))) INNER JOIN pull_reach AS r ON (((r.report_code = p.report_code) AND (r.fight_id = p.fight_id)))) INNER JOIN actors AS a ON (((a.report_code = p.report_code) AND (a.fight_id = p.fight_id) AND (a.actor_id = p.target_id)))) WHERE ((a.actor_type = 'NPC') AND (p.ts <= (f.start_ms + r.reach_ms))) GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id, a.game_id;

CREATE VIEW wipe_summary AS SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.kill, f.boss_percentage, f.start_ms, f.end_ms, (f.end_ms - f.start_ms) AS duration_ms, count(d.actor_id) AS roster_deaths, count(d.actor_id) FILTER (WHERE d.before_loss) AS deaths_before_loss, (max(d.ts) FILTER (WHERE d.is_loss) - f.start_ms) AS lost_at_ms, max(d.loss_reason) FILTER (WHERE d.is_loss) AS loss_reason FROM (fights AS f LEFT JOIN death_kinds AS d ON (((d.report_code = f.report_code) AND (d.fight_id = f.fight_id)))) GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.kill, f.boss_percentage, f.start_ms, f.end_ms;

CREATE VIEW boss_pulls AS SELECT w.report_code, w.fight_id, w.side, w.encounter_id, w.boss_name, w.difficulty, w.kill, w.boss_percentage, w.start_ms, w.end_ms, w.deaths_before_loss, w.loss_reason, f.report_start_ms, f.last_phase, r.outcome, r.reach_ms, r.phase_id, r.phase_name, r.since_phase_ms, l.kind AS loss_kind, l.took_ms AS loss_took_ms, l.ability_name AS loss_ability FROM (((wipe_summary AS w INNER JOIN fights AS f ON (((f.report_code = w.report_code) AND (f.fight_id = w.fight_id)))) INNER JOIN pull_reach AS r ON (((r.report_code = w.report_code) AND (r.fight_id = w.fight_id)))) LEFT JOIN death_detail AS l ON (((l.report_code = w.report_code) AND (l.fight_id = w.fight_id) AND l.is_loss)));

CREATE VIEW counted_deaths AS SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_id, d."name", d."server", d."role", d.death_order, d.at_ms, d.kind, d.took_ms, d.hits, d.killing_ability_id, d.ability_name, EXISTS(SELECT 1 FROM death_defensives AS x WHERE ((x.report_code = d.report_code) AND (x.fight_id = d.fight_id) AND (x.actor_id = d.actor_id) AND (x.ts = d.ts) AND (x.grp = 'own') AND (x.state = 'ready'))) AS own_ready FROM death_detail AS d WHERE d.before_loss;

CREATE VIEW phase_deaths AS SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.death_order, d.at_ms, v.phase_id, COALESCE((((f.start_ms + d.at_ms) - v.start_ms) + v.lived_ms), d.at_ms) AS in_phase_ms, d.killing_ability_id AS ability_id, d.ability_name AS ability, d.own_ready FROM ((counted_deaths AS d INNER JOIN fights AS f ON (((f.report_code = d.report_code) AND (f.fight_id = d.fight_id)))) ASOF LEFT JOIN phase_visits AS v ON (((v.report_code = d.report_code) AND (v.fight_id = d.fight_id) AND ((f.start_ms + d.at_ms) >= v.start_ms))));

CREATE VIEW player_damage AS WITH phased AS (SELECT o.report_code, o.fight_id, o.ts, o.target_id, o.actor_id, o.damage, w.phase_id FROM (player_hits AS o ASOF LEFT JOIN phase_windows AS w ON (((w.report_code = o.report_code) AND (w.fight_id = o.fight_id) AND (o.ts >= w.start_ms))))) SELECT p.report_code, f.side, f.encounter_id, f.difficulty, pl."name", pl."server", p.phase_id, t.game_id, COALESCE(bool_or((t.sub_type = 'Boss')), false) AS is_boss, sum(p.damage) AS damage FROM ((((phased AS p INNER JOIN fights AS f ON (((f.report_code = p.report_code) AND (f.fight_id = p.fight_id)))) INNER JOIN pull_reach AS r ON (((r.report_code = p.report_code) AND (r.fight_id = p.fight_id)))) INNER JOIN actors AS t ON (((t.report_code = p.report_code) AND (t.fight_id = p.fight_id) AND (t.actor_id = p.target_id)))) INNER JOIN players AS pl ON (((pl.report_code = p.report_code) AND (pl.fight_id = p.fight_id) AND (pl.actor_id = p.actor_id)))) WHERE ((t.actor_type = 'NPC') AND (p.ts <= (f.start_ms + r.reach_ms))) GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, pl."name", pl."server", p.phase_id, t.game_id;
