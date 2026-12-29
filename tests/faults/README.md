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

The Apache License 2.0 is at <https://www.apache.org/licenses/LICENSE-2.0>.
