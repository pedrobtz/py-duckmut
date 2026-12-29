# Stage 11's sample: 75 survivors of three later operators

**Accepted by the maintainer on 2026-12-29, all as proposed.** `labels.json` has them.

The operators are `column_swap`, `text` and `order_reverse`. The survivors are from two public
projects, whose tests ran unedited:

- [`pashri/sydney-bus-reliability`](https://github.com/pashri/sydney-bus-reliability), MIT
  (`sydney.LICENSE`), the copy that Stage 0 used (`../results/notes.md`): `test_marts_sql.py`
  and `test_marts.py`, 50 tests.
- [`Dudesons/wowperf`](https://github.com/Dudesons/wowperf), MIT (`wowperf.LICENSE`), the
  commit and the six test files of Stage 4 (`../wowperf/labels.md`), 103 tests.

## What was judged

`verdicts.jsonl` has each verdict.

| Operator | Project | Made | Judged | Noticed | Survived |
| --- | --- | ---: | ---: | ---: | ---: |
| `column_swap` | sydney-bus-reliability | 369 | 369 | 270 | 99 |
| `column_swap` | wowperf | 1,845 | 240 | 198 | 42 |
| `text` | sydney-bus-reliability | 106 | 106 | 84 | 22 |
| `text` | wowperf | 108 | 108 | 87 | 21 |
| `order_reverse` | sydney-bus-reliability | 31 | 31 | 23 | 8 |
| `order_reverse` | wowperf | 148 | 148 | 57 | 91 |

Survivors in queries that are written in the projects' own test files were left out, 16 of
them. From the rest, 25 of each operator were drawn with the seed 20261229: the queries were
shuffled, and one survivor taken from each in turn, alternating between the projects. Only 8
of `order_reverse` were left in sydney-bus-reliability, so 17 are from wowperf.

## Result

| Operator | Read | hole | neither | equivalent |
| --- | ---: | ---: | ---: | ---: |
| `column_swap` | 25 | 22 (88%) | 2 (8%) | 1 (4%) |
| `text` | 25 | 23 (92%) | 0 | 2 (8%) |
| `order_reverse` | 25 | 6 (24%) | 19 (76%) | 0 |

An operator is on by default if fewer than one in four is equivalent and at least one in
three is a hole. `column_swap` and `text` pass. `order_reverse` does not, but it differs by place:

| `order_reverse` in | Read | hole | neither | Project |
| --- | ---: | ---: | ---: | --- |
| a window or an aggregate | 8 | 5 | 3 | all sydney-bus-reliability |
| the `ORDER BY` of a query | 17 | 1 | 16 | all wowperf |

So the maintainer split it. In a window or an ordered aggregate it is `order_reverse`, which
is on. For the `ORDER BY` of a query it is `query_order_reverse`, which is off. The files here
have the name from before the split, and so do the `id`s of those 17: the name of an operator is part
of the name of a mutant.

## Limits

- Both readers are the same model, Claude Opus 5.6. They labelled all 75 without seeing each
  other's labels and agreed on all, but they can share a mistake.
- The split of `order_reverse` was chosen after the labels were known. It rests on 8
  survivors of one project, all of them in windows, and no new sample has tested it.
- Place and project cannot be told apart here: each place has survivors of one project only.
- wowperf's survivors of `column_swap` come from a sample of 240 of its 1,845.
- One survivor for each query in turn is not a random sample of all survivors. A query with
  many counts for less.
- The labels mean what they did in Stage 0 (`../results/labels.md`). For the order of a query's
  rows, `neither` also stands for a change that the rows show and that the code which reads them
  does not depend on.
- `tests/test_evidence.py` runs the example data of the first reader for all 72 that are not
  equivalent. For the three others, random searches found no data that shows a difference.

`schema-sydney.sql` needs DuckDB's `spatial` extension, for one view. `__init__.py` puts a simple
distance in its place, so that the test needs no download.

## Not a hole

### [13](sample.md#13-82a0323594d7): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 3: ASC -> DESC`

The deaths of one pull come in reverse order. The only reader puts them in lists per phase and ability that are counted, summed or matched by time; only the drawing order of the death marks follows them.

Depends on: src/wowperf/lab/contact_rows.py:150; src/wowperf/lab/contacts.py:874

### [16](sample.md#16-c438e19b1d34): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 2: ASC -> DESC`

Only the order of the pulls changes. The only reader files the rows in a dict by pull and player and looks them up by key; the order within a pull stays.

Depends on: src/wowperf/lab/cooldown_rows.py:128

### [18](sample.md#18-170f2c56e1d9): neither

`sydney-bus-reliability`, line 509, order_reverse: `ORDER BY key 2: ASC -> DESC`

The trip id only orders departures at the same instant. Tied calls have the same service hour, so the same rows come out, except on the night the clocks change, and there the query has no real reason to give the zero gap to one or the other.

### [22](sample.md#22-3cb96e108bb1): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 1: ASC -> DESC`

The only reader makes a median of the item levels and the most frequent size, with ties settled by the size; neither depends on the order of the pulls.

Depends on: src/wowperf/lab/comparable.py:103

### [25](sample.md#25-eded3d1b24bd): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 1: ASC -> DESC`

All rows come in reverse order. The readers count, sum or key the deaths by pull and sort their own output; only the last digit of a float sum could move.

Depends on: src/wowperf/lab/night_measures.py:113; src/wowperf/lab/base_measures.py:221

### [28](sample.md#28-f067de49f1c7): neither

`sydney-bus-reliability`, line 449, order_reverse: `ORDER BY key 2: ASC -> DESC`

It matters only when the feed has two rows at one sequence and neither is at the timetabled stop. The project defines no right row then; the stop id only makes the choice repeatable.

### [29](sample.md#29-49d1d77fe0e5): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 2: ASC -> DESC`

Only the order of the pulls changes. The only reader files the rows in a dict by pull; the order within a pull stays.

Depends on: src/wowperf/lab/cooldown_rows.py:107

### [30](sample.md#30-6343e9f79c8b): neither

`wowperf`, line 26, order_reverse: `ORDER BY key 2: ASC -> DESC`

Only the order of the pulls changes. Hits are joined into contacts by pull and player, and the contacts are then counted, summed or sorted per pull.

Depends on: src/wowperf/lab/contact_rows.py:93; src/wowperf/lab/contacts.py:365

### [32](sample.md#32-03109fea0ccb): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 3: ASC -> DESC`

The seats are only fed to alive_of, whose own query sorts its result again.

Depends on: src/wowperf/lab/survival_rows.py:165; src/wowperf/lab/player_rows.py:268

### [36](sample.md#36-6e212399998a): neither

`sydney-bus-reliability`, line 980, column_swap: `call.departure_s -> call.trip_start_s`

At a first stop the trip start is that same departure. They differ only when one trip has two rows at its first sequence with different times, which the GTFS key forbids though the table has no constraint.

### [40](sample.md#40-f39e3ee65313): equivalent

`wowperf`, line 1, text: `'others' -> 'others_duckmut'`

The join keeps only pulls with side = 'ours', so the branch for other guilds' kills never gives a row, whatever text it compares with. Random databases gave no difference.

### [41](sample.md#41-cec7441e314b): neither

`wowperf`, line 14, order_reverse: `ORDER BY key 2: ASC -> DESC`

Only the order of the pulls changes. The readers sort the presses or group the rows by player and pull, and rows of one moment keep their order.

Depends on: src/wowperf/lab/cycle.py:82; src/wowperf/lab/cycle.py:113; src/wowperf/lab/cycle.py:206

### [44](sample.md#44-a29e0360430f): neither

`wowperf`, line 1, order_reverse: `ORDER BY key 2: ASC -> DESC`

The seats are only fed to alive_of, whose own query sorts its result again, and to a dict of item levels.

Depends on: src/wowperf/lab/player_rows.py:268; src/wowperf/lab/player_rows.py:469

### [46](sample.md#46-69b4bfc4546a): neither

`wowperf`, line 15, order_reverse: `ORDER BY key 3: ASC -> DESC`

The hits of a pull come latest first. The reader only collects names, counts windows in sets, takes the most frequent id with a fixed tie rule and later the earliest moment per pull, none of which depends on the order.

Depends on: src/wowperf/lab/placement_rows.py:182; src/wowperf/lab/placement.py:307; src/wowperf/lab/placement.py:318

### [51](sample.md#51-6e6947782731): equivalent

`wowperf`, line 1, text: `'#' -> '#_duckmut'`

The '#' is used only in the branch for other guilds' kills, and the join keeps only pulls with side = 'ours'. Random databases gave no difference.

### [54](sample.md#54-b0d920d23b48): neither

`wowperf`, line 36, order_reverse: `ORDER BY key 3: ASC -> DESC`

The kinds are read into separate places (steps, end, openings), and the order in time within each kind stays.

Depends on: src/wowperf/lab/boss_life_rows.py:101

### [55](sample.md#55-fb1b8cd1e7cf): neither

`wowperf`, line 19, order_reverse: `ORDER BY key 2: ASC -> DESC`

Only the order of the pulls changes. The only reader files the rows in a dict by player and pull; the order within each stays.

Depends on: src/wowperf/lab/placement_rows.py:140

### [56](sample.md#56-f55af370deac): neither

`wowperf`, line 20, order_reverse: `ORDER BY key 3: ASC -> DESC`

Only the order of the bosses in a pull changes. The only reader files the rows in a dict by pull and boss; the order in time within each stays.

Depends on: src/wowperf/lab/cycle_rows.py:250

### [57](sample.md#57-163b3b2804ed): equivalent

`wowperf`, line 1, column_swap: `r.reach_ms -> r.since_phase_ms`

The changed value is only used in cut_ms, and the outer query does not select or filter on cut_ms. Random databases gave no difference.

### [60](sample.md#60-dc872d06794f): neither

`wowperf`, line 11, order_reverse: `ORDER BY key 3: ASC -> DESC`

Own tools and consumables come in the other order, but the reader files them in separate lists by group and the order within a group stays.

Depends on: src/wowperf/lab/survival_rows.py:121

### [62](sample.md#62-211a055b0307): neither

`wowperf`, line 15, order_reverse: `ORDER BY key 2: ASC -> DESC`

Only the order of the pulls changes. The readers take medians by size, counts, and dicts by pull, and the later query sorts again.

Depends on: src/wowperf/lab/boss_life.py:125; src/wowperf/lab/boss_life_rows.py:125

### [67](sample.md#67-574165415a78): neither

`sydney-bus-reliability`, line 523, order_reverse: `ORDER BY key 2: ASC -> DESC`

The trip id only orders buses predicted to leave at the same instant. When those are scheduled in different hours the zero gap moves to the other hour, but the query has no real reason to prefer one, so this is the order of a tie.

### [68](sample.md#68-15c1d3114ed2): neither

`wowperf`, line 20, order_reverse: `ORDER BY key 3: ASC -> DESC`

Only the order of the players changes. The only reader files the rows in a dict by pull and player; the order of the abilities within each stays.

Depends on: src/wowperf/lab/contact_rows.py:135

### [71](sample.md#71-69fac4fbcf75): neither

`sydney-bus-reliability`, line 449, column_swap: `stop.stop_id -> stop.trip_id`

The trip id is the same for all rows compared, so the second key no longer decides. It matters only when two rows are at one sequence and neither is at the timetabled stop, where the project defines no right row; the choice then depends on the scan order.
