# Labels proposed for the 50 survivors

**Proposed, not final.** The maintainer checks them before the Stage 0 verdict.
Change a label in `labels.json` through its `maintainer` field.

- **hole**: plausible data makes the results differ, and a test should catch it.
- **equivalent**: no data the tables can hold makes them differ.
- **neither**: they can differ, but only on data that should not occur.

## What the labels say

The gate: of the survivors read, at least one in three is a hole and fewer than
half are equivalent, also with `tpch` left out.

| Sets | Read | hole | equivalent | neither | Weighted, hole / equivalent / neither |
| --- | ---: | ---: | ---: | ---: | ---: |
| all three | 50 | 34 (68%) | 11 (22%) | 5 (10%) | 52% / 35% / 13% |
| without `tpch` | 33 | 20 (61%) | 8 (24%) | 5 (15%) | 47% / 35% / 18% |

"Weighted" gives each operator its share of all 1040 survivors (766 without
`tpch`), because the sample is spread evenly over operators and so holds fewer
of the common, noisy ones. It rests on one to five labels per operator, so read
it as a rough estimate.

## How they were made

- Two readers, both Claude Opus 5.6, labelled all 50 without seeing each other's
  labels or the gate's thresholds. They agreed on all 50. Being the same model,
  they can share a mistake.
- Every `hole` and `neither` has example data in `labels.json` (`witness`). All
  40 of the first reader's were run again separately, and the two queries differ
  on each. For some `public` views, small tables stand in for the views below.
- Every `equivalent` had a random search for data that breaks it, which found
  none. For the 3 that rest on a dbt test, data that fails the test does break it.
- One label was changed after the readers: 3d65dd0db956, from `neither` to
  `equivalent`, on reading the upstream model, which its sample does not show.

## Check these 10 first

A reader was less than sure, or the label rests on something outside the query.

### [46954d6454e9](sample-dbt.md#46954d6454e9): neither

`dbt/fct_retail_returns`, line 5, distinct_add: `add DISTINCT`

DISTINCT only removes rows identical in every column, including invoice and line_number, which together name one return line; that needs the same line loaded twice, which should not realistically occur, but no uniqueness test or constraint is shown.

### [39f6007a6e67](sample-dbt.md#39f6007a6e67): neither

`dbt/int_retail_return_matches`, line 30, comparison: `< -> <=`

The two differ only for a cancelled product line with quantity exactly 0, which would appear as a return of 0 units; an invoice line for zero units is not realistic, though no constraint or range test on quantity excludes it.

### [78765a673927](sample-dbt.md#78765a673927): neither

`dbt/stg_co2`, line 3, distinct_add: `add DISTINCT`

DISTINCT only removes raw OWID rows identical in every column, that is a country-year loaded twice; the source has one row per country and year, though nothing shown declares it.

### [671c3a79c57e](sample-public.md#671c3a79c57e): neither

`public/mart_trip`, line 22, filter_drop: `drop FILTER`

The last stop's arrival is the trip's latest arrival unless the timetable has an earlier stop arriving after the last one, which would be an invalid GTFS trip.

### [2008dfc3e843](sample-public.md#2008dfc3e843): neither

`public/route_clockface`, line 57, coalesce_drop: `COALESCE(x, ...) -> x`

The expression can only be null when direction_id is null, because the USING joins then find no match; with a direction present, a single departure or an unlisted headway already gives false, and this feed's trips all carry a direction although GTFS makes it optional.

### [0a39835cf966](sample-dbt.md#0a39835cf966): equivalent

`dbt/fct_cbam_exposure`, line 10, distinct_add: `add DISTINCT`

DISTINCT can only remove identical cbam_goods rows, and the dbt unique test on good_key says there are none; without that uniqueness a duplicated good would fan out the original and not the mutant.

Holds only because of: unique test on cbam_goods.good_key.

### [ea351558d3e5](sample-dbt.md#ea351558d3e5): equivalent

`dbt/fct_co2_estimate_versions`, line 10, distinct_add: `add DISTINCT`

The versions CTE has one row per (country_iso3, year) and both are selected, so output rows can repeat only if the left join matches two dim_country rows, which the dbt unique test on country_iso3 rules out.

Holds only because of: unique test on dim_country.country_iso3.

### [3d65dd0db956](sample-dbt.md#3d65dd0db956): equivalent

`dbt/fct_fx_rates_daily`, line 10, filter_drop: `drop WHERE`

An unquoted currency has no published dates in dim_currency (is_quoted is `p.currency_code is not null`, from the same left join as the dates), so it drops out of the BETWEEN join anyway. Both readers said neither, without having seen dim_currency.

Holds only because of: the definition of dim_currency, an upstream model.

### [ce80829cfd26](sample-dbt.md#ce80829cfd26): equivalent

`dbt/int_cbam_default_factors`, line 56, join_type: `INNER JOIN -> RIGHT JOIN`

priced_goods is built from the same defaults rows, so every non-null good_key finds a match and the RIGHT JOIN adds nothing; only a priced row with a null good_key, which the dbt not_null test excludes, would add a row.

Holds only because of: not_null test on cbam_default_values.good_key.

### [9b89850c840f](sample-public.md#9b89850c840f): equivalent

`public/scheduled_trip`, line 4, join_type: `INNER JOIN -> LEFT JOIN`

An active service without trips adds only a row with a null trip_id, which the inner join to dim_trip drops, and in DuckDB a (date, null) pair in the IN list leaves is_timetabled false rather than null.

## The other 40

Both readers were highly confident.

### [cbdf5a35a86c](sample-public.md#cbdf5a35a86c): equivalent

`public/active_service`, line 27, set_operation: `UNION -> UNION ALL`

The UNION is the left side of EXCEPT, which itself removes duplicates, so whether the union keeps them cannot show in the result.

### [de203902b901](sample-public.md#de203902b901): equivalent

`public/active_service`, line 30, null_as_value: `= -> IS NOT DISTINCT FROM`

Against the literal '1' the two operators differ only when exception_type is null, giving NULL or false, and WHERE rejects both.

### [4692049b4fe6](sample-public.md#4692049b4fe6): equivalent

`public/ordinary_route`, line 7, null_as_value: `= -> IS NOT DISTINCT FROM`

Against the literal '700' the two operators differ only when route_type is null, giving NULL or false, and WHERE rejects both.

### [8a76e6126ee3](sample-tpch.md#8a76e6126ee3): equivalent

`tpch/q08`, line 34, null_as_value: `= -> IS NOT DISTINCT FROM`

p_type is NOT NULL and is compared with a literal, so the two operators always agree.

### [4affb6da8411](sample-tpch.md#4affb6da8411): equivalent

`tpch/q10`, line 21, null_as_value: `= -> IS NOT DISTINCT FROM`

c_nationkey is NOT NULL and n_nationkey is a primary key, so the two operators always agree.

### [75595233554a](sample-tpch.md#75595233554a): equivalent

`tpch/q18`, line 23, null_as_value: `= -> IS NOT DISTINCT FROM`

o_orderkey is a primary key and l_orderkey is NOT NULL, so the two operators always agree.

### [ea7615c12de0](sample-dbt.md#ea7615c12de0): hole

`dbt/dim_date`, line 59, arithmetic: `+ -> -`

quarter_end_date comes out as the day before the previous quarter began (2023-09-30 for January 2024 instead of 2024-03-31) on every row; the unit tests only check the fiscal columns.

### [030bbca0614f](sample-dbt.md#030bbca0614f): hole

`dbt/dim_date`, line 72, arithmetic: `- -> +`

iso_week_start_date moves forward instead of back for every day but Monday (Tuesday 2 January 2024 gives 3 January, not 1 January); no test looks at that column.

### [8a1b4c6662dd](sample-dbt.md#8a1b4c6662dd): hole

`dbt/dim_retail_customer`, line 63, aggregate: `count(DISTINCT x) -> count(x)`

A cancellation invoice with two lines counts as two cancellations instead of one; no test checks n_cancellations.

### [422b0792d0e9](sample-dbt.md#422b0792d0e9): hole

`dbt/dim_retail_customer`, line 69, aggregate: `sum() -> avg()`

A customer with two or more returned revenue lines gets their average instead of their sum in returned_gbp and return_rate_pct; every tested customer has at most one.

### [a61669a876d4](sample-dbt.md#a61669a876d4): hole

`dbt/fct_country_weather_year`, line 29, comparison: `< -> =`

Any day below zero stops counting as a frost day, and only days at exactly 0 count; no test checks frost_days.

### [f7aadedc1cba](sample-dbt.md#f7aadedc1cba): hole

`dbt/fct_fx_rates_periods`, line 42, comparison: `= -> >=`

'year' >= 'half' is true, so yearly rows are keyed on the half-year start and a year with fixings in both halves splits into two 'year' rows; every test fixture stays in the first half of the year.

### [813dd5fa9395](sample-dbt.md#813dd5fa9395): hole

`dbt/fct_retail_customer_cohorts`, line 10, logic: `AND -> OR`

Cancellation lines (and anonymous sales) now count as purchase activity, so a customer who only returned something in a month is counted as retained.

### [b60f7a36e55f](sample-dbt.md#b60f7a36e55f): hole

`dbt/fct_retail_customer_cohorts`, line 18, distinct_drop: `drop DISTINCT`

A customer with two purchase lines in one month has two activity rows, so that customer's monthly net revenue is added twice; every fixture has one line per customer and month.

### [25737b3d8903](sample-dbt.md#25737b3d8903): hole

`dbt/stg_weather_daily`, line 96, arithmetic: `+ -> -`

The haversine-style sum becomes a difference, so grid_distance_km is wrong by thousands of km (11678.1 instead of 2.7 for Berlin); no test checks the column.

### [e44b2b2f7aa5](sample-public.md#e44b2b2f7aa5): hole

`public/call_observation`, line 55, logic: `AND -> OR`

A first-stop departure whose last update is more than 60 s before the event, or whose tracking was lost, now counts as judged; the tests have only a first stop that passes both conditions.

### [3d89a094bc13](sample-public.md#3d89a094bc13): hole

`public/headway`, line 36, distinct_add: `add DISTINCT`

Two equal observed headways in the same stop, route, direction and hour (three buses exactly 10 minutes apart) collapse to one row, which changes the headway count and sums downstream.

### [08839ac8784e](sample-public.md#08839ac8784e): hole

`public/mart_stop_hour`, line 81, coalesce_drop: `COALESCE(x, ...) -> x`

A stop-hour cell with no scheduled headway, such as a last stop or a single departure, gives NULL instead of 0; the sample's own fixture already contains such cells, but no test reads the column there.

### [713facf026f7](sample-public.md#713facf026f7): hole

`public/mart_stop_hour`, line 86, coalesce_drop: `COALESCE(x, ...) -> x`

A stop-hour cell with no observed headway gives NULL instead of 0 for n_bunched; the sample's own fixture already contains such cells, but no test reads the column there.

### [0f2980a6862d](sample-public.md#0f2980a6862d): hole

`public/period`, line 5, between: `BETWEEN excludes its lower bound`

Hour 9 is labelled 'night' instead of 'inter_peak' whatever the data; the test checks hours 5, 8, 14, 17, 21 and 25 but not 9.

### [3d8ebfd34022](sample-public.md#3d8ebfd34022): hole

`public/route_clockface`, line 33, arithmetic: `- -> +`

A regular service whose first departure is not a multiple of the headway past midnight (10:10, 10:40, 11:10) is no longer clockface; the only clockface fixture starts at 10:30 with a 30-minute headway, where + and - agree.

### [ad1986a4b94b](sample-public.md#ad1986a4b94b): hole

`public/route_context`, line 100, filter_drop: `drop FILTER`

The upper quartile of walking population becomes the largest upper quartile of the three measures, usually the distance in metres (1000 instead of 70); no test checks the q75 columns.

### [640e423a8dde](sample-public.md#640e423a8dde): hole

`public/route_league`, line 67, join_type: `INNER JOIN -> FULL JOIN`

An ordinary route with no term-weekday service, such as a withdrawn one, appears as an extra row of nulls; the sample's own fixture already gives 5 rows instead of 3, but the tests filter on one route.

### [578583f12342](sample-public.md#578583f12342): hole

`public/stop_catchment`, line 6, coalesce_drop: `COALESCE(x, ...) -> x`

A stop with no routed mesh block within 800 m gets NULL instead of 0 for walk_population_800m, and route_context then leaves that stop out of its weighted mean; the only fixture stop has routed blocks.

### [0e36d27b63b8](sample-public.md#0e36d27b63b8): hole

`public/stop_catchment`, line 7, logic: `AND -> OR`

People in a mesh block that is routed but more than 800 m away on foot are counted in the 800 m catchment; every routed block in the fixture is within 800 m.

### [edf2d92e9821](sample-public.md#edf2d92e9821): hole

`public/stop_frequency`, line 8, join_type: `INNER JOIN -> LEFT JOIN`

Boarding calls of school, rail-replacement or other excluded routes are counted in the stop's departures and routes; no excluded route runs in the fixture.

### [e6f002eaaba6](sample-tpch.md#e6f002eaaba6): hole

`tpch/q02`, line 33, comparison: `= -> >=`

The minimum cost is taken over all parts with a key up to this one, so a part is lost when a lower-numbered part has a cheaper European supplier; in the fixture the lower-numbered part is dearer.

### [e00b7203c138](sample-tpch.md#e00b7203c138): hole

`tpch/q04`, line 20, order_drop: `drop ORDER BY key 1`

The query promises order by priority; without it DuckDB returned the groups in order of first appearance when the orders were not inserted in priority order.

### [ec891c13fc41](sample-tpch.md#ec891c13fc41): hole

`tpch/q05`, line 3, aggregate: `sum() -> avg()`

A nation with two or more qualifying line items gets the average instead of the total revenue; the fixture has one per nation.

### [f36fc6e61395](sample-tpch.md#f36fc6e61395): hole

`tpch/q07`, line 29, between: `BETWEEN excludes its upper bound`

A line shipped on 1996-12-31, the last day of the range, is left out of revenue; the fixture has no line on that date.

### [28f480ee47d6](sample-tpch.md#28f480ee47d6): hole

`tpch/q11`, line 23, logic: `AND -> OR`

The threshold is computed over nearly a cross join, so it is far too high and German parts that pass the real 0.01% test disappear; the fixture is too small for the inflated threshold to drop a part.

### [1c5c8d703bf1](sample-tpch.md#1c5c8d703bf1): hole

`tpch/q12`, line 23, comparison: `< -> <=`

A line received exactly on its commit date is counted as late; the fixture has no such line.

### [d695f7cb4de1](sample-tpch.md#d695f7cb4de1): hole

`tpch/q13`, line 11, like: `NOT LIKE '%special%requests%' -> '%special%requests'`

An order whose comment has text after 'special ... requests' is no longer excluded; the only such fixture comment ends in 'requests'.

### [6ef9f0d0af06](sample-tpch.md#6ef9f0d0af06): hole

`tpch/q15`, line 29, order_drop: `drop ORDER BY key 1`

The query promises order by s_suppkey; without it suppliers tied for top revenue came back in stored order when not inserted by key.

### [360dd3e69a4b](sample-tpch.md#360dd3e69a4b): hole

`tpch/q16`, line 20, like: `LIKE '%Customer%Complaints%' -> '%Customer%Complaints'`

A supplier whose comment has text after 'Customer ... Complaints' is no longer excluded; the only such fixture comment ends in 'Complaints'.

### [31eec5c9e3d4](sample-tpch.md#31eec5c9e3d4): hole

`tpch/q16`, line 27, order_drop: `drop ORDER BY key 2`

Two brands with the same supplier count are ordered by type instead of brand; the fixture has no tie on supplier_cnt.

### [60df0e3d67e8](sample-tpch.md#60df0e3d67e8): hole

`tpch/q17`, line 12, aggregate: `avg() -> sum()`

The limit becomes 20% of the part's total quantity instead of its average, so ordinary orders count as small; the fixture's quantities fall on the same side of both limits.

### [5282364e77fb](sample-tpch.md#5282364e77fb): hole

`tpch/q19`, line 11, between: `BETWEEN excludes its upper bound`

A Brand#12 part of size 5, the top of the range, is left out of revenue; the fixture has sizes 3 and 6 only.

### [0defa4891197](sample-tpch.md#0defa4891197): hole

`tpch/q20`, line 34, order_drop: `drop ORDER BY key 1`

The query promises order by s_name; without it suppliers came back in stored order when not inserted by name.

### [8043016e0e5e](sample-tpch.md#8043016e0e5e): hole

`tpch/q21`, line 13, filter_drop: `drop condition 4 of 8`

A supplier who delivered on time is counted as having kept the order waiting when no other supplier was late either; every fixture order has a late line from the counted supplier.
