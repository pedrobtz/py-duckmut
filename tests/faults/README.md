# Ten faults from real projects

Each file has a fault in a query that a public project ran on DuckDB, and that a commit of
the project then fixed: small tables, the query as it was fixed, and as it was before.
`tests/test_faults.py` asks whether one of the default mutants of the fixed query gives the
rows of the faulty one. This page was written, and the faults were chosen, before any
mutant of these queries was made.

## How they were chosen

On 2026-12-29, GitHub's commit search was asked in three rounds: 20 phrases such as
"fix join condition duckdb" over all of GitHub; five phrases in projects known to query
DuckDB; and six phrases in the tested projects that the first round had found. That gave 2,959
commits. Engines such as DuckDB itself were left out by name, and the second round was read
from a list of projects that was not yet complete, which left 2,279 commits in 569 projects.
Of these, a script kept the 589 that change a few lines of SQL outside of tests. They were
read in the order in which they were found, by project and title and then by patch. The first
commit of a project that meets all of this was taken, until there were ten:

- The query runs on DuckDB, and it is the project's own: SQL engines, translators, linters
  and drivers were passed over by name.
- The fault gives wrong rows. It is not an error, a slow query or a way around DuckDB.
- It can be made with one change to one clause of one `SELECT`. If a commit fixes several
  such faults, the first in its patch counts.
- The project has tests now, and a licence that allows a copy with its notice. For
  nba-monte-carlo no tests were found as of the commit, only later.

These were rejected although they fix wrong rows:

| Commit | Why |
| --- | --- |
| `tobi/imsa_data` 3bd2cf2d, `thanhgiang0607/ecom_project` 91140eb7, `minghao51/equity_lake` afae9536, `mahithpaulin/datum` e2949605, `mcintalmo/personal-finance` 098be8f4 | no licence |
| `etiennechabert/cost-goblin` 95f094c8 | AGPL |
| `candelahq/candela` fe726042 | needs more than one change |
| `kenn-io/msgvault` 184adbbb, 0120ce46, 5c2f4497 and acab50ba; `candelahq/candela` ed934af8 | a second one of a project |
| `MIT-LCP/mimic-code` a817804b | found when there were ten |

Whoever chose them knew the operators, so the choice was not blind. The rules above, and
taking the first that meets them, are there to keep that from mattering.

## What was found

A fault counts as caught if a default mutant of the fixed query gives the faulty query's rows
wherever the two queries differ, on the tables and on samples of their rows. Six are caught
and four are missed. None was exchanged after that was known.

| Fault | Mutant |
| --- | --- |
| agentflow: a condition is missing | `filter_drop`: drop condition 1 of 2 |
| candela: "or no project is given" is missing | `logic`: `OR -> AND`, only where wrong |
| claude-sql: not only the last of each group | `comparison`: `= -> >=` in `row_number() = 1` |
| koality: rows with a value are counted, not all rows | `comparison`: `> -> =`, only where wrong |
| linkml-map-rs: a lookup is not made unique | `comparison`: `= -> >=` in `row_number() = 1` |
| nba-monte-carlo: a rank too many | `constant`: `7 -> 6` |
| agentsview: a condition too many | missed |
| birdcurve-dashboard: the last day ends at its midnight | missed |
| msgvault: a join repeats rows | missed |
| savage-labs: a join on another column | missed |

"Only where wrong" is a weak catch. There the mutant gives other rows than the faulty query
where that one is right: with a project to filter by, and for a day without rows. A test of
just those cases kills the mutant and does not see the fault. The other four mutants are the
fault itself, on every sample. The second value of the parameter in `candela.sql` was added
after the mutants were made, to show this.

Three operators came later and are on by default too: another column (`column_swap`), another
text (`text`), and the other direction of a window's or an aggregate's ORDER BY
(`order_reverse`). They change nothing in the table: six are caught, four are missed. In
savage-labs both columns of the join are wrong, and a mutant changes only one:
`r.sleep_id -> r.id`. For agentflow and claude-sql `column_swap` gives the faulty rows too, but
other mutants do that already. `text` and `order_reverse` give the faulty rows for none of the
ten. Nor does `query_order_reverse`, which is off by default.

`group_distinct_drop` came after 0.1.0, because of the fault in msgvault, and makes it: a
`GROUP BY` without aggregates is dropped, and the join repeats rows. The table above stays as it
was found. That an operator catches the fault it was made for says nothing about others.

The same holds for `join_swap`, which was made because of savage-labs. It changes both columns of
the join: `r.sleep_id = s.id` to `r.date = s.night_date`.

And for `day_shift`, which was made because of birdcurve-dashboard. It finds the day only because
the query here has it written out: the project passes it as a parameter, and there duckmut
does not change it.

The two weak catches have an exact one since then. `or_drop` was made because of candela: it drops
`$project = '' OR`, and is on by default. `count_column` was made because of koality, and turns
`count(*)` into `count(orders.amount)`. It is off by default, because in other projects it gave
almost only noise, so koality is still a weak catch.

## Changes to the queries

The queries are cut down to the part with the fault. Columns that do not matter are gone,
the tables have only the rows that are needed, `NOW()` and parameters have become constants
except in `candela.sql`, and parts that a program puts together are written out. In
`savage-labs.sql` only the join is wrong; the commit also keeps one session for each night.
Keys are declared where the project declares them.

## Licences

The queries come from these projects, under the licence in each file:

- agentflow: MIT, Copyright (c) 2026 AgentFlow contributors
- agentsview: MIT, Copyright (c) 2026 Kenn Software LLC
- birdcurve-dashboard: MIT, Copyright (c) 2026 Mayk Thewessen
- candela: Apache-2.0, Copyright 2025 Candela Contributors; changed as said above
- claude-sql: Apache-2.0, Copyright 2026 Laith Al-Saadoon; changed as said above
- koality: MIT, Copyright (c) 2025 koality maintainers
- linkml-map-rs: Apache-2.0; changed as said above
- msgvault: MIT, Copyright (c) 2025-2026 Wes McKinney
- nba-monte-carlo: MIT, Copyright (c) 2022 Jacob Matson
- savage-labs: MIT, Copyright (c) 2025-2026 Rob Savage

The MIT licence, for those that have it:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this
> software and associated documentation files (the "Software"), to deal in the Software
> without restriction, including without limitation the rights to use, copy, modify, merge,
> publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons
> to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or
> substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
> INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
> PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE
> FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
> OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
> DEALINGS IN THE SOFTWARE.

The Apache License 2.0, for the other three, is in [LICENSE-Apache-2.0](LICENSE-Apache-2.0).
