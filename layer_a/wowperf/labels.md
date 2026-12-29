# Stage 4's sample: 50 survivors from `wowperf`

**Accepted by the maintainer on 2026-12-29, all as proposed.** `labels.json` has them.

The project is [`Dudesons/wowperf`](https://github.com/Dudesons/wowperf), MIT, at commit
`3797a0032d79a0fd28dc7292edd0f1f10398857d`. Six of its test files ran unedited, 103 tests:
`test_views.py`, `test_contact_rows.py`, `test_placement_rows.py`, `test_cooldown_rows.py`,
`test_survival_rows.py` and `test_cycle_rows.py`, in `tests/lab/`.

They read 83 queries and 18 views, with 2,989 mutants. These were sorted by name, shuffled
with `random.Random(20261229)`, and the first 240 judged (`verdicts.jsonl`): 87 killed, 150
survived, 2 invalid, 1 equivalent. The first 50 survivors in that order are the sample.

| | Read | hole | equivalent | neither |
| --- | ---: | ---: | ---: | ---: |
| all | 50 | 35 (70%) | 13 (26%) | 2 (4%) |
| without `null_as_value` | 44 | 35 (80%) | 8 (18%) | 1 (2%) |

The gate is fewer than one in four equivalent, or the operators at fault off by default. It
failed by one, so `null_as_value` (5 of 6 equivalent, no hole) is now off by default. The
second row is that rule applied to the sample that led to it, not a new measurement.

- The labels mean what they did in Stage 0 (`../results/labels.md`).
- Two readers, both Claude Opus 5.6, labelled all 50 without seeing each other's labels or
  the gate. They agreed on all 50. Being the same model, they can share a mistake.
- The example data of all 37 that are not equivalent was run again, from both readers.
  `tests/test_evidence.py` runs the first reader's.
- Random searches found no data that breaks an equivalent. Of the 13, 9 follow from the
  query alone and 4 from `wowperf`'s own code (`depends_on`).
- `ranking` and `frame_mode` were judged apart: 2 mutants, both `frame_mode`, neither killed.

## Not a hole

### [1](sample.md#1-1648054aaca6): equivalent

Line 12, join_type: `INNER JOIN -> FULL JOIN`

A seat with no fight, or a fight with no seat, has NULL on one side, and the inner join to damage_taken that follows (t.report_code = s.report_code, t.ts <= f.start_ms + s.alive_ms) drops both. The full join therefore adds no row.

### [5](sample.md#5-680765825d4d): equivalent

Line 10, null_as_value: `= -> IS NOT DISTINCT FROM`

The two operators differ only where both fight ids are NULL, and the next join, f.fight_id = s.fight_id, drops a seat whose fight id is NULL.

### [7](sample.md#7-f8761d98e345): equivalent

Line 9, join_type: `INNER JOIN -> LEFT JOIN`

A seat with no enemy cast has c.* NULL, and the inner join to actors on c.report_code, like the filter c.event_type = 'cast', drops it.

### [8](sample.md#8-a7415213844d): equivalent

Line 11, null_as_value: `= -> IS NOT DISTINCT FROM`

c.fight_id = s.fight_id in the join before means c.fight_id is never NULL here, so both operators give the same answer.

### [9](sample.md#9-ce616005b969): equivalent

Line 11, join_type: `INNER JOIN -> LEFT JOIN`

A seat with no fight has f.start_ms NULL, and the inner join to positions on p.ts BETWEEN f.start_ms AND ... then drops it.

### [11](sample.md#11-8b264b94a1ac): neither

Line 13, comparison: `= -> >=`

They differ only on a hit whose resourceActor is above 2. The log gives 1 (source), 2 (target) or nothing, as the project measured, but the loader stores whatever number it is sent.

Depends on: The log's own values, measured in .claude/skills/wcl-api/references/events.md:177-184; src/wowperf/lab/store.py:626 copies the field unchecked.

### [13](sample.md#13-7c111fe93d5f): equivalent

Line 4, join_type: `INNER JOIN -> FULL JOIN`

A reach with no fight of the scope gives NULL keys, and a fight with no reach a NULL cut_ms; the join from damage_taken (keys equal, t.ts <= p.cut_ms) drops both.

### [16](sample.md#16-f8f889ab0196): equivalent

Line 9, comparison: `= -> <=`

'cooldown' sorts before every other state the loader writes (dead, faded, held, pressed, ready, unjudged, unseen), so <= keeps it alone. A state sorting before it, such as 'active', would be counted and make them differ.

Depends on: src/wowperf/domain/analysis/recap.py:284-293 (the only states), written by src/wowperf/lab/judge.py:209, from availability_at.

### [18](sample.md#18-c31081c33a18): equivalent

Line 7, join_type: `INNER JOIN -> LEFT JOIN`

A hit whose source is no known actor has a.* NULL, and WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' drops it.

### [19](sample.md#19-70d77aa9763d): equivalent

Line 1, comparison: `= -> >=`

'ours' >= 'others' is true, so a pull of ours would pass if it were among the chosen kills, but those are read from reference_pulls, which keeps side = 'others', and one pull has one row. With a pull of ours named in that list, or a pull held under both sides, they differ.

Depends on: src/wowperf/lab/views.py:254 (reference_pulls keeps side = 'others'), read by src/wowperf/lab/level.py:74-100 (read_choice, kills_near) and passed at src/wowperf/lab/cooldown_rows.py:189-190; src/wowperf/lab/store.py:1096-1100 deletes a pull whatever its side before inserting it; side is only 'ours' or 'others' (store.py:900).

### [27](sample.md#27-bec731d63cea): equivalent

Line 9, null_as_value: `= -> IS NOT DISTINCT FROM`

The operators differ only where both report codes are NULL, and the inner join f.report_code = s.report_code drops such a seat.

### [29](sample.md#29-0720915a0ca4): equivalent

Line 1, null_as_value: `= -> IS NOT DISTINCT FROM`

The operators differ only where the parameter and the pull's difficulty are both NULL, and Python always passes an int; the loader refuses a boss fight with no difficulty as well. With NULL on both sides they differ.

Depends on: src/wowperf/lab/night.py:203 and src/wowperf/lab/player_rows.py:200 (int(...) difficulty, passed to night_measures.py:97-105); src/wowperf/adapters/wcl/ingest.py:312-326 (a fight without a difficulty is refused).

### [35](sample.md#35-febd2237ab6c): neither

Line 12, null_as_value: `<> -> IS DISTINCT FROM`

They differ only on a cast by an NPC whose game id is missing. The log gives every NPC one (the Environment has 0), but the loader stores a missing one as NULL and nothing refuses it.

Depends on: The log's actor list, where NPCs carry a gameID (.claude/skills/wcl-api/references/damage.md:218); src/wowperf/lab/store.py:699 copies the field unchecked.

### [36](sample.md#36-6f6061423067): equivalent

Line 16, null_as_value: `= -> IS NOT DISTINCT FROM`

s.report_code = b.report_code in an earlier inner join means b.report_code is never NULL here, so both operators give the same answer.

### [41](sample.md#41-2d57ec64233d): equivalent

Line 5, join_type: `INNER JOIN -> RIGHT JOIN`

The right join adds, for a fight with no window, a row with both keys NULL, and the filter keeps only a pair of keys that a seat has. A seat of two NULLs would let it through, since DuckDB compares rows with NULLs as equal, but seats come from joins on both keys.

Depends on: src/wowperf/lab/player_rows.py:244-290 (alive_of: each seat's keys were equal to a row of fights) and 112-116 (seats_of).
