# 17 survivors from `public`, seed 20261230

## cbdf5a35a86c

Set `public`, query `active_service`, line 27: set_operation, `UNION -> UNION ALL`

The change, in the query as DuckDB prints it:

```text
'%Y%m%d')))))) ((SELECT * FROM weekly) UNION [--] {+ALL+} (SELECT service_date, valid_from, service_id FROM exceptions
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `*`: every column, not listed
- `service_date`: not known to be NOT NULL as `service_day.service_date`
- `valid_from`: not known to be NOT NULL as `dim_calendar_dates_all.valid_from`
- `service_id`: not known to be NOT NULL as `dim_calendar_dates_all.service_id`

Original query:

```text
   1  with weekly as (
   2      select day.service_date, cal.valid_from, cal.service_id
   3      from service_day as day
   4      join dim_calendar_all as cal
   5        on cal.valid_from = day.trip_valid_from
   6       and strftime(day.service_date, '%Y%m%d')
   7           between cal.start_date and cal.end_date
   8       and '1' = case isodow(day.service_date)
   9              when 1 then cal.monday
  10              when 2 then cal.tuesday
  11              when 3 then cal.wednesday
  12              when 4 then cal.thursday
  13              when 5 then cal.friday
  14              when 6 then cal.saturday
  15              else cal.sunday
  16           end
  17  ),
  18  exceptions as (
  19      select day.service_date, ex.valid_from, ex.service_id,
  20             ex.exception_type
  21      from service_day as day
  22      join dim_calendar_dates_all as ex
  23        on ex.valid_from = day.trip_valid_from
  24       and ex.date = strftime(day.service_date, '%Y%m%d')
  25  )
  26  (
  27      select * from weekly
  28      union
  29      select service_date, valid_from, service_id
  30      from exceptions where exception_type = '1'
  31  )
  32  except
  33  select service_date, valid_from, service_id
  34  from exceptions where exception_type = '2'
```

Mutant, as DuckDB prints it:

```sql
WITH weekly AS (SELECT "day".service_date, cal.valid_from, cal.service_id
FROM (service_day AS "day"
INNER JOIN dim_calendar_all AS cal ON (((cal.valid_from = "day".trip_valid_from) AND (strftime("day".service_date, '%Y%m%d') BETWEEN cal.start_date AND cal.end_date) AND ('1' = CASE  WHEN ((isodow("day".service_date) = 1)) THEN (cal.monday) WHEN ((isodow("day".service_date) = 2)) THEN (cal.tuesday) WHEN ((isodow("day".service_date) = 3)) THEN (cal.wednesday) WHEN ((isodow("day".service_date) = 4)) THEN (cal.thursday) WHEN ((isodow("day".service_date) = 5)) THEN (cal.friday) WHEN ((isodow("day".service_date) = 6)) THEN (cal.saturday) ELSE cal.sunday END))))), exceptions AS (SELECT "day".service_date, ex.valid_from, ex.service_id, ex.exception_type
FROM (service_day AS "day"
INNER JOIN dim_calendar_dates_all AS ex ON (((ex.valid_from = "day".trip_valid_from) AND (ex.date = strftime("day".service_date, '%Y%m%d')))))) ((SELECT *
FROM weekly)
UNION ALL (SELECT service_date, valid_from, service_id
FROM exceptions
WHERE (exception_type = '1'))) EXCEPT (SELECT service_date, valid_from, service_id
FROM exceptions
WHERE (exception_type = '2'))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- no column is declared NOT NULL

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;
```

Test `test_scheduled_trip_reads_the_calendar_within_its_snapshot`:

```text
def test_scheduled_trip_reads_the_calendar_within_its_snapshot(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """``x`` means weekends in snapshot A, so it runs on Sunday 20th."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        "where service_date = '2026-09-20' order by 1",
    ) == [('a2', True), ('a3', True), ('a4', True), ('a5', True)]
```

Test `test_scheduled_trip_keeps_reported_trips_the_calendar_misses`:

```text
def test_scheduled_trip_keeps_reported_trips_the_calendar_misses(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reported trip with stop times joins the spine; ADDED does not."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        f'where {TUESDAY} order by 1',
    ) == [
        ('k1', True), ('k2', True), ('k3', True), ('k4', True),
        ('k5', True), ('kd', True), ('kn', True), ('ko', False),
    ]
```

Test `test_scheduled_trip_applies_calendar_exceptions`:

```text
def test_scheduled_trip_applies_calendar_exceptions(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """On the 23rd ``x`` is removed and ``wk`` added."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        "where service_date = '2026-09-23'",
    ) == [('ko', True)]
```

Test `test_scheduled_call_counts_hours_past_midnight`:

```text
def test_scheduled_call_counts_hours_past_midnight(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """25:10 on the 22nd is 01:10 on the 23rd, in service hour 25."""
    assert rows_of(
        con, "select timezone('UTC', scheduled_departure_utc), "
        'service_hour '
        f"from scheduled_call where {TUESDAY} and trip_id = 'kn' "
        'and stop_sequence = 1',
    ) == [(datetime(2026, 9, 22, 15, 10), 25)]
```

Test `test_scheduled_call_does_not_board_at_set_down_or_last_stops`:

```text
def test_scheduled_call_does_not_board_at_set_down_or_last_stops(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """pickup_type 1 and the last stop are judged on arrival."""
    assert rows_of(
        con, 'select stop_sequence, is_boarding from scheduled_call '
        f"where {TUESDAY} and trip_id = 'k3' order by 1",
    ) == [(1, True), (2, False), (3, False)]
```

Test `test_call_observation_gives_every_call_one_status`:

```text
def test_call_observation_gives_every_call_one_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Cancelled, absent, day-late and partial runs are told apart."""
    assert call_statuses(con, sequence=1) == {
        'k1': 'observed', 'k2': 'cancelled', 'k3': 'observed',
        'k4': 'absent', 'k5': 'observed', 'ko': 'observed',
        'kd': 'no_prediction', 'kn': 'observed',
    }

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 1
```

Test `test_call_observation_drops_predictions_after_a_cancellation`:

```text
def test_call_observation_drops_predictions_after_a_cancellation(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A partly run trip's later calls are cancelled; SKIPPED is kept."""
    statuses = call_statuses(con, sequence=2)
    assert (statuses['k5'], statuses['ko']) == ('cancelled', 'skipped')

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 2
```

Test `test_call_observation_measures_delay_from_the_timetable`:

```text
def test_call_observation_measures_delay_from_the_timetable(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Delays are observed minus scheduled, in seconds."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, delay_s '
        f"from call_observation where {TUESDAY} and trip_id in ('k1', 'k3') "
        'order by 1, 2',
    ) == [
        ('k1', 1, -59), ('k1', 2, 360), ('k1', 3, -120),
        ('k3', 1, -61), ('k3', 2, 359), ('k3', 3, 30),
    ]
```

Test `test_call_observation_takes_the_row_at_the_timetabled_stop`:

```text
def test_call_observation_takes_the_row_at_the_timetabled_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A sequence the feed reports at two stops keeps the scheduled one."""
    assert rows_of(
        con, 'select stop_id, delay_s from call_observation '
        f"where {TUESDAY} and trip_id = 'k1' and stop_sequence = 2",
    ) == [('s2', 360)]
```

Test `test_call_observation_keeps_a_lone_row_at_another_stop`:

```text
def test_call_observation_keeps_a_lone_row_at_another_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A single row at a different stop still observes the call."""
    assert call_statuses(con, sequence=3)['k3'] == 'observed'

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 3
```

Test `test_call_observation_judges_a_first_stop_on_its_departure`:

```text
def test_call_observation_judges_a_first_stop_on_its_departure(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A fresh first-stop departure counts; lost tracking does not."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, is_judged '
        f"from call_observation where {TUESDAY} and ("
        "(trip_id = 'k5' and stop_sequence = 1) "
        "or (trip_id = 'kn' and stop_sequence = 3)) order by 1",
    ) == [('k5', 1, True), ('kn', 3, False)]
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_trip_classifies_every_trip`:

```text
def test_mart_trip_classifies_every_trip(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Reinstated runs, partial runs and lost tracking each land once."""
    rows = rows_of(
        con, f'select trip_id, status from mart_trip where {TUESDAY}',
    )
    assert {row[0]: row[1] for row in rows} == {
        'k1': 'ran', 'k2': 'cancelled', 'k3': 'ran', 'k4': 'unknown',
        'k5': 'incomplete', 'kd': 'unknown', 'kn': 'incomplete',
        'ko': 'ran',
    }
```

Test `test_mart_trip_measures_the_unjudged_tail`:

```text
def test_mart_trip_measures_the_unjudged_tail(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled seconds from the last judged call to the last stop."""
    assert rows_of(
        con, 'select trip_id, unjudged_tail_s from mart_trip '
        f"where {TUESDAY} and trip_id in ('k1', 'kn') order by 1",
    ) == [('k1', 0), ('kn', 1500)]
```

Test `test_mart_trip_keeps_the_cancellation_evidence`:

```text
def test_mart_trip_keeps_the_cancellation_evidence(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reinstated trip keeps ever_canceled; a missing one is unreported."""
    assert rows_of(
        con, 'select trip_id, ever_canceled, reported, first_stop_delay_s '
        f"from mart_trip where {TUESDAY} and trip_id in ('k1', 'k3', 'k4') "
        'order by 1',
    ) == [('k1', False, True, -59), ('k3', True, True, -61),
          ('k4', False, False, None)]
```

Test `test_stop_frequency_combines_routes`:

```text
def test_stop_frequency_combines_routes(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven departures from s1 in the 08:00 hour."""
    assert rows_of(
        con, 'select n_departures, n_routes from stop_frequency '
        f"where {TUESDAY} and stop_id = 's1' and service_hour = 8",
    ) == [(7, 1)]
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_coverage_reports_no_service_as_zero`:

```text
def test_coverage_reports_no_service_as_zero(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """An SA2 with a stop but no bus reads zero, not missing."""
    assert rows_of(
        con, 'select sa2_code, n_days, n_calls, calls_per_day '
        "from coverage where period = 'am_peak' "
        "and day_type = 'term_weekday' order by 1",
    ) == [('A1', 3, 14, 14 / 3), ('B2', 3, 0, 0.0), ('C3', 3, 0, 0.0)]
```

Test `test_connect_builds_the_marts`:

```text
def test_connect_builds_the_marts(con: duckdb.DuckDBPyConnection) -> None:
    """The trip mart over files matches the one over tables."""
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

Test `test_main_writes_a_database_other_clients_can_open`:

```text
def test_main_writes_a_database_other_clients_can_open(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The file keeps the views, so a later connection sees the marts."""
    root = tmp_path_factory.mktemp('pull')
    export_world(root=root)
    database = root / 'marts.duckdb'
    database.write_bytes(b'stale')
    assert main(argv=[str(root), str(database)]) == 0
    con = duckdb.connect(str(database), read_only=True)
    con.execute('LOAD icu')
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

## de203902b901

Set `public`, query `active_service`, line 30: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
valid_from, service_id FROM exceptions WHERE (exception_type [-=-] {+IS NOT DISTINCT FROM+} '1'))) EXCEPT (SELECT service_date, valid_from, service_id
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `exception_type`: not known to be NOT NULL as `dim_calendar_dates_all.exception_type`

Original query:

```text
   1  with weekly as (
   2      select day.service_date, cal.valid_from, cal.service_id
   3      from service_day as day
   4      join dim_calendar_all as cal
   5        on cal.valid_from = day.trip_valid_from
   6       and strftime(day.service_date, '%Y%m%d')
   7           between cal.start_date and cal.end_date
   8       and '1' = case isodow(day.service_date)
   9              when 1 then cal.monday
  10              when 2 then cal.tuesday
  11              when 3 then cal.wednesday
  12              when 4 then cal.thursday
  13              when 5 then cal.friday
  14              when 6 then cal.saturday
  15              else cal.sunday
  16           end
  17  ),
  18  exceptions as (
  19      select day.service_date, ex.valid_from, ex.service_id,
  20             ex.exception_type
  21      from service_day as day
  22      join dim_calendar_dates_all as ex
  23        on ex.valid_from = day.trip_valid_from
  24       and ex.date = strftime(day.service_date, '%Y%m%d')
  25  )
  26  (
  27      select * from weekly
  28      union
  29      select service_date, valid_from, service_id
  30      from exceptions where exception_type = '1'
  31  )
  32  except
  33  select service_date, valid_from, service_id
  34  from exceptions where exception_type = '2'
```

Mutant, as DuckDB prints it:

```sql
WITH weekly AS (SELECT "day".service_date, cal.valid_from, cal.service_id
FROM (service_day AS "day"
INNER JOIN dim_calendar_all AS cal ON (((cal.valid_from = "day".trip_valid_from) AND (strftime("day".service_date, '%Y%m%d') BETWEEN cal.start_date AND cal.end_date) AND ('1' = CASE  WHEN ((isodow("day".service_date) = 1)) THEN (cal.monday) WHEN ((isodow("day".service_date) = 2)) THEN (cal.tuesday) WHEN ((isodow("day".service_date) = 3)) THEN (cal.wednesday) WHEN ((isodow("day".service_date) = 4)) THEN (cal.thursday) WHEN ((isodow("day".service_date) = 5)) THEN (cal.friday) WHEN ((isodow("day".service_date) = 6)) THEN (cal.saturday) ELSE cal.sunday END))))), exceptions AS (SELECT "day".service_date, ex.valid_from, ex.service_id, ex.exception_type
FROM (service_day AS "day"
INNER JOIN dim_calendar_dates_all AS ex ON (((ex.valid_from = "day".trip_valid_from) AND (ex.date = strftime("day".service_date, '%Y%m%d')))))) ((SELECT *
FROM weekly)
UNION (SELECT service_date, valid_from, service_id
FROM exceptions
WHERE (exception_type IS NOT DISTINCT
FROM '1'))) EXCEPT (SELECT service_date, valid_from, service_id
FROM exceptions
WHERE (exception_type = '2'))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- no column is declared NOT NULL

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;
```

Test `test_scheduled_trip_reads_the_calendar_within_its_snapshot`:

```text
def test_scheduled_trip_reads_the_calendar_within_its_snapshot(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """``x`` means weekends in snapshot A, so it runs on Sunday 20th."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        "where service_date = '2026-09-20' order by 1",
    ) == [('a2', True), ('a3', True), ('a4', True), ('a5', True)]
```

Test `test_scheduled_trip_keeps_reported_trips_the_calendar_misses`:

```text
def test_scheduled_trip_keeps_reported_trips_the_calendar_misses(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reported trip with stop times joins the spine; ADDED does not."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        f'where {TUESDAY} order by 1',
    ) == [
        ('k1', True), ('k2', True), ('k3', True), ('k4', True),
        ('k5', True), ('kd', True), ('kn', True), ('ko', False),
    ]
```

Test `test_scheduled_trip_applies_calendar_exceptions`:

```text
def test_scheduled_trip_applies_calendar_exceptions(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """On the 23rd ``x`` is removed and ``wk`` added."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        "where service_date = '2026-09-23'",
    ) == [('ko', True)]
```

Test `test_scheduled_call_counts_hours_past_midnight`:

```text
def test_scheduled_call_counts_hours_past_midnight(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """25:10 on the 22nd is 01:10 on the 23rd, in service hour 25."""
    assert rows_of(
        con, "select timezone('UTC', scheduled_departure_utc), "
        'service_hour '
        f"from scheduled_call where {TUESDAY} and trip_id = 'kn' "
        'and stop_sequence = 1',
    ) == [(datetime(2026, 9, 22, 15, 10), 25)]
```

Test `test_scheduled_call_does_not_board_at_set_down_or_last_stops`:

```text
def test_scheduled_call_does_not_board_at_set_down_or_last_stops(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """pickup_type 1 and the last stop are judged on arrival."""
    assert rows_of(
        con, 'select stop_sequence, is_boarding from scheduled_call '
        f"where {TUESDAY} and trip_id = 'k3' order by 1",
    ) == [(1, True), (2, False), (3, False)]
```

Test `test_call_observation_gives_every_call_one_status`:

```text
def test_call_observation_gives_every_call_one_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Cancelled, absent, day-late and partial runs are told apart."""
    assert call_statuses(con, sequence=1) == {
        'k1': 'observed', 'k2': 'cancelled', 'k3': 'observed',
        'k4': 'absent', 'k5': 'observed', 'ko': 'observed',
        'kd': 'no_prediction', 'kn': 'observed',
    }

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 1
```

Test `test_call_observation_drops_predictions_after_a_cancellation`:

```text
def test_call_observation_drops_predictions_after_a_cancellation(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A partly run trip's later calls are cancelled; SKIPPED is kept."""
    statuses = call_statuses(con, sequence=2)
    assert (statuses['k5'], statuses['ko']) == ('cancelled', 'skipped')

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 2
```

Test `test_call_observation_measures_delay_from_the_timetable`:

```text
def test_call_observation_measures_delay_from_the_timetable(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Delays are observed minus scheduled, in seconds."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, delay_s '
        f"from call_observation where {TUESDAY} and trip_id in ('k1', 'k3') "
        'order by 1, 2',
    ) == [
        ('k1', 1, -59), ('k1', 2, 360), ('k1', 3, -120),
        ('k3', 1, -61), ('k3', 2, 359), ('k3', 3, 30),
    ]
```

Test `test_call_observation_takes_the_row_at_the_timetabled_stop`:

```text
def test_call_observation_takes_the_row_at_the_timetabled_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A sequence the feed reports at two stops keeps the scheduled one."""
    assert rows_of(
        con, 'select stop_id, delay_s from call_observation '
        f"where {TUESDAY} and trip_id = 'k1' and stop_sequence = 2",
    ) == [('s2', 360)]
```

Test `test_call_observation_keeps_a_lone_row_at_another_stop`:

```text
def test_call_observation_keeps_a_lone_row_at_another_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A single row at a different stop still observes the call."""
    assert call_statuses(con, sequence=3)['k3'] == 'observed'

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 3
```

Test `test_call_observation_judges_a_first_stop_on_its_departure`:

```text
def test_call_observation_judges_a_first_stop_on_its_departure(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A fresh first-stop departure counts; lost tracking does not."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, is_judged '
        f"from call_observation where {TUESDAY} and ("
        "(trip_id = 'k5' and stop_sequence = 1) "
        "or (trip_id = 'kn' and stop_sequence = 3)) order by 1",
    ) == [('k5', 1, True), ('kn', 3, False)]
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_trip_classifies_every_trip`:

```text
def test_mart_trip_classifies_every_trip(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Reinstated runs, partial runs and lost tracking each land once."""
    rows = rows_of(
        con, f'select trip_id, status from mart_trip where {TUESDAY}',
    )
    assert {row[0]: row[1] for row in rows} == {
        'k1': 'ran', 'k2': 'cancelled', 'k3': 'ran', 'k4': 'unknown',
        'k5': 'incomplete', 'kd': 'unknown', 'kn': 'incomplete',
        'ko': 'ran',
    }
```

Test `test_mart_trip_measures_the_unjudged_tail`:

```text
def test_mart_trip_measures_the_unjudged_tail(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled seconds from the last judged call to the last stop."""
    assert rows_of(
        con, 'select trip_id, unjudged_tail_s from mart_trip '
        f"where {TUESDAY} and trip_id in ('k1', 'kn') order by 1",
    ) == [('k1', 0), ('kn', 1500)]
```

Test `test_mart_trip_keeps_the_cancellation_evidence`:

```text
def test_mart_trip_keeps_the_cancellation_evidence(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reinstated trip keeps ever_canceled; a missing one is unreported."""
    assert rows_of(
        con, 'select trip_id, ever_canceled, reported, first_stop_delay_s '
        f"from mart_trip where {TUESDAY} and trip_id in ('k1', 'k3', 'k4') "
        'order by 1',
    ) == [('k1', False, True, -59), ('k3', True, True, -61),
          ('k4', False, False, None)]
```

Test `test_stop_frequency_combines_routes`:

```text
def test_stop_frequency_combines_routes(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven departures from s1 in the 08:00 hour."""
    assert rows_of(
        con, 'select n_departures, n_routes from stop_frequency '
        f"where {TUESDAY} and stop_id = 's1' and service_hour = 8",
    ) == [(7, 1)]
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_coverage_reports_no_service_as_zero`:

```text
def test_coverage_reports_no_service_as_zero(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """An SA2 with a stop but no bus reads zero, not missing."""
    assert rows_of(
        con, 'select sa2_code, n_days, n_calls, calls_per_day '
        "from coverage where period = 'am_peak' "
        "and day_type = 'term_weekday' order by 1",
    ) == [('A1', 3, 14, 14 / 3), ('B2', 3, 0, 0.0), ('C3', 3, 0, 0.0)]
```

Test `test_connect_builds_the_marts`:

```text
def test_connect_builds_the_marts(con: duckdb.DuckDBPyConnection) -> None:
    """The trip mart over files matches the one over tables."""
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

Test `test_main_writes_a_database_other_clients_can_open`:

```text
def test_main_writes_a_database_other_clients_can_open(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The file keeps the views, so a later connection sees the marts."""
    root = tmp_path_factory.mktemp('pull')
    export_world(root=root)
    database = root / 'marts.duckdb'
    database.write_bytes(b'stale')
    assert main(argv=[str(root), str(database)]) == 0
    con = duckdb.connect(str(database), read_only=True)
    con.execute('LOAD icu')
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

## e44b2b2f7aa5

Set `public`, query `call_observation`, line 55: logic, `AND -> OR`

The change, in the query as DuckDB prints it:

```text
 WHEN (is_first_stop) THEN (((NOT lost_tracking) [-AND-] {+OR+} (last_update_at_utc >= (event_observed_utc - to_seconds(CAST(60 AS
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `lost_tracking`: not known to be NOT NULL as `fact_trip_stop.lost_tracking`
- `last_update_at_utc`: not known to be NOT NULL as `fact_trip_stop.last_update_at_utc`
- `event_observed_utc`: computed, not known

Original query:

```text
   1  with joined as (
   2      select
   3          call.*,
   4          trip.final_status,
   5          trip.first_canceled_at_utc,
   6          stop.schedule_relationship,
   7          stop.is_reliable,
   8          stop.lost_tracking,
   9          stop.last_update_at_utc,
  10          stop.trip_id is not null as has_row,
  11          case when call.is_boarding
  12              then call.scheduled_departure_utc
  13              else call.scheduled_arrival_utc
  14          end as event_scheduled_utc,
  15          case when call.is_boarding
  16              then stop.final_predicted_departure_utc
  17              else stop.final_predicted_arrival_utc
  18          end as event_predicted_utc
  19      from scheduled_call as call
  20      left join fact_trip as trip using (service_date, trip_id)
  21      left join fact_trip_stop as stop using (
  22          service_date, trip_id, stop_sequence
  23      )
  24      qualify row_number() over (
  25          partition by call.service_date, call.trip_id, call.stop_sequence
  26          order by stop.stop_id = call.stop_id desc nulls last, stop.stop_id
  27      ) = 1
  28  ),
  29  usable as (
  30      select
  31          joined.*,
  32          case
  33              when schedule_relationship = 'SCHEDULED'
  34               and abs(epoch(event_predicted_utc)
  35                       - epoch(event_scheduled_utc)) <= 6 * 3600
  36               and (final_status is distinct from 'CANCELED'
  37                    or event_predicted_utc < first_canceled_at_utc)
  38              then event_predicted_utc
  39          end as event_observed_utc
  40      from joined
  41  )
  42  select
  43      usable.* exclude (event_predicted_utc),
  44      case
  45          when schedule_relationship = 'SKIPPED' then 'skipped'
  46          when event_observed_utc is not null then 'observed'
  47          when final_status = 'CANCELED' then 'cancelled'
  48          when has_row then 'no_prediction'
  49          else 'absent'
  50      end as call_status,
  51      (epoch(event_observed_utc) - epoch(event_scheduled_utc))::integer
  52          as delay_s,
  53      event_observed_utc is not null and case
  54          when is_first_stop then
  55              not lost_tracking
  56              and last_update_at_utc
  57                  >= event_observed_utc - interval 60 second
  58          else is_reliable
  59      end as is_judged
  60  from usable
```

Mutant, as DuckDB prints it:

```sql
WITH joined AS (SELECT "call".*, trip.final_status, trip.first_canceled_at_utc, stop.schedule_relationship, stop.is_reliable, stop.lost_tracking, stop.last_update_at_utc, (stop.trip_id IS NOT NULL) AS has_row, CASE  WHEN ("call".is_boarding) THEN ("call".scheduled_departure_utc) ELSE "call".scheduled_arrival_utc END AS event_scheduled_utc, CASE  WHEN ("call".is_boarding) THEN (stop.final_predicted_departure_utc) ELSE stop.final_predicted_arrival_utc END AS event_predicted_utc
FROM ((scheduled_call AS "call"
LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
LEFT JOIN fact_trip_stop AS stop USING (service_date, trip_id, stop_sequence))
QUALIFY (row_number() OVER (PARTITION BY "call".service_date, "call".trip_id, "call".stop_sequence
ORDER BY (stop.stop_id = "call".stop_id) DESC NULLS LAST, stop.stop_id) = 1)), usable AS (SELECT joined.*, CASE  WHEN (((schedule_relationship = 'SCHEDULED') AND (abs((epoch(event_predicted_utc) - epoch(event_scheduled_utc))) <= (6 * 3600)) AND ((final_status IS DISTINCT
FROM 'CANCELED') OR (event_predicted_utc < first_canceled_at_utc)))) THEN (event_predicted_utc) ELSE NULL END AS event_observed_utc
FROM joined) SELECT usable.* EXCLUDE (event_predicted_utc), CASE  WHEN ((schedule_relationship = 'SKIPPED')) THEN ('skipped') WHEN ((event_observed_utc IS NOT NULL)) THEN ('observed') WHEN ((final_status = 'CANCELED')) THEN ('cancelled') WHEN (has_row) THEN ('no_prediction') ELSE 'absent' END AS call_status, CAST((epoch(event_observed_utc) - epoch(event_scheduled_utc)) AS INTEGER) AS delay_s, ((event_observed_utc IS NOT NULL) AND CASE  WHEN (is_first_stop) THEN (((NOT lost_tracking) OR (last_update_at_utc >= (event_observed_utc - to_seconds(CAST(60 AS DOUBLE)))))) ELSE is_reliable END) AS is_judged
FROM usable
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE fact_trip_stop (service_date DATE, trip_id VARCHAR, stop_sequence INTEGER, final_predicted_arrival_utc TIMESTAMP WITH TIME ZONE, final_predicted_departure_utc TIMESTAMP WITH TIME ZONE, schedule_relationship VARCHAR, lost_tracking BOOLEAN, is_reliable BOOLEAN, stop_id VARCHAR, last_update_at_utc TIMESTAMP WITH TIME ZONE);
-- '2026-09-22', 'k1', 1, '2026-09-21 21:59:01+00:00', '2026-09-21 21:59:01+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 21:58:51+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:16:00+00:00', '2026-09-21 22:16:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:15:50+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:30:00+00:00', '2026-09-21 22:30:00+00:00', 'SCHEDULED', false, true, 's9', '2026-09-21 22:29:50+00:00'
-- '2026-09-22', 'k1', 3, '2026-09-21 22:18:00+00:00', '2026-09-21 22:18:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 22:17:50+00:00'
-- '2026-09-22', 'k3', 1, '2026-09-21 22:18:59+00:00', '2026-09-21 22:18:59+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:18:49+00:00'
-- '2026-09-22', 'k3', 2, '2026-09-21 22:35:59+00:00', '2026-09-21 22:35:59+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:35:49+00:00'
-- '2026-09-22', 'k3', 3, '2026-09-21 22:40:30+00:00', '2026-09-21 22:40:30+00:00', 'SCHEDULED', false, true, 's8', '2026-09-21 22:40:20+00:00'
-- '2026-09-22', 'k5', 1, NULL, '2026-09-21 22:40:00+00:00', 'SCHEDULED', false, false, 's1', '2026-09-21 22:39:50+00:00'
-- '2026-09-22', 'ko', 1, '2026-09-21 22:41:00+00:00', '2026-09-21 22:41:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:40:50+00:00'
-- '2026-09-22', 'ko', 2, NULL, NULL, 'SKIPPED', false, false, 's2', NULL
-- '2026-09-22', 'ko', 3, '2026-09-21 23:05:00+00:00', '2026-09-21 23:05:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 23:04:50+00:00'
-- '2026-09-22', 'kd', 1, '2026-09-22 22:50:00+00:00', '2026-09-22 22:50:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 22:49:50+00:00'
-- '2026-09-22', 'kn', 1, '2026-09-22 15:10:00+00:00', '2026-09-22 15:10:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 15:09:50+00:00'
-- '2026-09-22', 'kn', 2, '2026-09-22 15:20:00+00:00', '2026-09-22 15:20:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-22 15:19:50+00:00'
-- '2026-09-22', 'kn', 3, '2026-09-22 15:45:00+00:00', '2026-09-22 15:45:00+00:00', 'SCHEDULED', true, false, 's3', '2026-09-22 15:44:50+00:00'
-- '2026-09-20', 'a2', 1, '2026-09-20 00:30:00+00:00', '2026-09-20 00:30:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-20 00:29:50+00:00'
-- '2026-09-20', 'a2', 2, '2026-09-20 00:40:00+00:00', '2026-09-20 00:40:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-20 00:39:50+00:00'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;
```

Test `test_call_observation_gives_every_call_one_status`:

```text
def test_call_observation_gives_every_call_one_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Cancelled, absent, day-late and partial runs are told apart."""
    assert call_statuses(con, sequence=1) == {
        'k1': 'observed', 'k2': 'cancelled', 'k3': 'observed',
        'k4': 'absent', 'k5': 'observed', 'ko': 'observed',
        'kd': 'no_prediction', 'kn': 'observed',
    }

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 1
```

Test `test_call_observation_drops_predictions_after_a_cancellation`:

```text
def test_call_observation_drops_predictions_after_a_cancellation(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A partly run trip's later calls are cancelled; SKIPPED is kept."""
    statuses = call_statuses(con, sequence=2)
    assert (statuses['k5'], statuses['ko']) == ('cancelled', 'skipped')

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 2
```

Test `test_call_observation_measures_delay_from_the_timetable`:

```text
def test_call_observation_measures_delay_from_the_timetable(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Delays are observed minus scheduled, in seconds."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, delay_s '
        f"from call_observation where {TUESDAY} and trip_id in ('k1', 'k3') "
        'order by 1, 2',
    ) == [
        ('k1', 1, -59), ('k1', 2, 360), ('k1', 3, -120),
        ('k3', 1, -61), ('k3', 2, 359), ('k3', 3, 30),
    ]
```

Test `test_call_observation_takes_the_row_at_the_timetabled_stop`:

```text
def test_call_observation_takes_the_row_at_the_timetabled_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A sequence the feed reports at two stops keeps the scheduled one."""
    assert rows_of(
        con, 'select stop_id, delay_s from call_observation '
        f"where {TUESDAY} and trip_id = 'k1' and stop_sequence = 2",
    ) == [('s2', 360)]
```

Test `test_call_observation_keeps_a_lone_row_at_another_stop`:

```text
def test_call_observation_keeps_a_lone_row_at_another_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A single row at a different stop still observes the call."""
    assert call_statuses(con, sequence=3)['k3'] == 'observed'

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 3
```

Test `test_call_observation_judges_a_first_stop_on_its_departure`:

```text
def test_call_observation_judges_a_first_stop_on_its_departure(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A fresh first-stop departure counts; lost tracking does not."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, is_judged '
        f"from call_observation where {TUESDAY} and ("
        "(trip_id = 'k5' and stop_sequence = 1) "
        "or (trip_id = 'kn' and stop_sequence = 3)) order by 1",
    ) == [('k5', 1, True), ('kn', 3, False)]
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_trip_classifies_every_trip`:

```text
def test_mart_trip_classifies_every_trip(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Reinstated runs, partial runs and lost tracking each land once."""
    rows = rows_of(
        con, f'select trip_id, status from mart_trip where {TUESDAY}',
    )
    assert {row[0]: row[1] for row in rows} == {
        'k1': 'ran', 'k2': 'cancelled', 'k3': 'ran', 'k4': 'unknown',
        'k5': 'incomplete', 'kd': 'unknown', 'kn': 'incomplete',
        'ko': 'ran',
    }
```

Test `test_mart_trip_measures_the_unjudged_tail`:

```text
def test_mart_trip_measures_the_unjudged_tail(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled seconds from the last judged call to the last stop."""
    assert rows_of(
        con, 'select trip_id, unjudged_tail_s from mart_trip '
        f"where {TUESDAY} and trip_id in ('k1', 'kn') order by 1",
    ) == [('k1', 0), ('kn', 1500)]
```

Test `test_mart_trip_keeps_the_cancellation_evidence`:

```text
def test_mart_trip_keeps_the_cancellation_evidence(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reinstated trip keeps ever_canceled; a missing one is unreported."""
    assert rows_of(
        con, 'select trip_id, ever_canceled, reported, first_stop_delay_s '
        f"from mart_trip where {TUESDAY} and trip_id in ('k1', 'k3', 'k4') "
        'order by 1',
    ) == [('k1', False, True, -59), ('k3', True, True, -61),
          ('k4', False, False, None)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_connect_builds_the_marts`:

```text
def test_connect_builds_the_marts(con: duckdb.DuckDBPyConnection) -> None:
    """The trip mart over files matches the one over tables."""
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

Test `test_main_writes_a_database_other_clients_can_open`:

```text
def test_main_writes_a_database_other_clients_can_open(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The file keeps the views, so a later connection sees the marts."""
    root = tmp_path_factory.mktemp('pull')
    export_world(root=root)
    database = root / 'marts.duckdb'
    database.write_bytes(b'stale')
    assert main(argv=[str(root), str(database)]) == 0
    con = duckdb.connect(str(database), read_only=True)
    con.execute('LOAD icu')
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

## 3d89a094bc13

Set `public`, query `headway`, line 36: distinct_add, `add DISTINCT`

The change, in the query as DuckDB prints it:

```text
IS NOT NULL)) UNION ALL (SELECT [--] {+DISTINCT+} * FROM observed WHERE (headway_s IS
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `*`: every column, not listed

Original query:

```text
   1  with boarding as (
   2      select call.*
   3      from call_observation as call
   4      join ordinary_route using (route_id)
   5      where call.is_boarding
   6  ),
   7  scheduled as (
   8      select
   9          service_date, stop_id, route_id, direction_id, service_hour,
  10          'scheduled' as basis,
  11          epoch(scheduled_departure_utc)
  12              - epoch(lag(scheduled_departure_utc) over sequence)
  13              as headway_s
  14      from boarding
  15      window sequence as (
  16          partition by service_date, stop_id, route_id, direction_id
  17          order by scheduled_departure_utc, trip_id
  18      )
  19  ),
  20  observed as (
  21      select
  22          service_date, stop_id, route_id, direction_id, service_hour,
  23          'observed' as basis,
  24          epoch(event_observed_utc)
  25              - epoch(lag(event_observed_utc) over sequence)
  26              as headway_s
  27      from boarding
  28      where call_status = 'observed'
  29      window sequence as (
  30          partition by service_date, stop_id, route_id, direction_id
  31          order by event_observed_utc, trip_id
  32      )
  33  )
  34  select * from scheduled where headway_s is not null
  35  union all
  36  select * from observed where headway_s is not null
```

Mutant, as DuckDB prints it:

```sql
WITH boarding AS (SELECT "call".*
FROM (call_observation AS "call"
INNER JOIN ordinary_route USING (route_id))
WHERE "call".is_boarding), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'scheduled' AS basis, (epoch(scheduled_departure_utc) - epoch(lag(scheduled_departure_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id
ORDER BY scheduled_departure_utc, trip_id))) AS headway_s
FROM boarding), observed AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, 'observed' AS basis, (epoch(event_observed_utc) - epoch(lag(event_observed_utc) OVER (PARTITION BY service_date, stop_id, route_id, direction_id
ORDER BY event_observed_utc, trip_id))) AS headway_s
FROM boarding
WHERE (call_status = 'observed')) (SELECT *
FROM scheduled
WHERE (headway_s IS NOT NULL))
UNION ALL (SELECT DISTINCT *
FROM observed
WHERE (headway_s IS NOT NULL))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE fact_trip_stop (service_date DATE, trip_id VARCHAR, stop_sequence INTEGER, final_predicted_arrival_utc TIMESTAMP WITH TIME ZONE, final_predicted_departure_utc TIMESTAMP WITH TIME ZONE, schedule_relationship VARCHAR, lost_tracking BOOLEAN, is_reliable BOOLEAN, stop_id VARCHAR, last_update_at_utc TIMESTAMP WITH TIME ZONE);
-- '2026-09-22', 'k1', 1, '2026-09-21 21:59:01+00:00', '2026-09-21 21:59:01+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 21:58:51+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:16:00+00:00', '2026-09-21 22:16:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:15:50+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:30:00+00:00', '2026-09-21 22:30:00+00:00', 'SCHEDULED', false, true, 's9', '2026-09-21 22:29:50+00:00'
-- '2026-09-22', 'k1', 3, '2026-09-21 22:18:00+00:00', '2026-09-21 22:18:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 22:17:50+00:00'
-- '2026-09-22', 'k3', 1, '2026-09-21 22:18:59+00:00', '2026-09-21 22:18:59+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:18:49+00:00'
-- '2026-09-22', 'k3', 2, '2026-09-21 22:35:59+00:00', '2026-09-21 22:35:59+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:35:49+00:00'
-- '2026-09-22', 'k3', 3, '2026-09-21 22:40:30+00:00', '2026-09-21 22:40:30+00:00', 'SCHEDULED', false, true, 's8', '2026-09-21 22:40:20+00:00'
-- '2026-09-22', 'k5', 1, NULL, '2026-09-21 22:40:00+00:00', 'SCHEDULED', false, false, 's1', '2026-09-21 22:39:50+00:00'
-- '2026-09-22', 'ko', 1, '2026-09-21 22:41:00+00:00', '2026-09-21 22:41:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:40:50+00:00'
-- '2026-09-22', 'ko', 2, NULL, NULL, 'SKIPPED', false, false, 's2', NULL
-- '2026-09-22', 'ko', 3, '2026-09-21 23:05:00+00:00', '2026-09-21 23:05:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 23:04:50+00:00'
-- '2026-09-22', 'kd', 1, '2026-09-22 22:50:00+00:00', '2026-09-22 22:50:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 22:49:50+00:00'
-- '2026-09-22', 'kn', 1, '2026-09-22 15:10:00+00:00', '2026-09-22 15:10:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 15:09:50+00:00'
-- '2026-09-22', 'kn', 2, '2026-09-22 15:20:00+00:00', '2026-09-22 15:20:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-22 15:19:50+00:00'
-- '2026-09-22', 'kn', 3, '2026-09-22 15:45:00+00:00', '2026-09-22 15:45:00+00:00', 'SCHEDULED', true, false, 's3', '2026-09-22 15:44:50+00:00'
-- '2026-09-20', 'a2', 1, '2026-09-20 00:30:00+00:00', '2026-09-20 00:30:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-20 00:29:50+00:00'
-- '2026-09-20', 'a2', 2, '2026-09-20 00:40:00+00:00', '2026-09-20 00:40:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-20 00:39:50+00:00'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;

create or replace view call_observation as
with joined as (
    select
        call.*,
        trip.final_status,
        trip.first_canceled_at_utc,
        stop.schedule_relationship,
        stop.is_reliable,
        stop.lost_tracking,
        stop.last_update_at_utc,
        stop.trip_id is not null as has_row,
        case when call.is_boarding
            then call.scheduled_departure_utc
            else call.scheduled_arrival_utc
        end as event_scheduled_utc,
        case when call.is_boarding
            then stop.final_predicted_departure_utc
            else stop.final_predicted_arrival_utc
        end as event_predicted_utc
    from scheduled_call as call
    left join fact_trip as trip using (service_date, trip_id)
    left join fact_trip_stop as stop using (
        service_date, trip_id, stop_sequence
    )
    qualify row_number() over (
        partition by call.service_date, call.trip_id, call.stop_sequence
        order by stop.stop_id = call.stop_id desc nulls last, stop.stop_id
    ) = 1
),
usable as (
    select
        joined.*,
        case
            when schedule_relationship = 'SCHEDULED'
             and abs(epoch(event_predicted_utc)
                     - epoch(event_scheduled_utc)) <= 6 * 3600
             and (final_status is distinct from 'CANCELED'
                  or event_predicted_utc < first_canceled_at_utc)
            then event_predicted_utc
        end as event_observed_utc
    from joined
)
select
    usable.* exclude (event_predicted_utc),
    case
        when schedule_relationship = 'SKIPPED' then 'skipped'
        when event_observed_utc is not null then 'observed'
        when final_status = 'CANCELED' then 'cancelled'
        when has_row then 'no_prediction'
        else 'absent'
    end as call_status,
    (epoch(event_observed_utc) - epoch(event_scheduled_utc))::integer
        as delay_s,
    event_observed_utc is not null and case
        when is_first_stop then
            not lost_tracking
            and last_update_at_utc
                >= event_observed_utc - interval 60 second
        else is_reliable
    end as is_judged
from usable;
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

## 08839ac8784e

Set `public`, query `mart_stop_hour`, line 81: coalesce_drop, `COALESCE(x, ...) -> x`

The change, in the query as DuckDB prints it:

```text
AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) AS scheduled_headway_sum_s, [-COALESCE(scheduled.scheduled_headway_sq_s, 0)-] {+scheduled.scheduled_headway_sq_s+} AS scheduled_headway_sq_s, COALESCE(observed.observed_headway_n, 0) AS observed_headway_n,
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `scheduled.scheduled_headway_sq_s`: computed, not known

Original query:

```text
   1  with calls as (
   2      select
   3          call.*,
   4          call.is_judged and call.is_boarding
   5              and call.delay_s < -59 as is_early,
   6          call.is_judged and call.delay_s > 359 as is_late
   7      from call_observation as call
   8      join ordinary_route using (route_id)
   9  ),
  10  cell as (
  11      select
  12          service_date, stop_id, route_id, direction_id, service_hour,
  13          count(*) as n_scheduled_calls,
  14          count(*) filter (is_boarding) as n_boarding_calls,
  15          count(*) filter (call_status = 'observed') as n_observed,
  16          count(*) filter (call_status = 'skipped') as n_skipped,
  17          count(*) filter (call_status = 'cancelled') as n_cancelled,
  18          count(*) filter (call_status = 'no_prediction')
  19              as n_no_prediction,
  20          count(*) filter (call_status = 'absent') as n_absent,
  21          count(*) filter (is_judged) as n_judged,
  22          count(*) filter (is_early) as n_early,
  23          count(*) filter (is_late) as n_late,
  24          count(*) filter (is_judged and not is_early and not is_late)
  25              as n_on_time,
  26          count(*) filter (is_judged and timepoint = '1')
  27              as n_judged_timepoint,
  28          count(*) filter (
  29              is_judged and not is_early and not is_late
  30              and timepoint = '1'
  31          ) as n_on_time_timepoint
  32      from calls
  33      group by all
  34  ),
  35  scheduled as (
  36      select
  37          service_date, stop_id, route_id, direction_id, service_hour,
  38          count(*) as scheduled_headway_n,
  39          sum(headway_s) as scheduled_headway_sum_s,
  40          sum(headway_s * headway_s) as scheduled_headway_sq_s
  41      from headway
  42      where basis = 'scheduled'
  43      group by all
  44  ),
  45  observed as (
  46      select
  47          headway.service_date, headway.stop_id, headway.route_id,
  48          headway.direction_id, headway.service_hour,
  49          count(*) as observed_headway_n,
  50          sum(headway.headway_s) as observed_headway_sum_s,
  51          sum(headway.headway_s * headway.headway_s)
  52              as observed_headway_sq_s,
  53          count(*) filter (
  54              headway.headway_s < 0.25 * scheduled.scheduled_headway_sum_s
  55                  / scheduled.scheduled_headway_n
  56          ) as n_bunched
  57      from headway
  58      left join scheduled using (
  59          service_date, stop_id, route_id, direction_id, service_hour
  60      )
  61      where headway.basis = 'observed'
  62      group by all
  63  )
  64  select
  65      cell.*,
  66      case
  67          when scheduled.scheduled_headway_n is null then null
  68          when scheduled.scheduled_headway_sum_s
  69               <= 600 * scheduled.scheduled_headway_n then '<=10'
  70          when scheduled.scheduled_headway_sum_s
  71               <= 900 * scheduled.scheduled_headway_n then '10-15'
  72          when scheduled.scheduled_headway_sum_s
  73               <= 1200 * scheduled.scheduled_headway_n then '15-20'
  74          when scheduled.scheduled_headway_sum_s
  75               <= 1800 * scheduled.scheduled_headway_n then '20-30'
  76          else '>30'
  77      end as frequency_band,
  78      coalesce(scheduled.scheduled_headway_n, 0) as scheduled_headway_n,
  79      coalesce(scheduled.scheduled_headway_sum_s, 0)
  80          as scheduled_headway_sum_s,
  81      coalesce(scheduled.scheduled_headway_sq_s, 0)
  82          as scheduled_headway_sq_s,
  83      coalesce(observed.observed_headway_n, 0) as observed_headway_n,
  84      coalesce(observed.observed_headway_sum_s, 0) as observed_headway_sum_s,
  85      coalesce(observed.observed_headway_sq_s, 0) as observed_headway_sq_s,
  86      coalesce(observed.n_bunched, 0) as n_bunched,
  87      0.25 * scheduled.scheduled_headway_sum_s
  88          / scheduled.scheduled_headway_n < 90 as bunching_below_precision
  89  from cell
  90  left join scheduled using (
  91      service_date, stop_id, route_id, direction_id, service_hour
  92  )
  93  left join observed using (
  94      service_date, stop_id, route_id, direction_id, service_hour
  95  )
```

Mutant, as DuckDB prints it:

```sql
WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("call".delay_s > 359)) AS is_late
FROM (call_observation AS "call"
INNER JOIN ordinary_route USING (route_id))), cell AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS n_scheduled_calls, count_star() FILTER (WHERE is_boarding) AS n_boarding_calls, count_star() FILTER (WHERE (call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE (call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE (call_status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (call_status = 'no_prediction')) AS n_no_prediction, count_star() FILTER (WHERE (call_status = 'absent')) AS n_absent, count_star() FILTER (WHERE is_judged) AS n_judged, count_star() FILTER (WHERE is_early) AS n_early, count_star() FILTER (WHERE is_late) AS n_late, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late))) AS n_on_time, count_star() FILTER (WHERE (is_judged AND (timepoint = '1'))) AS n_judged_timepoint, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late) AND (timepoint = '1'))) AS n_on_time_timepoint
FROM calls
GROUP BY ALL), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS scheduled_headway_n, sum(headway_s) AS scheduled_headway_sum_s, sum((headway_s * headway_s)) AS scheduled_headway_sq_s
FROM headway
WHERE (basis = 'scheduled')
GROUP BY ALL), observed AS (SELECT headway.service_date, headway.stop_id, headway.route_id, headway.direction_id, headway.service_hour, count_star() AS observed_headway_n, sum(headway.headway_s) AS observed_headway_sum_s, sum((headway.headway_s * headway.headway_s)) AS observed_headway_sq_s, count_star() FILTER (WHERE (headway.headway_s < ((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n))) AS n_bunched
FROM (headway
LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour))
WHERE (headway.basis = 'observed')
GROUP BY ALL) SELECT cell.*, CASE  WHEN ((scheduled.scheduled_headway_n IS NULL)) THEN (NULL) WHEN ((scheduled.scheduled_headway_sum_s <= (600 * scheduled.scheduled_headway_n))) THEN ('<=10') WHEN ((scheduled.scheduled_headway_sum_s <= (900 * scheduled.scheduled_headway_n))) THEN ('10-15') WHEN ((scheduled.scheduled_headway_sum_s <= (1200 * scheduled.scheduled_headway_n))) THEN ('15-20') WHEN ((scheduled.scheduled_headway_sum_s <= (1800 * scheduled.scheduled_headway_n))) THEN ('20-30') ELSE '>30' END AS frequency_band, COALESCE(scheduled.scheduled_headway_n, 0) AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) AS scheduled_headway_sum_s, scheduled.scheduled_headway_sq_s AS scheduled_headway_sq_s, COALESCE(observed.observed_headway_n, 0) AS observed_headway_n, COALESCE(observed.observed_headway_sum_s, 0) AS observed_headway_sum_s, COALESCE(observed.observed_headway_sq_s, 0) AS observed_headway_sq_s, COALESCE(observed.n_bunched, 0) AS n_bunched, (((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n) < 90) AS bunching_below_precision
FROM ((cell
LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour))
LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE fact_trip_stop (service_date DATE, trip_id VARCHAR, stop_sequence INTEGER, final_predicted_arrival_utc TIMESTAMP WITH TIME ZONE, final_predicted_departure_utc TIMESTAMP WITH TIME ZONE, schedule_relationship VARCHAR, lost_tracking BOOLEAN, is_reliable BOOLEAN, stop_id VARCHAR, last_update_at_utc TIMESTAMP WITH TIME ZONE);
-- '2026-09-22', 'k1', 1, '2026-09-21 21:59:01+00:00', '2026-09-21 21:59:01+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 21:58:51+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:16:00+00:00', '2026-09-21 22:16:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:15:50+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:30:00+00:00', '2026-09-21 22:30:00+00:00', 'SCHEDULED', false, true, 's9', '2026-09-21 22:29:50+00:00'
-- '2026-09-22', 'k1', 3, '2026-09-21 22:18:00+00:00', '2026-09-21 22:18:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 22:17:50+00:00'
-- '2026-09-22', 'k3', 1, '2026-09-21 22:18:59+00:00', '2026-09-21 22:18:59+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:18:49+00:00'
-- '2026-09-22', 'k3', 2, '2026-09-21 22:35:59+00:00', '2026-09-21 22:35:59+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:35:49+00:00'
-- '2026-09-22', 'k3', 3, '2026-09-21 22:40:30+00:00', '2026-09-21 22:40:30+00:00', 'SCHEDULED', false, true, 's8', '2026-09-21 22:40:20+00:00'
-- '2026-09-22', 'k5', 1, NULL, '2026-09-21 22:40:00+00:00', 'SCHEDULED', false, false, 's1', '2026-09-21 22:39:50+00:00'
-- '2026-09-22', 'ko', 1, '2026-09-21 22:41:00+00:00', '2026-09-21 22:41:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:40:50+00:00'
-- '2026-09-22', 'ko', 2, NULL, NULL, 'SKIPPED', false, false, 's2', NULL
-- '2026-09-22', 'ko', 3, '2026-09-21 23:05:00+00:00', '2026-09-21 23:05:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 23:04:50+00:00'
-- '2026-09-22', 'kd', 1, '2026-09-22 22:50:00+00:00', '2026-09-22 22:50:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 22:49:50+00:00'
-- '2026-09-22', 'kn', 1, '2026-09-22 15:10:00+00:00', '2026-09-22 15:10:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 15:09:50+00:00'
-- '2026-09-22', 'kn', 2, '2026-09-22 15:20:00+00:00', '2026-09-22 15:20:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-22 15:19:50+00:00'
-- '2026-09-22', 'kn', 3, '2026-09-22 15:45:00+00:00', '2026-09-22 15:45:00+00:00', 'SCHEDULED', true, false, 's3', '2026-09-22 15:44:50+00:00'
-- '2026-09-20', 'a2', 1, '2026-09-20 00:30:00+00:00', '2026-09-20 00:30:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-20 00:29:50+00:00'
-- '2026-09-20', 'a2', 2, '2026-09-20 00:40:00+00:00', '2026-09-20 00:40:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-20 00:39:50+00:00'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;

create or replace view call_observation as
with joined as (
    select
        call.*,
        trip.final_status,
        trip.first_canceled_at_utc,
        stop.schedule_relationship,
        stop.is_reliable,
        stop.lost_tracking,
        stop.last_update_at_utc,
        stop.trip_id is not null as has_row,
        case when call.is_boarding
            then call.scheduled_departure_utc
            else call.scheduled_arrival_utc
        end as event_scheduled_utc,
        case when call.is_boarding
            then stop.final_predicted_departure_utc
            else stop.final_predicted_arrival_utc
        end as event_predicted_utc
    from scheduled_call as call
    left join fact_trip as trip using (service_date, trip_id)
    left join fact_trip_stop as stop using (
        service_date, trip_id, stop_sequence
    )
    qualify row_number() over (
        partition by call.service_date, call.trip_id, call.stop_sequence
        order by stop.stop_id = call.stop_id desc nulls last, stop.stop_id
    ) = 1
),
usable as (
    select
        joined.*,
        case
            when schedule_relationship = 'SCHEDULED'
             and abs(epoch(event_predicted_utc)
                     - epoch(event_scheduled_utc)) <= 6 * 3600
             and (final_status is distinct from 'CANCELED'
                  or event_predicted_utc < first_canceled_at_utc)
            then event_predicted_utc
        end as event_observed_utc
    from joined
)
select
    usable.* exclude (event_predicted_utc),
    case
        when schedule_relationship = 'SKIPPED' then 'skipped'
        when event_observed_utc is not null then 'observed'
        when final_status = 'CANCELED' then 'cancelled'
        when has_row then 'no_prediction'
        else 'absent'
    end as call_status,
    (epoch(event_observed_utc) - epoch(event_scheduled_utc))::integer
        as delay_s,
    event_observed_utc is not null and case
        when is_first_stop then
            not lost_tracking
            and last_update_at_utc
                >= event_observed_utc - interval 60 second
        else is_reliable
    end as is_judged
from usable;

create or replace view headway as
with boarding as (
    select call.*
    from call_observation as call
    join ordinary_route using (route_id)
    where call.is_boarding
),
scheduled as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        'scheduled' as basis,
        epoch(scheduled_departure_utc)
            - epoch(lag(scheduled_departure_utc) over sequence)
            as headway_s
    from boarding
    window sequence as (
        partition by service_date, stop_id, route_id, direction_id
        order by scheduled_departure_utc, trip_id
    )
),
observed as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        'observed' as basis,
        epoch(event_observed_utc)
            - epoch(lag(event_observed_utc) over sequence)
            as headway_s
    from boarding
    where call_status = 'observed'
    window sequence as (
        partition by service_date, stop_id, route_id, direction_id
        order by event_observed_utc, trip_id
    )
)
select * from scheduled where headway_s is not null
union all
select * from observed where headway_s is not null;
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

## 713facf026f7

Set `public`, query `mart_stop_hour`, line 86: coalesce_drop, `COALESCE(x, ...) -> x`

The change, in the query as DuckDB prints it:

```text
AS observed_headway_sum_s, COALESCE(observed.observed_headway_sq_s, 0) AS observed_headway_sq_s, [-COALESCE(observed.n_bunched, 0)-] {+observed.n_bunched+} AS n_bunched, (((0.25 * scheduled.scheduled_headway_sum_s) /
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `observed.n_bunched`: computed, not known

Original query:

```text
   1  with calls as (
   2      select
   3          call.*,
   4          call.is_judged and call.is_boarding
   5              and call.delay_s < -59 as is_early,
   6          call.is_judged and call.delay_s > 359 as is_late
   7      from call_observation as call
   8      join ordinary_route using (route_id)
   9  ),
  10  cell as (
  11      select
  12          service_date, stop_id, route_id, direction_id, service_hour,
  13          count(*) as n_scheduled_calls,
  14          count(*) filter (is_boarding) as n_boarding_calls,
  15          count(*) filter (call_status = 'observed') as n_observed,
  16          count(*) filter (call_status = 'skipped') as n_skipped,
  17          count(*) filter (call_status = 'cancelled') as n_cancelled,
  18          count(*) filter (call_status = 'no_prediction')
  19              as n_no_prediction,
  20          count(*) filter (call_status = 'absent') as n_absent,
  21          count(*) filter (is_judged) as n_judged,
  22          count(*) filter (is_early) as n_early,
  23          count(*) filter (is_late) as n_late,
  24          count(*) filter (is_judged and not is_early and not is_late)
  25              as n_on_time,
  26          count(*) filter (is_judged and timepoint = '1')
  27              as n_judged_timepoint,
  28          count(*) filter (
  29              is_judged and not is_early and not is_late
  30              and timepoint = '1'
  31          ) as n_on_time_timepoint
  32      from calls
  33      group by all
  34  ),
  35  scheduled as (
  36      select
  37          service_date, stop_id, route_id, direction_id, service_hour,
  38          count(*) as scheduled_headway_n,
  39          sum(headway_s) as scheduled_headway_sum_s,
  40          sum(headway_s * headway_s) as scheduled_headway_sq_s
  41      from headway
  42      where basis = 'scheduled'
  43      group by all
  44  ),
  45  observed as (
  46      select
  47          headway.service_date, headway.stop_id, headway.route_id,
  48          headway.direction_id, headway.service_hour,
  49          count(*) as observed_headway_n,
  50          sum(headway.headway_s) as observed_headway_sum_s,
  51          sum(headway.headway_s * headway.headway_s)
  52              as observed_headway_sq_s,
  53          count(*) filter (
  54              headway.headway_s < 0.25 * scheduled.scheduled_headway_sum_s
  55                  / scheduled.scheduled_headway_n
  56          ) as n_bunched
  57      from headway
  58      left join scheduled using (
  59          service_date, stop_id, route_id, direction_id, service_hour
  60      )
  61      where headway.basis = 'observed'
  62      group by all
  63  )
  64  select
  65      cell.*,
  66      case
  67          when scheduled.scheduled_headway_n is null then null
  68          when scheduled.scheduled_headway_sum_s
  69               <= 600 * scheduled.scheduled_headway_n then '<=10'
  70          when scheduled.scheduled_headway_sum_s
  71               <= 900 * scheduled.scheduled_headway_n then '10-15'
  72          when scheduled.scheduled_headway_sum_s
  73               <= 1200 * scheduled.scheduled_headway_n then '15-20'
  74          when scheduled.scheduled_headway_sum_s
  75               <= 1800 * scheduled.scheduled_headway_n then '20-30'
  76          else '>30'
  77      end as frequency_band,
  78      coalesce(scheduled.scheduled_headway_n, 0) as scheduled_headway_n,
  79      coalesce(scheduled.scheduled_headway_sum_s, 0)
  80          as scheduled_headway_sum_s,
  81      coalesce(scheduled.scheduled_headway_sq_s, 0)
  82          as scheduled_headway_sq_s,
  83      coalesce(observed.observed_headway_n, 0) as observed_headway_n,
  84      coalesce(observed.observed_headway_sum_s, 0) as observed_headway_sum_s,
  85      coalesce(observed.observed_headway_sq_s, 0) as observed_headway_sq_s,
  86      coalesce(observed.n_bunched, 0) as n_bunched,
  87      0.25 * scheduled.scheduled_headway_sum_s
  88          / scheduled.scheduled_headway_n < 90 as bunching_below_precision
  89  from cell
  90  left join scheduled using (
  91      service_date, stop_id, route_id, direction_id, service_hour
  92  )
  93  left join observed using (
  94      service_date, stop_id, route_id, direction_id, service_hour
  95  )
```

Mutant, as DuckDB prints it:

```sql
WITH calls AS (SELECT "call".*, ("call".is_judged AND "call".is_boarding AND ("call".delay_s < -59)) AS is_early, ("call".is_judged AND ("call".delay_s > 359)) AS is_late
FROM (call_observation AS "call"
INNER JOIN ordinary_route USING (route_id))), cell AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS n_scheduled_calls, count_star() FILTER (WHERE is_boarding) AS n_boarding_calls, count_star() FILTER (WHERE (call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE (call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE (call_status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (call_status = 'no_prediction')) AS n_no_prediction, count_star() FILTER (WHERE (call_status = 'absent')) AS n_absent, count_star() FILTER (WHERE is_judged) AS n_judged, count_star() FILTER (WHERE is_early) AS n_early, count_star() FILTER (WHERE is_late) AS n_late, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late))) AS n_on_time, count_star() FILTER (WHERE (is_judged AND (timepoint = '1'))) AS n_judged_timepoint, count_star() FILTER (WHERE (is_judged AND (NOT is_early) AND (NOT is_late) AND (timepoint = '1'))) AS n_on_time_timepoint
FROM calls
GROUP BY ALL), scheduled AS (SELECT service_date, stop_id, route_id, direction_id, service_hour, count_star() AS scheduled_headway_n, sum(headway_s) AS scheduled_headway_sum_s, sum((headway_s * headway_s)) AS scheduled_headway_sq_s
FROM headway
WHERE (basis = 'scheduled')
GROUP BY ALL), observed AS (SELECT headway.service_date, headway.stop_id, headway.route_id, headway.direction_id, headway.service_hour, count_star() AS observed_headway_n, sum(headway.headway_s) AS observed_headway_sum_s, sum((headway.headway_s * headway.headway_s)) AS observed_headway_sq_s, count_star() FILTER (WHERE (headway.headway_s < ((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n))) AS n_bunched
FROM (headway
LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour))
WHERE (headway.basis = 'observed')
GROUP BY ALL) SELECT cell.*, CASE  WHEN ((scheduled.scheduled_headway_n IS NULL)) THEN (NULL) WHEN ((scheduled.scheduled_headway_sum_s <= (600 * scheduled.scheduled_headway_n))) THEN ('<=10') WHEN ((scheduled.scheduled_headway_sum_s <= (900 * scheduled.scheduled_headway_n))) THEN ('10-15') WHEN ((scheduled.scheduled_headway_sum_s <= (1200 * scheduled.scheduled_headway_n))) THEN ('15-20') WHEN ((scheduled.scheduled_headway_sum_s <= (1800 * scheduled.scheduled_headway_n))) THEN ('20-30') ELSE '>30' END AS frequency_band, COALESCE(scheduled.scheduled_headway_n, 0) AS scheduled_headway_n, COALESCE(scheduled.scheduled_headway_sum_s, 0) AS scheduled_headway_sum_s, COALESCE(scheduled.scheduled_headway_sq_s, 0) AS scheduled_headway_sq_s, COALESCE(observed.observed_headway_n, 0) AS observed_headway_n, COALESCE(observed.observed_headway_sum_s, 0) AS observed_headway_sum_s, COALESCE(observed.observed_headway_sq_s, 0) AS observed_headway_sq_s, observed.n_bunched AS n_bunched, (((0.25 * scheduled.scheduled_headway_sum_s) / scheduled.scheduled_headway_n) < 90) AS bunching_below_precision
FROM ((cell
LEFT JOIN scheduled USING (service_date, stop_id, route_id, direction_id, service_hour))
LEFT JOIN observed USING (service_date, stop_id, route_id, direction_id, service_hour))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE fact_trip_stop (service_date DATE, trip_id VARCHAR, stop_sequence INTEGER, final_predicted_arrival_utc TIMESTAMP WITH TIME ZONE, final_predicted_departure_utc TIMESTAMP WITH TIME ZONE, schedule_relationship VARCHAR, lost_tracking BOOLEAN, is_reliable BOOLEAN, stop_id VARCHAR, last_update_at_utc TIMESTAMP WITH TIME ZONE);
-- '2026-09-22', 'k1', 1, '2026-09-21 21:59:01+00:00', '2026-09-21 21:59:01+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 21:58:51+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:16:00+00:00', '2026-09-21 22:16:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:15:50+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:30:00+00:00', '2026-09-21 22:30:00+00:00', 'SCHEDULED', false, true, 's9', '2026-09-21 22:29:50+00:00'
-- '2026-09-22', 'k1', 3, '2026-09-21 22:18:00+00:00', '2026-09-21 22:18:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 22:17:50+00:00'
-- '2026-09-22', 'k3', 1, '2026-09-21 22:18:59+00:00', '2026-09-21 22:18:59+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:18:49+00:00'
-- '2026-09-22', 'k3', 2, '2026-09-21 22:35:59+00:00', '2026-09-21 22:35:59+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:35:49+00:00'
-- '2026-09-22', 'k3', 3, '2026-09-21 22:40:30+00:00', '2026-09-21 22:40:30+00:00', 'SCHEDULED', false, true, 's8', '2026-09-21 22:40:20+00:00'
-- '2026-09-22', 'k5', 1, NULL, '2026-09-21 22:40:00+00:00', 'SCHEDULED', false, false, 's1', '2026-09-21 22:39:50+00:00'
-- '2026-09-22', 'ko', 1, '2026-09-21 22:41:00+00:00', '2026-09-21 22:41:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:40:50+00:00'
-- '2026-09-22', 'ko', 2, NULL, NULL, 'SKIPPED', false, false, 's2', NULL
-- '2026-09-22', 'ko', 3, '2026-09-21 23:05:00+00:00', '2026-09-21 23:05:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 23:04:50+00:00'
-- '2026-09-22', 'kd', 1, '2026-09-22 22:50:00+00:00', '2026-09-22 22:50:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 22:49:50+00:00'
-- '2026-09-22', 'kn', 1, '2026-09-22 15:10:00+00:00', '2026-09-22 15:10:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 15:09:50+00:00'
-- '2026-09-22', 'kn', 2, '2026-09-22 15:20:00+00:00', '2026-09-22 15:20:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-22 15:19:50+00:00'
-- '2026-09-22', 'kn', 3, '2026-09-22 15:45:00+00:00', '2026-09-22 15:45:00+00:00', 'SCHEDULED', true, false, 's3', '2026-09-22 15:44:50+00:00'
-- '2026-09-20', 'a2', 1, '2026-09-20 00:30:00+00:00', '2026-09-20 00:30:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-20 00:29:50+00:00'
-- '2026-09-20', 'a2', 2, '2026-09-20 00:40:00+00:00', '2026-09-20 00:40:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-20 00:39:50+00:00'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;

create or replace view call_observation as
with joined as (
    select
        call.*,
        trip.final_status,
        trip.first_canceled_at_utc,
        stop.schedule_relationship,
        stop.is_reliable,
        stop.lost_tracking,
        stop.last_update_at_utc,
        stop.trip_id is not null as has_row,
        case when call.is_boarding
            then call.scheduled_departure_utc
            else call.scheduled_arrival_utc
        end as event_scheduled_utc,
        case when call.is_boarding
            then stop.final_predicted_departure_utc
            else stop.final_predicted_arrival_utc
        end as event_predicted_utc
    from scheduled_call as call
    left join fact_trip as trip using (service_date, trip_id)
    left join fact_trip_stop as stop using (
        service_date, trip_id, stop_sequence
    )
    qualify row_number() over (
        partition by call.service_date, call.trip_id, call.stop_sequence
        order by stop.stop_id = call.stop_id desc nulls last, stop.stop_id
    ) = 1
),
usable as (
    select
        joined.*,
        case
            when schedule_relationship = 'SCHEDULED'
             and abs(epoch(event_predicted_utc)
                     - epoch(event_scheduled_utc)) <= 6 * 3600
             and (final_status is distinct from 'CANCELED'
                  or event_predicted_utc < first_canceled_at_utc)
            then event_predicted_utc
        end as event_observed_utc
    from joined
)
select
    usable.* exclude (event_predicted_utc),
    case
        when schedule_relationship = 'SKIPPED' then 'skipped'
        when event_observed_utc is not null then 'observed'
        when final_status = 'CANCELED' then 'cancelled'
        when has_row then 'no_prediction'
        else 'absent'
    end as call_status,
    (epoch(event_observed_utc) - epoch(event_scheduled_utc))::integer
        as delay_s,
    event_observed_utc is not null and case
        when is_first_stop then
            not lost_tracking
            and last_update_at_utc
                >= event_observed_utc - interval 60 second
        else is_reliable
    end as is_judged
from usable;

create or replace view headway as
with boarding as (
    select call.*
    from call_observation as call
    join ordinary_route using (route_id)
    where call.is_boarding
),
scheduled as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        'scheduled' as basis,
        epoch(scheduled_departure_utc)
            - epoch(lag(scheduled_departure_utc) over sequence)
            as headway_s
    from boarding
    window sequence as (
        partition by service_date, stop_id, route_id, direction_id
        order by scheduled_departure_utc, trip_id
    )
),
observed as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        'observed' as basis,
        epoch(event_observed_utc)
            - epoch(lag(event_observed_utc) over sequence)
            as headway_s
    from boarding
    where call_status = 'observed'
    window sequence as (
        partition by service_date, stop_id, route_id, direction_id
        order by event_observed_utc, trip_id
    )
)
select * from scheduled where headway_s is not null
union all
select * from observed where headway_s is not null;
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

## 671c3a79c57e

Set `public`, query `mart_trip`, line 22: filter_drop, `drop FILTER`

The change, in the query as DuckDB prints it:

```text
AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) [-FILTER (WHERE "call".is_last_stop)-] {++} - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged))
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `call.is_last_stop`: not known to be NOT NULL as `call_observation.is_last_stop`

Original query:

```text
   1  with per_trip as (
   2      select
   3          call.service_date,
   4          call.trip_id,
   5          call.route_id,
   6          call.direction_id,
   7          call.is_timetabled,
   8          count(*) as n_calls,
   9          count(*) filter (call.call_status = 'observed') as n_observed,
  10          count(*) filter (call.is_judged) as n_judged,
  11          count(*) filter (call.call_status = 'skipped') as n_skipped,
  12          count(*) filter (
  13              call.call_status in ('no_prediction', 'absent')
  14          ) as n_unknown,
  15          min(call.stop_sequence) filter (call.is_judged)
  16              as first_judged_stop_sequence,
  17          max(call.stop_sequence) filter (call.is_judged)
  18              as last_judged_stop_sequence,
  19          max(call.stop_sequence) as last_stop_sequence,
  20          coalesce(bool_or(call.is_first_stop and call.is_judged), false)
  21              as judged_at_first_stop,
  22          max(call.arrival_s) filter (call.is_last_stop)
  23              - arg_max(call.arrival_s, call.stop_sequence)
  24                  filter (call.is_judged) as unjudged_tail_s,
  25          min(call.delay_s) filter (call.is_first_stop and call.is_judged)
  26              as first_stop_delay_s,
  27          min(call.scheduled_departure_utc) filter (call.is_first_stop)
  28              as scheduled_start_utc,
  29          min(call.departure_s // 3600) filter (call.is_first_stop)
  30              as start_service_hour
  31      from call_observation as call
  32      join ordinary_route using (route_id)
  33      group by all
  34  )
  35  select
  36      per_trip.*,
  37      case
  38          when trip.final_status = 'CANCELED' and per_trip.n_judged = 0
  39              then 'cancelled'
  40          when trip.final_status = 'CANCELED' then 'incomplete'
  41          when per_trip.judged_at_first_stop
  42           and per_trip.unjudged_tail_s > 600 then 'incomplete'
  43          when per_trip.n_judged > 0 then 'ran'
  44          else 'unknown'
  45      end as status,
  46      trip.trip_id is not null as reported,
  47      trip.final_status,
  48      coalesce(trip.canceled_polls, 0) > 0 as ever_canceled,
  49      trip.canceled_polls,
  50      trip.first_canceled_at_utc,
  51      trip.had_vehicle
  52  from per_trip
  53  left join fact_trip as trip using (service_date, trip_id)
```

Mutant, as DuckDB prints it:

```sql
WITH per_trip AS (SELECT "call".service_date, "call".trip_id, "call".route_id, "call".direction_id, "call".is_timetabled, count_star() AS n_calls, count_star() FILTER (WHERE ("call".call_status = 'observed')) AS n_observed, count_star() FILTER (WHERE "call".is_judged) AS n_judged, count_star() FILTER (WHERE ("call".call_status = 'skipped')) AS n_skipped, count_star() FILTER (WHERE ("call".call_status IN ('no_prediction', 'absent'))) AS n_unknown, min("call".stop_sequence) FILTER (WHERE "call".is_judged) AS first_judged_stop_sequence, max("call".stop_sequence) FILTER (WHERE "call".is_judged) AS last_judged_stop_sequence, max("call".stop_sequence) AS last_stop_sequence, COALESCE(bool_or(("call".is_first_stop AND "call".is_judged)), false) AS judged_at_first_stop, (max("call".arrival_s) - arg_max("call".arrival_s, "call".stop_sequence) FILTER (WHERE "call".is_judged)) AS unjudged_tail_s, min("call".delay_s) FILTER (WHERE ("call".is_first_stop AND "call".is_judged)) AS first_stop_delay_s, min("call".scheduled_departure_utc) FILTER (WHERE "call".is_first_stop) AS scheduled_start_utc, min(("call".departure_s // 3600)) FILTER (WHERE "call".is_first_stop) AS start_service_hour
FROM (call_observation AS "call"
INNER JOIN ordinary_route USING (route_id))
GROUP BY ALL) SELECT per_trip.*, CASE  WHEN (((trip.final_status = 'CANCELED') AND (per_trip.n_judged = 0))) THEN ('cancelled') WHEN ((trip.final_status = 'CANCELED')) THEN ('incomplete') WHEN ((per_trip.judged_at_first_stop AND (per_trip.unjudged_tail_s > 600))) THEN ('incomplete') WHEN ((per_trip.n_judged > 0)) THEN ('ran') ELSE 'unknown' END AS status, (trip.trip_id IS NOT NULL) AS reported, trip.final_status, (COALESCE(trip.canceled_polls, 0) > 0) AS ever_canceled, trip.canceled_polls, trip.first_canceled_at_utc, trip.had_vehicle
FROM (per_trip
LEFT JOIN fact_trip AS trip USING (service_date, trip_id))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE fact_trip_stop (service_date DATE, trip_id VARCHAR, stop_sequence INTEGER, final_predicted_arrival_utc TIMESTAMP WITH TIME ZONE, final_predicted_departure_utc TIMESTAMP WITH TIME ZONE, schedule_relationship VARCHAR, lost_tracking BOOLEAN, is_reliable BOOLEAN, stop_id VARCHAR, last_update_at_utc TIMESTAMP WITH TIME ZONE);
-- '2026-09-22', 'k1', 1, '2026-09-21 21:59:01+00:00', '2026-09-21 21:59:01+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 21:58:51+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:16:00+00:00', '2026-09-21 22:16:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:15:50+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:30:00+00:00', '2026-09-21 22:30:00+00:00', 'SCHEDULED', false, true, 's9', '2026-09-21 22:29:50+00:00'
-- '2026-09-22', 'k1', 3, '2026-09-21 22:18:00+00:00', '2026-09-21 22:18:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 22:17:50+00:00'
-- '2026-09-22', 'k3', 1, '2026-09-21 22:18:59+00:00', '2026-09-21 22:18:59+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:18:49+00:00'
-- '2026-09-22', 'k3', 2, '2026-09-21 22:35:59+00:00', '2026-09-21 22:35:59+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:35:49+00:00'
-- '2026-09-22', 'k3', 3, '2026-09-21 22:40:30+00:00', '2026-09-21 22:40:30+00:00', 'SCHEDULED', false, true, 's8', '2026-09-21 22:40:20+00:00'
-- '2026-09-22', 'k5', 1, NULL, '2026-09-21 22:40:00+00:00', 'SCHEDULED', false, false, 's1', '2026-09-21 22:39:50+00:00'
-- '2026-09-22', 'ko', 1, '2026-09-21 22:41:00+00:00', '2026-09-21 22:41:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:40:50+00:00'
-- '2026-09-22', 'ko', 2, NULL, NULL, 'SKIPPED', false, false, 's2', NULL
-- '2026-09-22', 'ko', 3, '2026-09-21 23:05:00+00:00', '2026-09-21 23:05:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 23:04:50+00:00'
-- '2026-09-22', 'kd', 1, '2026-09-22 22:50:00+00:00', '2026-09-22 22:50:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 22:49:50+00:00'
-- '2026-09-22', 'kn', 1, '2026-09-22 15:10:00+00:00', '2026-09-22 15:10:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 15:09:50+00:00'
-- '2026-09-22', 'kn', 2, '2026-09-22 15:20:00+00:00', '2026-09-22 15:20:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-22 15:19:50+00:00'
-- '2026-09-22', 'kn', 3, '2026-09-22 15:45:00+00:00', '2026-09-22 15:45:00+00:00', 'SCHEDULED', true, false, 's3', '2026-09-22 15:44:50+00:00'
-- '2026-09-20', 'a2', 1, '2026-09-20 00:30:00+00:00', '2026-09-20 00:30:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-20 00:29:50+00:00'
-- '2026-09-20', 'a2', 2, '2026-09-20 00:40:00+00:00', '2026-09-20 00:40:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-20 00:39:50+00:00'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;

create or replace view call_observation as
with joined as (
    select
        call.*,
        trip.final_status,
        trip.first_canceled_at_utc,
        stop.schedule_relationship,
        stop.is_reliable,
        stop.lost_tracking,
        stop.last_update_at_utc,
        stop.trip_id is not null as has_row,
        case when call.is_boarding
            then call.scheduled_departure_utc
            else call.scheduled_arrival_utc
        end as event_scheduled_utc,
        case when call.is_boarding
            then stop.final_predicted_departure_utc
            else stop.final_predicted_arrival_utc
        end as event_predicted_utc
    from scheduled_call as call
    left join fact_trip as trip using (service_date, trip_id)
    left join fact_trip_stop as stop using (
        service_date, trip_id, stop_sequence
    )
    qualify row_number() over (
        partition by call.service_date, call.trip_id, call.stop_sequence
        order by stop.stop_id = call.stop_id desc nulls last, stop.stop_id
    ) = 1
),
usable as (
    select
        joined.*,
        case
            when schedule_relationship = 'SCHEDULED'
             and abs(epoch(event_predicted_utc)
                     - epoch(event_scheduled_utc)) <= 6 * 3600
             and (final_status is distinct from 'CANCELED'
                  or event_predicted_utc < first_canceled_at_utc)
            then event_predicted_utc
        end as event_observed_utc
    from joined
)
select
    usable.* exclude (event_predicted_utc),
    case
        when schedule_relationship = 'SKIPPED' then 'skipped'
        when event_observed_utc is not null then 'observed'
        when final_status = 'CANCELED' then 'cancelled'
        when has_row then 'no_prediction'
        else 'absent'
    end as call_status,
    (epoch(event_observed_utc) - epoch(event_scheduled_utc))::integer
        as delay_s,
    event_observed_utc is not null and case
        when is_first_stop then
            not lost_tracking
            and last_update_at_utc
                >= event_observed_utc - interval 60 second
        else is_reliable
    end as is_judged
from usable;
```

Test `test_mart_trip_classifies_every_trip`:

```text
def test_mart_trip_classifies_every_trip(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Reinstated runs, partial runs and lost tracking each land once."""
    rows = rows_of(
        con, f'select trip_id, status from mart_trip where {TUESDAY}',
    )
    assert {row[0]: row[1] for row in rows} == {
        'k1': 'ran', 'k2': 'cancelled', 'k3': 'ran', 'k4': 'unknown',
        'k5': 'incomplete', 'kd': 'unknown', 'kn': 'incomplete',
        'ko': 'ran',
    }
```

Test `test_mart_trip_measures_the_unjudged_tail`:

```text
def test_mart_trip_measures_the_unjudged_tail(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled seconds from the last judged call to the last stop."""
    assert rows_of(
        con, 'select trip_id, unjudged_tail_s from mart_trip '
        f"where {TUESDAY} and trip_id in ('k1', 'kn') order by 1",
    ) == [('k1', 0), ('kn', 1500)]
```

Test `test_mart_trip_keeps_the_cancellation_evidence`:

```text
def test_mart_trip_keeps_the_cancellation_evidence(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reinstated trip keeps ever_canceled; a missing one is unreported."""
    assert rows_of(
        con, 'select trip_id, ever_canceled, reported, first_stop_delay_s '
        f"from mart_trip where {TUESDAY} and trip_id in ('k1', 'k3', 'k4') "
        'order by 1',
    ) == [('k1', False, True, -59), ('k3', True, True, -61),
          ('k4', False, False, None)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_connect_builds_the_marts`:

```text
def test_connect_builds_the_marts(con: duckdb.DuckDBPyConnection) -> None:
    """The trip mart over files matches the one over tables."""
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

Test `test_main_writes_a_database_other_clients_can_open`:

```text
def test_main_writes_a_database_other_clients_can_open(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The file keeps the views, so a later connection sees the marts."""
    root = tmp_path_factory.mktemp('pull')
    export_world(root=root)
    database = root / 'marts.duckdb'
    database.write_bytes(b'stale')
    assert main(argv=[str(root), str(database)]) == 0
    con = duckdb.connect(str(database), read_only=True)
    con.execute('LOAD icu')
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

## 4692049b4fe6

Set `public`, query `ordinary_route`, line 7: null_as_value, `= -> IS NOT DISTINCT FROM`

The change, in the query as DuckDB prints it:

```text
route_short_name, route_long_name FROM dim_route WHERE ((route_type [-=-] {+IS NOT DISTINCT FROM+} '700') AND (NOT (agency_id IN ('7083',
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `route_type`: not known to be NOT NULL as `dim_route.route_type`

Original query:

```text
   1  select
   2      route_id,
   3      agency_id,
   4      route_short_name,
   5      route_long_name
   6  from dim_route
   7  where route_type = '700'
   8    and agency_id not in ('7083', '7084')
```

Mutant, as DuckDB prints it:

```sql
SELECT route_id, agency_id, route_short_name, route_long_name
FROM dim_route
WHERE ((route_type IS NOT DISTINCT
FROM '700') AND (NOT (agency_id IN ('7083', '7084'))))
```

Tables:

```sql
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
-- no column is declared NOT NULL

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;
```

Test `test_ordinary_route_drops_school_and_rail_replacement`:

```text
def test_ordinary_route_drops_school_and_rail_replacement(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Type 700 only, less agencies 7083 and 7084; withdrawn routes stay."""
    assert rows_of(
        con, 'select route_id from ordinary_route order by 1',
    ) == [('r_bus',), ('r_named',), ('r_old',)]
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_trip_classifies_every_trip`:

```text
def test_mart_trip_classifies_every_trip(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Reinstated runs, partial runs and lost tracking each land once."""
    rows = rows_of(
        con, f'select trip_id, status from mart_trip where {TUESDAY}',
    )
    assert {row[0]: row[1] for row in rows} == {
        'k1': 'ran', 'k2': 'cancelled', 'k3': 'ran', 'k4': 'unknown',
        'k5': 'incomplete', 'kd': 'unknown', 'kn': 'incomplete',
        'ko': 'ran',
    }
```

Test `test_mart_trip_measures_the_unjudged_tail`:

```text
def test_mart_trip_measures_the_unjudged_tail(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled seconds from the last judged call to the last stop."""
    assert rows_of(
        con, 'select trip_id, unjudged_tail_s from mart_trip '
        f"where {TUESDAY} and trip_id in ('k1', 'kn') order by 1",
    ) == [('k1', 0), ('kn', 1500)]
```

Test `test_mart_trip_keeps_the_cancellation_evidence`:

```text
def test_mart_trip_keeps_the_cancellation_evidence(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reinstated trip keeps ever_canceled; a missing one is unreported."""
    assert rows_of(
        con, 'select trip_id, ever_canceled, reported, first_stop_delay_s '
        f"from mart_trip where {TUESDAY} and trip_id in ('k1', 'k3', 'k4') "
        'order by 1',
    ) == [('k1', False, True, -59), ('k3', True, True, -61),
          ('k4', False, False, None)]
```

Test `test_stop_frequency_combines_routes`:

```text
def test_stop_frequency_combines_routes(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven departures from s1 in the 08:00 hour."""
    assert rows_of(
        con, 'select n_departures, n_routes from stop_frequency '
        f"where {TUESDAY} and stop_id = 's1' and service_hour = 8",
    ) == [(7, 1)]
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_coverage_reports_no_service_as_zero`:

```text
def test_coverage_reports_no_service_as_zero(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """An SA2 with a stop but no bus reads zero, not missing."""
    assert rows_of(
        con, 'select sa2_code, n_days, n_calls, calls_per_day '
        "from coverage where period = 'am_peak' "
        "and day_type = 'term_weekday' order by 1",
    ) == [('A1', 3, 14, 14 / 3), ('B2', 3, 0, 0.0), ('C3', 3, 0, 0.0)]
```

Test `test_connect_builds_the_marts`:

```text
def test_connect_builds_the_marts(con: duckdb.DuckDBPyConnection) -> None:
    """The trip mart over files matches the one over tables."""
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

Test `test_main_writes_a_database_other_clients_can_open`:

```text
def test_main_writes_a_database_other_clients_can_open(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The file keeps the views, so a later connection sees the marts."""
    root = tmp_path_factory.mktemp('pull')
    export_world(root=root)
    database = root / 'marts.duckdb'
    database.write_bytes(b'stale')
    assert main(argv=[str(root), str(database)]) == 0
    con = duckdb.connect(str(database), read_only=True)
    con.execute('LOAD icu')
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

## 0f2980a6862d

Set `public`, query `period`, line 5: between, `BETWEEN excludes its lower bound`

The change, in the query as DuckDB prints it:

```text
6 AND 8)) THEN ('am_peak') WHEN [-(("hour" BETWEEN 9 AND 14))-] {+((("hour" > 9) AND ("hour" <= 14)))+} THEN ('inter_peak') WHEN (("hour" BETWEEN 15
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `hour`: computed, not known

Original query:

```text
   1  select
   2      hour::integer as service_hour,
   3      case
   4          when hour between 6 and 8 then 'am_peak'
   5          when hour between 9 and 14 then 'inter_peak'
   6          when hour between 15 and 17 then 'pm_peak'
   7          when hour between 18 and 21 then 'evening'
   8          else 'night'
   9      end as period
  10  from generate_series(0, 47) as hours(hour)
```

Mutant, as DuckDB prints it:

```sql
SELECT CAST("hour" AS INTEGER) AS service_hour, CASE  WHEN (("hour" BETWEEN 6 AND 8)) THEN ('am_peak') WHEN ((("hour" > 9) AND ("hour" <= 14))) THEN ('inter_peak') WHEN (("hour" BETWEEN 15 AND 17)) THEN ('pm_peak') WHEN (("hour" BETWEEN 18 AND 21)) THEN ('evening') ELSE 'night' END AS period
FROM generate_series(0, 47) AS "hours"("hour")
```

Tables:

```sql
-- no column is declared NOT NULL
```

Test `test_period_labels_hours_past_midnight_as_night`:

```text
def test_period_labels_hours_past_midnight_as_night(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Hour 25 is night on the previous day's timetable."""
    assert rows_of(
        con, 'select service_hour, period from period '
        'where service_hour in (5, 8, 14, 17, 21, 25) order by 1',
    ) == [
        (5, 'night'), (8, 'am_peak'), (14, 'inter_peak'),
        (17, 'pm_peak'), (21, 'evening'), (25, 'night'),
    ]
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_coverage_reports_no_service_as_zero`:

```text
def test_coverage_reports_no_service_as_zero(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """An SA2 with a stop but no bus reads zero, not missing."""
    assert rows_of(
        con, 'select sa2_code, n_days, n_calls, calls_per_day '
        "from coverage where period = 'am_peak' "
        "and day_type = 'term_weekday' order by 1",
    ) == [('A1', 3, 14, 14 / 3), ('B2', 3, 0, 0.0), ('C3', 3, 0, 0.0)]
```

## 3d8ebfd34022

Set `public`, query `route_clockface`, line 33: arithmetic, `- -> +`

The change, in the query as DuckDB prints it:

```text
(SELECT first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period, ((((first_stop.departure_minute [---] {+++} first_value(first_stop.departure_minute) OVER (PARTITION BY first_stop.service_date, first_stop.route_id,
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `first_stop.departure_minute`: computed, not known
- `first_stop.service_date`: not known to be NOT NULL as `scheduled_call.service_date`
- `first_stop.route_id`: not known to be NOT NULL as `scheduled_call.route_id`
- `first_stop.direction_id`: not known to be NOT NULL as `scheduled_call.direction_id`
- `first_stop.period`: not known to be NOT NULL as `period.period`
- `first_stop.departure_s`: not known to be NOT NULL as `scheduled_call.departure_s`

Original query:

```text
   1  with first_stop as (
   2      select
   3          call.service_date,
   4          call.route_id,
   5          call.direction_id,
   6          period.period,
   7          call.departure_s,
   8          call.departure_s // 60 as departure_minute,
   9          call.departure_s - lag(call.departure_s) over (
  10              partition by call.service_date, call.route_id,
  11                  call.direction_id, period.period
  12              order by call.departure_s
  13          ) as headway_s
  14      from scheduled_call as call
  15      join ordinary_route using (route_id)
  16      join period on period.service_hour = call.departure_s // 3600
  17      where call.is_first_stop
  18  ),
  19  cycle as (
  20      select
  21          service_date, route_id, direction_id, period,
  22          count(*) as n_departures,
  23          round(median(headway_s) / 60)::integer as headway_min
  24      from first_stop
  25      group by all
  26  ),
  27  drift as (
  28      select
  29          first_stop.service_date, first_stop.route_id,
  30          first_stop.direction_id, first_stop.period,
  31          (
  32              (
  33                  first_stop.departure_minute - first_value(
  34                      first_stop.departure_minute
  35                  ) over (
  36                      partition by first_stop.service_date,
  37                          first_stop.route_id, first_stop.direction_id,
  38                          first_stop.period
  39                      order by first_stop.departure_s
  40                  )
  41              ) % cycle.headway_min + cycle.headway_min
  42          ) % cycle.headway_min as offset_min,
  43          cycle.headway_min
  44      from first_stop
  45      join cycle using (service_date, route_id, direction_id, period)
  46      where cycle.headway_min in (15, 20, 30, 60)
  47  ),
  48  worst as (
  49      select
  50          service_date, route_id, direction_id, period,
  51          max(least(offset_min, headway_min - offset_min)) as max_drift_min
  52      from drift
  53      group by all
  54  )
  55  select
  56      cycle.*,
  57      coalesce(
  58          cycle.headway_min in (15, 20, 30, 60)
  59          and cycle.n_departures >= 2
  60          and worst.max_drift_min <= 1,
  61          false
  62      ) as is_clockface
  63  from cycle
  64  left join worst using (service_date, route_id, direction_id, period)
```

Mutant, as DuckDB prints it:

```sql
WITH first_stop AS (SELECT "call".service_date, "call".route_id, "call".direction_id, period.period, "call".departure_s, ("call".departure_s // 60) AS departure_minute, ("call".departure_s - lag("call".departure_s) OVER (PARTITION BY "call".service_date, "call".route_id, "call".direction_id, period.period
ORDER BY "call".departure_s)) AS headway_s
FROM ((scheduled_call AS "call"
INNER JOIN ordinary_route USING (route_id))
INNER JOIN period ON ((period.service_hour = ("call".departure_s // 3600))))
WHERE "call".is_first_stop), "cycle" AS (SELECT service_date, route_id, direction_id, period, count_star() AS n_departures, CAST(round((median(headway_s) / 60)) AS INTEGER) AS headway_min
FROM first_stop
GROUP BY ALL), drift AS (SELECT first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period, ((((first_stop.departure_minute + first_value(first_stop.departure_minute) OVER (PARTITION BY first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period
ORDER BY first_stop.departure_s)) % "cycle".headway_min) + "cycle".headway_min) % "cycle".headway_min) AS offset_min, "cycle".headway_min
FROM (first_stop
INNER JOIN "cycle" USING (service_date, route_id, direction_id, period))
WHERE ("cycle".headway_min IN (15, 20, 30, 60))), worst AS (SELECT service_date, route_id, direction_id, period, max(least(offset_min, (headway_min - offset_min))) AS max_drift_min
FROM drift
GROUP BY ALL) SELECT "cycle".*, COALESCE((("cycle".headway_min IN (15, 20, 30, 60)) AND ("cycle".n_departures >= 2) AND (worst.max_drift_min <= 1)), false) AS is_clockface
FROM ("cycle"
LEFT JOIN worst USING (service_date, route_id, direction_id, period))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view period as
select
    hour::integer as service_hour,
    case
        when hour between 6 and 8 then 'am_peak'
        when hour between 9 and 14 then 'inter_peak'
        when hour between 15 and 17 then 'pm_peak'
        when hour between 18 and 21 then 'evening'
        else 'night'
    end as period
from generate_series(0, 47) as hours(hour);

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

## 2008dfc3e843

Set `public`, query `route_clockface`, line 57: coalesce_drop, `COALESCE(x, ...) -> x`

The change, in the query as DuckDB prints it:

```text
drift GROUP BY ALL) SELECT "cycle".*, [-COALESCE((("cycle".headway_min IN (15, 20, 30, 60)) AND ("cycle".n_departures >= 2) AND (worst.max_drift_min <= 1)), false)-] {+(("cycle".headway_min IN (15, 20, 30, 60)) AND ("cycle".n_departures >= 2) AND (worst.max_drift_min <= 1))+} AS is_clockface FROM ("cycle" LEFT JOIN
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `cycle.headway_min`: computed, not known
- `cycle.n_departures`: computed, not known
- `worst.max_drift_min`: computed, not known

Original query:

```text
   1  with first_stop as (
   2      select
   3          call.service_date,
   4          call.route_id,
   5          call.direction_id,
   6          period.period,
   7          call.departure_s,
   8          call.departure_s // 60 as departure_minute,
   9          call.departure_s - lag(call.departure_s) over (
  10              partition by call.service_date, call.route_id,
  11                  call.direction_id, period.period
  12              order by call.departure_s
  13          ) as headway_s
  14      from scheduled_call as call
  15      join ordinary_route using (route_id)
  16      join period on period.service_hour = call.departure_s // 3600
  17      where call.is_first_stop
  18  ),
  19  cycle as (
  20      select
  21          service_date, route_id, direction_id, period,
  22          count(*) as n_departures,
  23          round(median(headway_s) / 60)::integer as headway_min
  24      from first_stop
  25      group by all
  26  ),
  27  drift as (
  28      select
  29          first_stop.service_date, first_stop.route_id,
  30          first_stop.direction_id, first_stop.period,
  31          (
  32              (
  33                  first_stop.departure_minute - first_value(
  34                      first_stop.departure_minute
  35                  ) over (
  36                      partition by first_stop.service_date,
  37                          first_stop.route_id, first_stop.direction_id,
  38                          first_stop.period
  39                      order by first_stop.departure_s
  40                  )
  41              ) % cycle.headway_min + cycle.headway_min
  42          ) % cycle.headway_min as offset_min,
  43          cycle.headway_min
  44      from first_stop
  45      join cycle using (service_date, route_id, direction_id, period)
  46      where cycle.headway_min in (15, 20, 30, 60)
  47  ),
  48  worst as (
  49      select
  50          service_date, route_id, direction_id, period,
  51          max(least(offset_min, headway_min - offset_min)) as max_drift_min
  52      from drift
  53      group by all
  54  )
  55  select
  56      cycle.*,
  57      coalesce(
  58          cycle.headway_min in (15, 20, 30, 60)
  59          and cycle.n_departures >= 2
  60          and worst.max_drift_min <= 1,
  61          false
  62      ) as is_clockface
  63  from cycle
  64  left join worst using (service_date, route_id, direction_id, period)
```

Mutant, as DuckDB prints it:

```sql
WITH first_stop AS (SELECT "call".service_date, "call".route_id, "call".direction_id, period.period, "call".departure_s, ("call".departure_s // 60) AS departure_minute, ("call".departure_s - lag("call".departure_s) OVER (PARTITION BY "call".service_date, "call".route_id, "call".direction_id, period.period
ORDER BY "call".departure_s)) AS headway_s
FROM ((scheduled_call AS "call"
INNER JOIN ordinary_route USING (route_id))
INNER JOIN period ON ((period.service_hour = ("call".departure_s // 3600))))
WHERE "call".is_first_stop), "cycle" AS (SELECT service_date, route_id, direction_id, period, count_star() AS n_departures, CAST(round((median(headway_s) / 60)) AS INTEGER) AS headway_min
FROM first_stop
GROUP BY ALL), drift AS (SELECT first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period, ((((first_stop.departure_minute - first_value(first_stop.departure_minute) OVER (PARTITION BY first_stop.service_date, first_stop.route_id, first_stop.direction_id, first_stop.period
ORDER BY first_stop.departure_s)) % "cycle".headway_min) + "cycle".headway_min) % "cycle".headway_min) AS offset_min, "cycle".headway_min
FROM (first_stop
INNER JOIN "cycle" USING (service_date, route_id, direction_id, period))
WHERE ("cycle".headway_min IN (15, 20, 30, 60))), worst AS (SELECT service_date, route_id, direction_id, period, max(least(offset_min, (headway_min - offset_min))) AS max_drift_min
FROM drift
GROUP BY ALL) SELECT "cycle".*, (("cycle".headway_min IN (15, 20, 30, 60)) AND ("cycle".n_departures >= 2) AND (worst.max_drift_min <= 1)) AS is_clockface
FROM ("cycle"
LEFT JOIN worst USING (service_date, route_id, direction_id, period))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view period as
select
    hour::integer as service_hour,
    case
        when hour between 6 and 8 then 'am_peak'
        when hour between 9 and 14 then 'inter_peak'
        when hour between 15 and 17 then 'pm_peak'
        when hour between 18 and 21 then 'evening'
        else 'night'
    end as period
from generate_series(0, 47) as hours(hour);

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

## ad1986a4b94b

Set `public`, query `route_context`, line 100: filter_drop, `drop FILTER`

The change, in the query as DuckDB prints it:

```text
(summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) [-FILTER (WHERE (summary.measure = 'walk_population_800m'))-] {++} AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `summary.measure`: computed, not known

Original query:

```text
   1  with calls as (
   2      select route_id, direction_id, stop_id, count(*) as n_calls
   3      from scheduled_call
   4      join ordinary_route using (route_id)
   5      group by all
   6  ),
   7  stops as (
   8      select
   9          calls.*,
  10          geography.irsd_score,
  11          geography.irsd_state_decile,
  12          catchment.walk_population_800m,
  13          geography.distance_to_nearest_centre_m
  14      from calls
  15      left join stop_geography as geography using (stop_id)
  16      left join stop_catchment as catchment using (stop_id)
  17  ),
  18  long as (
  19      unpivot (
  20          select
  21              route_id, direction_id, n_calls,
  22              irsd_score::double as irsd_score,
  23              walk_population_800m::double as walk_population_800m,
  24              distance_to_nearest_centre_m::double
  25                  as distance_to_nearest_centre_m
  26          from stops
  27      )
  28      on irsd_score, walk_population_800m, distance_to_nearest_centre_m
  29      into name measure value value
  30  ),
  31  cumulative as (
  32      select
  33          long.*,
  34          sum(n_calls) over (
  35              partition by route_id, direction_id, measure
  36              order by value
  37              rows between unbounded preceding and current row
  38          ) as weight_below,
  39          sum(n_calls) over (
  40              partition by route_id, direction_id, measure
  41          ) as weight_total
  42      from long
  43  ),
  44  summary as (
  45      select
  46          route_id,
  47          direction_id,
  48          measure,
  49          sum(value * n_calls) / sum(n_calls) as mean,
  50          min(value) filter (weight_below >= 0.25 * weight_total) as q25,
  51          min(value) filter (weight_below >= 0.5 * weight_total) as median,
  52          min(value) filter (weight_below >= 0.75 * weight_total) as q75
  53      from cumulative
  54      group by all
  55  ),
  56  profile as (
  57      select
  58          route_id,
  59          direction_id,
  60          count(*) as n_stops,
  61          sum(n_calls) as n_calls,
  62          coalesce(sum(n_calls) filter (irsd_score is null), 0)
  63              as n_calls_null_seifa,
  64          min(irsd_state_decile) as irsd_state_decile_min,
  65          max(irsd_state_decile) as irsd_state_decile_max,
  66          sum(n_calls) filter (irsd_state_decile in (1, 2))
  67              / sum(n_calls) filter (irsd_state_decile is not null)
  68              as irsd_quintile_1_call_share,
  69          sum(n_calls) filter (irsd_state_decile in (3, 4))
  70              / sum(n_calls) filter (irsd_state_decile is not null)
  71              as irsd_quintile_2_call_share,
  72          sum(n_calls) filter (irsd_state_decile in (5, 6))
  73              / sum(n_calls) filter (irsd_state_decile is not null)
  74              as irsd_quintile_3_call_share,
  75          sum(n_calls) filter (irsd_state_decile in (7, 8))
  76              / sum(n_calls) filter (irsd_state_decile is not null)
  77              as irsd_quintile_4_call_share,
  78          sum(n_calls) filter (irsd_state_decile in (9, 10))
  79              / sum(n_calls) filter (irsd_state_decile is not null)
  80              as irsd_quintile_5_call_share
  81      from stops
  82      group by all
  83  )
  84  select
  85      profile.*,
  86      max(summary.mean) filter (summary.measure = 'irsd_score')
  87          as irsd_score_call_weighted_mean,
  88      max(summary.median) filter (summary.measure = 'irsd_score')
  89          as irsd_score_call_weighted_median,
  90      max(summary.q25) filter (summary.measure = 'irsd_score')
  91          as irsd_score_call_weighted_q25,
  92      max(summary.q75) filter (summary.measure = 'irsd_score')
  93          as irsd_score_call_weighted_q75,
  94      max(summary.mean) filter (summary.measure = 'walk_population_800m')
  95          as walk_population_800m_call_weighted_mean,
  96      max(summary.median) filter (summary.measure = 'walk_population_800m')
  97          as walk_population_800m_call_weighted_median,
  98      max(summary.q25) filter (summary.measure = 'walk_population_800m')
  99          as walk_population_800m_call_weighted_q25,
 100      max(summary.q75) filter (summary.measure = 'walk_population_800m')
 101          as walk_population_800m_call_weighted_q75,
 102      max(summary.mean)
 103          filter (summary.measure = 'distance_to_nearest_centre_m')
 104          as distance_to_nearest_centre_m_call_weighted_mean,
 105      max(summary.median)
 106          filter (summary.measure = 'distance_to_nearest_centre_m')
 107          as distance_to_nearest_centre_m_call_weighted_median,
 108      max(summary.q25)
 109          filter (summary.measure = 'distance_to_nearest_centre_m')
 110          as distance_to_nearest_centre_m_call_weighted_q25,
 111      max(summary.q75)
 112          filter (summary.measure = 'distance_to_nearest_centre_m')
 113          as distance_to_nearest_centre_m_call_weighted_q75
 114  from profile
 115  left join summary using (route_id, direction_id)
 116  group by all
```

Mutant, as DuckDB prints it:

```sql
WITH calls AS (SELECT route_id, direction_id, stop_id, count_star() AS n_calls
FROM (scheduled_call
INNER JOIN ordinary_route USING (route_id))
GROUP BY ALL), stops AS (SELECT calls.*, geography.irsd_score, geography.irsd_state_decile, catchment.walk_population_800m, geography.distance_to_nearest_centre_m
FROM ((calls
LEFT JOIN stop_geography AS geography USING (stop_id))
LEFT JOIN stop_catchment AS catchment USING (stop_id))), long AS (SELECT *
FROM (SELECT route_id, direction_id, n_calls, CAST(irsd_score AS double) AS irsd_score, CAST(walk_population_800m AS double) AS walk_population_800m, CAST(distance_to_nearest_centre_m AS double) AS distance_to_nearest_centre_m
FROM stops) UNPIVOT ("value" FOR measure IN (irsd_score, walk_population_800m, distance_to_nearest_centre_m))), cumulative AS (SELECT long.*, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure
ORDER BY "value" ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS weight_below, sum(n_calls) OVER (PARTITION BY route_id, direction_id, measure) AS weight_total
FROM long), summary AS (SELECT route_id, direction_id, measure, (sum(("value" * n_calls)) / sum(n_calls)) AS mean, min("value") FILTER (WHERE (weight_below >= (0.25 * weight_total))) AS q25, min("value") FILTER (WHERE (weight_below >= (0.5 * weight_total))) AS median, min("value") FILTER (WHERE (weight_below >= (0.75 * weight_total))) AS q75
FROM cumulative
GROUP BY ALL), profile AS (SELECT route_id, direction_id, count_star() AS n_stops, sum(n_calls) AS n_calls, COALESCE(sum(n_calls) FILTER (WHERE (irsd_score IS NULL)), 0) AS n_calls_null_seifa, min(irsd_state_decile) AS irsd_state_decile_min, max(irsd_state_decile) AS irsd_state_decile_max, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (1, 2))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_1_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (3, 4))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_2_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (5, 6))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_3_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (7, 8))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_4_call_share, (sum(n_calls) FILTER (WHERE (irsd_state_decile IN (9, 10))) / sum(n_calls) FILTER (WHERE (irsd_state_decile IS NOT NULL))) AS irsd_quintile_5_call_share
FROM stops
GROUP BY ALL) SELECT profile.*, max(summary.mean) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'irsd_score')) AS irsd_score_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'walk_population_800m')) AS walk_population_800m_call_weighted_q25, max(summary.q75) AS walk_population_800m_call_weighted_q75, max(summary.mean) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_mean, max(summary.median) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_median, max(summary.q25) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q25, max(summary.q75) FILTER (WHERE (summary.measure = 'distance_to_nearest_centre_m')) AS distance_to_nearest_centre_m_call_weighted_q75
FROM (profile
LEFT JOIN summary USING (route_id, direction_id))
GROUP BY ALL
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE stop_geography_all (stop_id VARCHAR, stop_lat DOUBLE, stop_lon DOUBLE, sa2_code VARCHAR, sa2_name VARCHAR, gccsa_name VARCHAR, irsd_score DOUBLE, irsd_state_decile SMALLINT, distance_to_nearest_centre_m DOUBLE, vintage DATE);
-- 's1', -33.87, 151.2, 'A1', 'Alpha', 'Greater Sydney', 900.0, 2, 1000.0, '2026-01-01'
-- 's1', -33.87, 151.2, 'A1', 'Alpha', 'Greater Sydney', 900.0, 2, 1000.0, '2026-09-22'
-- 's2', -33.9, 151.1, 'A1', 'Alpha', 'Greater Sydney', 1000.0, 5, 2000.0, '2026-09-22'
-- 's3', -33.8, 151.0, 'B2', 'Beta', 'Greater Sydney', NULL, NULL, 3000.0, '2026-09-22'
-- 's9', -33.7, 150.9, 'C3', 'Gamma', 'Greater Sydney', 1100.0, 8, 9000.0, '2026-09-22'
CREATE TABLE stop_meshblock_all (stop_id VARCHAR, mesh_block_code VARCHAR, straight_line_distance_m DOUBLE, network_distance_m DOUBLE, routing_status VARCHAR, person_count INTEGER, vintage DATE);
-- 's1', '10001', 100.0, 300.0, 'routed', 50, '2026-01-01'
-- 's1', '10001', 100.0, 300.0, 'routed', 50, '2026-09-22'
-- 's1', '10002', 500.0, 700.0, 'routed', 20, '2026-09-22'
-- 's1', '10003', 700.0, NULL, 'unroutable', 10, '2026-09-22'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;

create or replace view stop_geography as
select *
from stop_geography_all
where vintage = (select max(vintage) from stop_geography_all);

create or replace view stop_meshblock as
select *
from stop_meshblock_all
where vintage = (select max(vintage) from stop_meshblock_all);

create or replace view stop_catchment as
select
    stop_id,
    coalesce(sum(person_count) filter (
        routing_status = 'routed' and network_distance_m <= 400
    ), 0) as walk_population_400m,
    coalesce(sum(person_count) filter (
        routing_status = 'routed' and network_distance_m <= 800
    ), 0) as walk_population_800m,
    coalesce(sum(person_count) filter (
        straight_line_distance_m <= 800
    ), 0) as straight_population_800m,
    count(*) filter (
        straight_line_distance_m <= 800
        and person_count > 0
        and routing_status is distinct from 'routed'
    ) as n_unrouted_meshblocks_800m
from stop_meshblock
group by stop_id;
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

## 640e423a8dde

Set `public`, query `route_league`, line 67: join_type, `INNER JOIN -> FULL JOIN`

The change, in the query as DuckDB prints it:

```text
JOIN trips USING (route_id, direction_id, period)) [-INNER-] {+FULL+} JOIN ordinary_route AS route USING (route_id))
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- none

Original query:

```text
   1  with days as (
   2      select service_date
   3      from service_day
   4      where day_type = 'term_weekday'
   5  ),
   6  cells as (
   7      select
   8          mart.route_id,
   9          mart.direction_id,
  10          period.period,
  11          count(distinct mart.service_date) as n_days,
  12          sum(mart.n_scheduled_calls) as n_scheduled_calls,
  13          sum(mart.n_judged) as n_judged,
  14          sum(mart.n_on_time) as n_on_time,
  15          sum(mart.n_no_prediction + mart.n_absent) as n_unknown_calls,
  16          sum(mart.scheduled_headway_n) as scheduled_headway_n,
  17          sum(mart.scheduled_headway_sum_s) as scheduled_headway_sum_s,
  18          sum(mart.scheduled_headway_sq_s) as scheduled_headway_sq_s,
  19          sum(mart.observed_headway_n) as observed_headway_n,
  20          sum(mart.observed_headway_sum_s) as observed_headway_sum_s,
  21          sum(mart.observed_headway_sq_s) as observed_headway_sq_s
  22      from mart_stop_hour as mart
  23      join days using (service_date)
  24      join period using (service_hour)
  25      group by all
  26  ),
  27  trips as (
  28      select
  29          trip.route_id,
  30          trip.direction_id,
  31          period.period,
  32          count(*) as n_trips,
  33          count(*) filter (trip.status = 'ran') as n_ran,
  34          count(*) filter (trip.status = 'cancelled') as n_cancelled,
  35          count(*) filter (trip.status = 'incomplete') as n_incomplete,
  36          count(*) filter (trip.status = 'unknown') as n_unknown_trips,
  37          count(*) filter (trip.first_stop_delay_s is not null)
  38              as n_first_stop_judged,
  39          count(*) filter (
  40              trip.first_stop_delay_s between -59 and 359
  41          ) as n_first_stop_on_time
  42      from mart_trip as trip
  43      join days using (service_date)
  44      join period on period.service_hour = trip.start_service_hour
  45      group by all
  46  )
  47  select
  48      route_id,
  49      route.route_short_name,
  50      direction_id,
  51      period,
  52      cells.* exclude (route_id, direction_id, period),
  53      trips.* exclude (route_id, direction_id, period),
  54      cells.n_on_time / nullif(cells.n_judged, 0) as on_time_share,
  55      cells.n_unknown_calls / nullif(cells.n_scheduled_calls, 0)
  56          as unknown_share,
  57      cells.observed_headway_sq_s
  58          / nullif(2 * cells.observed_headway_sum_s, 0)
  59      - cells.scheduled_headway_sq_s
  60          / nullif(2 * cells.scheduled_headway_sum_s, 0) as excess_wait_s,
  61      (trips.n_cancelled + trips.n_incomplete)
  62          / nullif(trips.n_trips, 0) as sd7_rate,
  63      trips.n_first_stop_on_time / nullif(trips.n_first_stop_judged, 0)
  64          as sd1_on_time_share
  65  from cells
  66  full join trips using (route_id, direction_id, period)
  67  join ordinary_route as route using (route_id)
```

Mutant, as DuckDB prints it:

```sql
WITH "days" AS (SELECT service_date
FROM service_day
WHERE (day_type = 'term_weekday')), cells AS (SELECT mart.route_id, mart.direction_id, period.period, count(DISTINCT mart.service_date) AS n_days, sum(mart.n_scheduled_calls) AS n_scheduled_calls, sum(mart.n_judged) AS n_judged, sum(mart.n_on_time) AS n_on_time, sum((mart.n_no_prediction + mart.n_absent)) AS n_unknown_calls, sum(mart.scheduled_headway_n) AS scheduled_headway_n, sum(mart.scheduled_headway_sum_s) AS scheduled_headway_sum_s, sum(mart.scheduled_headway_sq_s) AS scheduled_headway_sq_s, sum(mart.observed_headway_n) AS observed_headway_n, sum(mart.observed_headway_sum_s) AS observed_headway_sum_s, sum(mart.observed_headway_sq_s) AS observed_headway_sq_s
FROM ((mart_stop_hour AS mart
INNER JOIN "days" USING (service_date))
INNER JOIN period USING (service_hour))
GROUP BY ALL), trips AS (SELECT trip.route_id, trip.direction_id, period.period, count_star() AS n_trips, count_star() FILTER (WHERE (trip.status = 'ran')) AS n_ran, count_star() FILTER (WHERE (trip.status = 'cancelled')) AS n_cancelled, count_star() FILTER (WHERE (trip.status = 'incomplete')) AS n_incomplete, count_star() FILTER (WHERE (trip.status = 'unknown')) AS n_unknown_trips, count_star() FILTER (WHERE (trip.first_stop_delay_s IS NOT NULL)) AS n_first_stop_judged, count_star() FILTER (WHERE (trip.first_stop_delay_s BETWEEN -59 AND 359)) AS n_first_stop_on_time
FROM ((mart_trip AS trip
INNER JOIN "days" USING (service_date))
INNER JOIN period ON ((period.service_hour = trip.start_service_hour)))
GROUP BY ALL) SELECT route_id, route.route_short_name, direction_id, period, cells.* EXCLUDE (route_id, direction_id, period), trips.* EXCLUDE (route_id, direction_id, period), (cells.n_on_time / "nullif"(cells.n_judged, 0)) AS on_time_share, (cells.n_unknown_calls / "nullif"(cells.n_scheduled_calls, 0)) AS unknown_share, ((cells.observed_headway_sq_s / "nullif"((2 * cells.observed_headway_sum_s), 0)) - (cells.scheduled_headway_sq_s / "nullif"((2 * cells.scheduled_headway_sum_s), 0))) AS excess_wait_s, ((trips.n_cancelled + trips.n_incomplete) / "nullif"(trips.n_trips, 0)) AS sd7_rate, (trips.n_first_stop_on_time / "nullif"(trips.n_first_stop_judged, 0)) AS sd1_on_time_share
FROM ((cells
FULL JOIN trips USING (route_id, direction_id, period))
FULL JOIN ordinary_route AS route USING (route_id))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
CREATE TABLE fact_trip_stop (service_date DATE, trip_id VARCHAR, stop_sequence INTEGER, final_predicted_arrival_utc TIMESTAMP WITH TIME ZONE, final_predicted_departure_utc TIMESTAMP WITH TIME ZONE, schedule_relationship VARCHAR, lost_tracking BOOLEAN, is_reliable BOOLEAN, stop_id VARCHAR, last_update_at_utc TIMESTAMP WITH TIME ZONE);
-- '2026-09-22', 'k1', 1, '2026-09-21 21:59:01+00:00', '2026-09-21 21:59:01+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 21:58:51+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:16:00+00:00', '2026-09-21 22:16:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:15:50+00:00'
-- '2026-09-22', 'k1', 2, '2026-09-21 22:30:00+00:00', '2026-09-21 22:30:00+00:00', 'SCHEDULED', false, true, 's9', '2026-09-21 22:29:50+00:00'
-- '2026-09-22', 'k1', 3, '2026-09-21 22:18:00+00:00', '2026-09-21 22:18:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 22:17:50+00:00'
-- '2026-09-22', 'k3', 1, '2026-09-21 22:18:59+00:00', '2026-09-21 22:18:59+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:18:49+00:00'
-- '2026-09-22', 'k3', 2, '2026-09-21 22:35:59+00:00', '2026-09-21 22:35:59+00:00', 'SCHEDULED', false, true, 's2', '2026-09-21 22:35:49+00:00'
-- '2026-09-22', 'k3', 3, '2026-09-21 22:40:30+00:00', '2026-09-21 22:40:30+00:00', 'SCHEDULED', false, true, 's8', '2026-09-21 22:40:20+00:00'
-- '2026-09-22', 'k5', 1, NULL, '2026-09-21 22:40:00+00:00', 'SCHEDULED', false, false, 's1', '2026-09-21 22:39:50+00:00'
-- '2026-09-22', 'ko', 1, '2026-09-21 22:41:00+00:00', '2026-09-21 22:41:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-21 22:40:50+00:00'
-- '2026-09-22', 'ko', 2, NULL, NULL, 'SKIPPED', false, false, 's2', NULL
-- '2026-09-22', 'ko', 3, '2026-09-21 23:05:00+00:00', '2026-09-21 23:05:00+00:00', 'SCHEDULED', false, true, 's3', '2026-09-21 23:04:50+00:00'
-- '2026-09-22', 'kd', 1, '2026-09-22 22:50:00+00:00', '2026-09-22 22:50:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 22:49:50+00:00'
-- '2026-09-22', 'kn', 1, '2026-09-22 15:10:00+00:00', '2026-09-22 15:10:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-22 15:09:50+00:00'
-- '2026-09-22', 'kn', 2, '2026-09-22 15:20:00+00:00', '2026-09-22 15:20:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-22 15:19:50+00:00'
-- '2026-09-22', 'kn', 3, '2026-09-22 15:45:00+00:00', '2026-09-22 15:45:00+00:00', 'SCHEDULED', true, false, 's3', '2026-09-22 15:44:50+00:00'
-- '2026-09-20', 'a2', 1, '2026-09-20 00:30:00+00:00', '2026-09-20 00:30:00+00:00', 'SCHEDULED', false, true, 's1', '2026-09-20 00:29:50+00:00'
-- '2026-09-20', 'a2', 2, '2026-09-20 00:40:00+00:00', '2026-09-20 00:40:00+00:00', 'SCHEDULED', false, true, 's2', '2026-09-20 00:39:50+00:00'
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view period as
select
    hour::integer as service_hour,
    case
        when hour between 6 and 8 then 'am_peak'
        when hour between 9 and 14 then 'inter_peak'
        when hour between 15 and 17 then 'pm_peak'
        when hour between 18 and 21 then 'evening'
        else 'night'
    end as period
from generate_series(0, 47) as hours(hour);

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;

create or replace view call_observation as
with joined as (
    select
        call.*,
        trip.final_status,
        trip.first_canceled_at_utc,
        stop.schedule_relationship,
        stop.is_reliable,
        stop.lost_tracking,
        stop.last_update_at_utc,
        stop.trip_id is not null as has_row,
        case when call.is_boarding
            then call.scheduled_departure_utc
            else call.scheduled_arrival_utc
        end as event_scheduled_utc,
        case when call.is_boarding
            then stop.final_predicted_departure_utc
            else stop.final_predicted_arrival_utc
        end as event_predicted_utc
    from scheduled_call as call
    left join fact_trip as trip using (service_date, trip_id)
    left join fact_trip_stop as stop using (
        service_date, trip_id, stop_sequence
    )
    qualify row_number() over (
        partition by call.service_date, call.trip_id, call.stop_sequence
        order by stop.stop_id = call.stop_id desc nulls last, stop.stop_id
    ) = 1
),
usable as (
    select
        joined.*,
        case
            when schedule_relationship = 'SCHEDULED'
             and abs(epoch(event_predicted_utc)
                     - epoch(event_scheduled_utc)) <= 6 * 3600
             and (final_status is distinct from 'CANCELED'
                  or event_predicted_utc < first_canceled_at_utc)
            then event_predicted_utc
        end as event_observed_utc
    from joined
)
select
    usable.* exclude (event_predicted_utc),
    case
        when schedule_relationship = 'SKIPPED' then 'skipped'
        when event_observed_utc is not null then 'observed'
        when final_status = 'CANCELED' then 'cancelled'
        when has_row then 'no_prediction'
        else 'absent'
    end as call_status,
    (epoch(event_observed_utc) - epoch(event_scheduled_utc))::integer
        as delay_s,
    event_observed_utc is not null and case
        when is_first_stop then
            not lost_tracking
            and last_update_at_utc
                >= event_observed_utc - interval 60 second
        else is_reliable
    end as is_judged
from usable;

create or replace view headway as
with boarding as (
    select call.*
    from call_observation as call
    join ordinary_route using (route_id)
    where call.is_boarding
),
scheduled as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        'scheduled' as basis,
        epoch(scheduled_departure_utc)
            - epoch(lag(scheduled_departure_utc) over sequence)
            as headway_s
    from boarding
    window sequence as (
        partition by service_date, stop_id, route_id, direction_id
        order by scheduled_departure_utc, trip_id
    )
),
observed as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        'observed' as basis,
        epoch(event_observed_utc)
            - epoch(lag(event_observed_utc) over sequence)
            as headway_s
    from boarding
    where call_status = 'observed'
    window sequence as (
        partition by service_date, stop_id, route_id, direction_id
        order by event_observed_utc, trip_id
    )
)
select * from scheduled where headway_s is not null
union all
select * from observed where headway_s is not null;

create or replace view mart_stop_hour as
with calls as (
    select
        call.*,
        call.is_judged and call.is_boarding
            and call.delay_s < -59 as is_early,
        call.is_judged and call.delay_s > 359 as is_late
    from call_observation as call
    join ordinary_route using (route_id)
),
cell as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        count(*) as n_scheduled_calls,
        count(*) filter (is_boarding) as n_boarding_calls,
        count(*) filter (call_status = 'observed') as n_observed,
        count(*) filter (call_status = 'skipped') as n_skipped,
        count(*) filter (call_status = 'cancelled') as n_cancelled,
        count(*) filter (call_status = 'no_prediction')
            as n_no_prediction,
        count(*) filter (call_status = 'absent') as n_absent,
        count(*) filter (is_judged) as n_judged,
        count(*) filter (is_early) as n_early,
        count(*) filter (is_late) as n_late,
        count(*) filter (is_judged and not is_early and not is_late)
            as n_on_time,
        count(*) filter (is_judged and timepoint = '1')
            as n_judged_timepoint,
        count(*) filter (
            is_judged and not is_early and not is_late
            and timepoint = '1'
        ) as n_on_time_timepoint
    from calls
    group by all
),
scheduled as (
    select
        service_date, stop_id, route_id, direction_id, service_hour,
        count(*) as scheduled_headway_n,
        sum(headway_s) as scheduled_headway_sum_s,
        sum(headway_s * headway_s) as scheduled_headway_sq_s
    from headway
    where basis = 'scheduled'
    group by all
),
observed as (
    select
        headway.service_date, headway.stop_id, headway.route_id,
        headway.direction_id, headway.service_hour,
        count(*) as observed_headway_n,
        sum(headway.headway_s) as observed_headway_sum_s,
        sum(headway.headway_s * headway.headway_s)
            as observed_headway_sq_s,
        count(*) filter (
            headway.headway_s < 0.25 * scheduled.scheduled_headway_sum_s
                / scheduled.scheduled_headway_n
        ) as n_bunched
    from headway
    left join scheduled using (
        service_date, stop_id, route_id, direction_id, service_hour
    )
    where headway.basis = 'observed'
    group by all
)
select
    cell.*,
    case
        when scheduled.scheduled_headway_n is null then null
        when scheduled.scheduled_headway_sum_s
             <= 600 * scheduled.scheduled_headway_n then '<=10'
        when scheduled.scheduled_headway_sum_s
             <= 900 * scheduled.scheduled_headway_n then '10-15'
        when scheduled.scheduled_headway_sum_s
             <= 1200 * scheduled.scheduled_headway_n then '15-20'
        when scheduled.scheduled_headway_sum_s
             <= 1800 * scheduled.scheduled_headway_n then '20-30'
        else '>30'
    end as frequency_band,
    coalesce(scheduled.scheduled_headway_n, 0) as scheduled_headway_n,
    coalesce(scheduled.scheduled_headway_sum_s, 0)
        as scheduled_headway_sum_s,
    coalesce(scheduled.scheduled_headway_sq_s, 0)
        as scheduled_headway_sq_s,
    coalesce(observed.observed_headway_n, 0) as observed_headway_n,
    coalesce(observed.observed_headway_sum_s, 0) as observed_headway_sum_s,
    coalesce(observed.observed_headway_sq_s, 0) as observed_headway_sq_s,
    coalesce(observed.n_bunched, 0) as n_bunched,
    0.25 * scheduled.scheduled_headway_sum_s
        / scheduled.scheduled_headway_n < 90 as bunching_below_precision
from cell
left join scheduled using (
    service_date, stop_id, route_id, direction_id, service_hour
)
left join observed using (
    service_date, stop_id, route_id, direction_id, service_hour
);

create or replace view mart_trip as
with per_trip as (
    select
        call.service_date,
        call.trip_id,
        call.route_id,
        call.direction_id,
        call.is_timetabled,
        count(*) as n_calls,
        count(*) filter (call.call_status = 'observed') as n_observed,
        count(*) filter (call.is_judged) as n_judged,
        count(*) filter (call.call_status = 'skipped') as n_skipped,
        count(*) filter (
            call.call_status in ('no_prediction', 'absent')
        ) as n_unknown,
        min(call.stop_sequence) filter (call.is_judged)
            as first_judged_stop_sequence,
        max(call.stop_sequence) filter (call.is_judged)
            as last_judged_stop_sequence,
        max(call.stop_sequence) as last_stop_sequence,
        coalesce(bool_or(call.is_first_stop and call.is_judged), false)
            as judged_at_first_stop,
        max(call.arrival_s) filter (call.is_last_stop)
            - arg_max(call.arrival_s, call.stop_sequence)
                filter (call.is_judged) as unjudged_tail_s,
        min(call.delay_s) filter (call.is_first_stop and call.is_judged)
            as first_stop_delay_s,
        min(call.scheduled_departure_utc) filter (call.is_first_stop)
            as scheduled_start_utc,
        min(call.departure_s // 3600) filter (call.is_first_stop)
            as start_service_hour
    from call_observation as call
    join ordinary_route using (route_id)
    group by all
)
select
    per_trip.*,
    case
        when trip.final_status = 'CANCELED' and per_trip.n_judged = 0
            then 'cancelled'
        when trip.final_status = 'CANCELED' then 'incomplete'
        when per_trip.judged_at_first_stop
         and per_trip.unjudged_tail_s > 600 then 'incomplete'
        when per_trip.n_judged > 0 then 'ran'
        else 'unknown'
    end as status,
    trip.trip_id is not null as reported,
    trip.final_status,
    coalesce(trip.canceled_polls, 0) > 0 as ever_canceled,
    trip.canceled_polls,
    trip.first_canceled_at_utc,
    trip.had_vehicle
from per_trip
left join fact_trip as trip using (service_date, trip_id);
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

## 9b89850c840f

Set `public`, query `scheduled_trip`, line 4: join_type, `INNER JOIN -> LEFT JOIN`

The change, in the query as DuckDB prints it:

```text
active.service_date, trip.trip_id FROM (active_service AS active [-INNER-] {+LEFT+} JOIN dim_trip_all AS trip ON (((trip.valid_from
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `trip.valid_from`: not known to be NOT NULL as `dim_trip_all.valid_from`
- `active.valid_from`: not known to be NOT NULL as `active_service.valid_from`
- `trip.service_id`: not known to be NOT NULL as `dim_trip_all.service_id`
- `active.service_id`: not known to be NOT NULL as `active_service.service_id`

Original query:

```text
   1  with timetabled as (
   2      select active.service_date, trip.trip_id
   3      from active_service as active
   4      join dim_trip_all as trip
   5        on trip.valid_from = active.valid_from
   6       and trip.service_id = active.service_id
   7  ),
   8  reported as (
   9      select fact.service_date, fact.trip_id
  10      from fact_trip as fact
  11      join service_day as day using (service_date)
  12      where exists (
  13          select 1 from dim_scheduled_stop_time_all as stop_time
  14          where stop_time.valid_from = day.stop_time_valid_from
  15            and stop_time.trip_id = fact.trip_id
  16      )
  17  ),
  18  spine as (
  19      select service_date, trip_id from timetabled
  20      union
  21      select service_date, trip_id from reported
  22  )
  23  select
  24      spine.service_date,
  25      spine.trip_id,
  26      trip.route_id,
  27      trip.direction_id,
  28      (spine.service_date, spine.trip_id) in (
  29          select (service_date, trip_id) from timetabled
  30      ) as is_timetabled
  31  from spine
  32  join dim_trip as trip using (trip_id)
```

Mutant, as DuckDB prints it:

```sql
WITH timetabled AS (SELECT active.service_date, trip.trip_id
FROM (active_service AS active
LEFT JOIN dim_trip_all AS trip ON (((trip.valid_from = active.valid_from) AND (trip.service_id = active.service_id))))), reported AS (SELECT fact.service_date, fact.trip_id
FROM (fact_trip AS fact
INNER JOIN service_day AS "day" USING (service_date))
WHERE EXISTS(SELECT 1
FROM dim_scheduled_stop_time_all AS stop_time
WHERE ((stop_time.valid_from = "day".stop_time_valid_from) AND (stop_time.trip_id = fact.trip_id)))), spine AS ((SELECT service_date, trip_id
FROM timetabled)
UNION (SELECT service_date, trip_id
FROM reported)) SELECT spine.service_date, spine.trip_id, trip.route_id, trip.direction_id, ("row"(spine.service_date, spine.trip_id) = ANY(SELECT "row"(service_date, trip_id)
FROM timetabled)) AS is_timetabled
FROM (spine
INNER JOIN dim_trip AS trip USING (trip_id))
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- no column is declared NOT NULL

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';
```

Test `test_scheduled_trip_reads_the_calendar_within_its_snapshot`:

```text
def test_scheduled_trip_reads_the_calendar_within_its_snapshot(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """``x`` means weekends in snapshot A, so it runs on Sunday 20th."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        "where service_date = '2026-09-20' order by 1",
    ) == [('a2', True), ('a3', True), ('a4', True), ('a5', True)]
```

Test `test_scheduled_trip_keeps_reported_trips_the_calendar_misses`:

```text
def test_scheduled_trip_keeps_reported_trips_the_calendar_misses(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reported trip with stop times joins the spine; ADDED does not."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        f'where {TUESDAY} order by 1',
    ) == [
        ('k1', True), ('k2', True), ('k3', True), ('k4', True),
        ('k5', True), ('kd', True), ('kn', True), ('ko', False),
    ]
```

Test `test_scheduled_trip_applies_calendar_exceptions`:

```text
def test_scheduled_trip_applies_calendar_exceptions(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """On the 23rd ``x`` is removed and ``wk`` added."""
    assert rows_of(
        con, 'select trip_id, is_timetabled from scheduled_trip '
        "where service_date = '2026-09-23'",
    ) == [('ko', True)]
```

Test `test_scheduled_call_counts_hours_past_midnight`:

```text
def test_scheduled_call_counts_hours_past_midnight(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """25:10 on the 22nd is 01:10 on the 23rd, in service hour 25."""
    assert rows_of(
        con, "select timezone('UTC', scheduled_departure_utc), "
        'service_hour '
        f"from scheduled_call where {TUESDAY} and trip_id = 'kn' "
        'and stop_sequence = 1',
    ) == [(datetime(2026, 9, 22, 15, 10), 25)]
```

Test `test_scheduled_call_does_not_board_at_set_down_or_last_stops`:

```text
def test_scheduled_call_does_not_board_at_set_down_or_last_stops(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """pickup_type 1 and the last stop are judged on arrival."""
    assert rows_of(
        con, 'select stop_sequence, is_boarding from scheduled_call '
        f"where {TUESDAY} and trip_id = 'k3' order by 1",
    ) == [(1, True), (2, False), (3, False)]
```

Test `test_call_observation_gives_every_call_one_status`:

```text
def test_call_observation_gives_every_call_one_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Cancelled, absent, day-late and partial runs are told apart."""
    assert call_statuses(con, sequence=1) == {
        'k1': 'observed', 'k2': 'cancelled', 'k3': 'observed',
        'k4': 'absent', 'k5': 'observed', 'ko': 'observed',
        'kd': 'no_prediction', 'kn': 'observed',
    }

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 1
```

Test `test_call_observation_drops_predictions_after_a_cancellation`:

```text
def test_call_observation_drops_predictions_after_a_cancellation(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A partly run trip's later calls are cancelled; SKIPPED is kept."""
    statuses = call_statuses(con, sequence=2)
    assert (statuses['k5'], statuses['ko']) == ('cancelled', 'skipped')

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 2
```

Test `test_call_observation_measures_delay_from_the_timetable`:

```text
def test_call_observation_measures_delay_from_the_timetable(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Delays are observed minus scheduled, in seconds."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, delay_s '
        f"from call_observation where {TUESDAY} and trip_id in ('k1', 'k3') "
        'order by 1, 2',
    ) == [
        ('k1', 1, -59), ('k1', 2, 360), ('k1', 3, -120),
        ('k3', 1, -61), ('k3', 2, 359), ('k3', 3, 30),
    ]
```

Test `test_call_observation_takes_the_row_at_the_timetabled_stop`:

```text
def test_call_observation_takes_the_row_at_the_timetabled_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A sequence the feed reports at two stops keeps the scheduled one."""
    assert rows_of(
        con, 'select stop_id, delay_s from call_observation '
        f"where {TUESDAY} and trip_id = 'k1' and stop_sequence = 2",
    ) == [('s2', 360)]
```

Test `test_call_observation_keeps_a_lone_row_at_another_stop`:

```text
def test_call_observation_keeps_a_lone_row_at_another_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A single row at a different stop still observes the call."""
    assert call_statuses(con, sequence=3)['k3'] == 'observed'

# It asks:
# select trip_id, call_status from call_observation where service_date = '2026-09-22' and stop_sequence = 3
```

Test `test_call_observation_judges_a_first_stop_on_its_departure`:

```text
def test_call_observation_judges_a_first_stop_on_its_departure(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A fresh first-stop departure counts; lost tracking does not."""
    assert rows_of(
        con, 'select trip_id, stop_sequence, is_judged '
        f"from call_observation where {TUESDAY} and ("
        "(trip_id = 'k5' and stop_sequence = 1) "
        "or (trip_id = 'kn' and stop_sequence = 3)) order by 1",
    ) == [('k5', 1, True), ('kn', 3, False)]
```

Test `test_mart_stop_hour_counts_every_call_status`:

```text
def test_mart_stop_hour_counts_every_call_status(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven scheduled calls at the first stop in the 08:00 hour."""
    assert stop_hour(con, stop_id='s1', columns=(
        'n_scheduled_calls, n_observed, n_cancelled, n_absent, '
        'n_no_prediction, n_skipped, n_judged'
    )) == (7, 4, 1, 1, 1, 0, 4)

# It asks:
# select n_scheduled_calls, n_observed, n_cancelled, n_absent, n_no_prediction, n_skipped, n_judged from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_applies_the_contract_window`:

```text
def test_mart_stop_hour_applies_the_contract_window(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """59 s early is on time, 61 s early is early."""
    assert stop_hour(
        con, stop_id='s1', columns='n_on_time, n_early, n_late',
    ) == (2, 2, 0)

# It asks:
# select n_on_time, n_early, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_judges_set_down_calls_on_arrival`:

```text
def test_mart_stop_hour_judges_set_down_calls_on_arrival(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """5:59 late on arrival is on time, 6:00 late departing is late."""
    assert stop_hour(
        con, stop_id='s2', columns='n_judged, n_on_time, n_late',
    ) == (2, 1, 1)

# It asks:
# select n_judged, n_on_time, n_late from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_stop_hour_has_no_early_limit_at_the_last_stop`:

```text
def test_mart_stop_hour_has_no_early_limit_at_the_last_stop(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Two minutes early at the terminus is on time."""
    assert stop_hour(
        con, stop_id='s3', columns='n_judged, n_on_time, n_early',
    ) == (2, 2, 0)

# It asks:
# select n_judged, n_on_time, n_early from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's3' and service_hour = 8
```

Test `test_mart_stop_hour_stores_headway_sums`:

```text
def test_mart_stop_hour_stores_headway_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled and observed n, sum and sum of squares, in seconds."""
    assert stop_hour(con, stop_id='s1', columns=(
        'scheduled_headway_n, scheduled_headway_sum_s, '
        'scheduled_headway_sq_s, observed_headway_n, '
        'observed_headway_sum_s, observed_headway_sq_s'
    )) == (6, 3000, 1_620_000, 3, 2519, 3_028_925)

# It asks:
# select scheduled_headway_n, scheduled_headway_sum_s, scheduled_headway_sq_s, observed_headway_n, observed_headway_sum_s, observed_headway_sq_s from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule`:

```text
def test_mart_stop_hour_bands_and_bunches_by_the_cell_schedule(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A 60 s gap under an 8:20 mean headway is bunched."""
    assert stop_hour(con, stop_id='s1', columns=(
        'frequency_band, n_bunched, bunching_below_precision'
    )) == ('<=10', 1, False)

# It asks:
# select frequency_band, n_bunched, bunching_below_precision from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's1' and service_hour = 8
```

Test `test_mart_stop_hour_gives_set_down_calls_no_headway`:

```text
def test_mart_stop_hour_gives_set_down_calls_no_headway(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Four scheduled headways at s2: k3 only sets down there."""
    assert stop_hour(
        con, stop_id='s2', columns='scheduled_headway_n, n_boarding_calls',
    ) == (4, 5)

# It asks:
# select scheduled_headway_n, n_boarding_calls from mart_stop_hour where service_date = '2026-09-22' and stop_id = 's2' and service_hour = 8
```

Test `test_mart_trip_classifies_every_trip`:

```text
def test_mart_trip_classifies_every_trip(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Reinstated runs, partial runs and lost tracking each land once."""
    rows = rows_of(
        con, f'select trip_id, status from mart_trip where {TUESDAY}',
    )
    assert {row[0]: row[1] for row in rows} == {
        'k1': 'ran', 'k2': 'cancelled', 'k3': 'ran', 'k4': 'unknown',
        'k5': 'incomplete', 'kd': 'unknown', 'kn': 'incomplete',
        'ko': 'ran',
    }
```

Test `test_mart_trip_measures_the_unjudged_tail`:

```text
def test_mart_trip_measures_the_unjudged_tail(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Scheduled seconds from the last judged call to the last stop."""
    assert rows_of(
        con, 'select trip_id, unjudged_tail_s from mart_trip '
        f"where {TUESDAY} and trip_id in ('k1', 'kn') order by 1",
    ) == [('k1', 0), ('kn', 1500)]
```

Test `test_mart_trip_keeps_the_cancellation_evidence`:

```text
def test_mart_trip_keeps_the_cancellation_evidence(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """A reinstated trip keeps ever_canceled; a missing one is unreported."""
    assert rows_of(
        con, 'select trip_id, ever_canceled, reported, first_stop_delay_s '
        f"from mart_trip where {TUESDAY} and trip_id in ('k1', 'k3', 'k4') "
        'order by 1',
    ) == [('k1', False, True, -59), ('k3', True, True, -61),
          ('k4', False, False, None)]
```

Test `test_stop_frequency_combines_routes`:

```text
def test_stop_frequency_combines_routes(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven departures from s1 in the 08:00 hour."""
    assert rows_of(
        con, 'select n_departures, n_routes from stop_frequency '
        f"where {TUESDAY} and stop_id = 's1' and service_hour = 8",
    ) == [(7, 1)]
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

Test `test_route_clockface_allows_a_minute_of_drift`:

```text
def test_route_clockface_allows_a_minute_of_drift(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """10:30, 11:00, 11:31, 12:00 is every 30 minutes."""
    assert rows_of(
        con, 'select period, n_departures, headway_min, is_clockface '
        "from route_clockface where route_id = 'r_bus' "
        "and service_date in ('2026-09-20', '2026-09-22') "
        "and period in ('inter_peak', 'am_peak') order by service_date",
    ) == [('inter_peak', 4, 30, True), ('am_peak', 7, 10, False)]
```

Test `test_route_league_counts_trips_on_term_weekdays`:

```text
def test_route_league_counts_trips_on_term_weekdays(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Eight AM peak trips on the 22nd and 23rd; 17th's run is later."""
    assert rows_of(
        con, 'select n_trips, n_ran, n_cancelled, n_incomplete, '
        'n_unknown_trips, sd7_rate, sd1_on_time_share, on_time_share '
        "from route_league where route_id = 'r_bus' and period = 'am_peak'",
    ) == [(8, 3, 1, 1, 3, 0.25, 0.5, 0.625)]
```

Test `test_route_league_takes_excess_wait_as_a_ratio_of_sums`:

```text
def test_route_league_takes_excess_wait_as_a_ratio_of_sums(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Sums over both stops' cells, not an average of cell figures."""
    row = con.execute(
        "select excess_wait_s from route_league where route_id = 'r_bus' "
        "and period = 'am_peak'",
    ).fetchone()
    assert row is not None
    assert row[0] == pytest.approx(
        3_028_925 / (2 * 2519) - 3_870_000 / (2 * 5700),
    )
```

Test `test_coverage_reports_no_service_as_zero`:

```text
def test_coverage_reports_no_service_as_zero(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """An SA2 with a stop but no bus reads zero, not missing."""
    assert rows_of(
        con, 'select sa2_code, n_days, n_calls, calls_per_day '
        "from coverage where period = 'am_peak' "
        "and day_type = 'term_weekday' order by 1",
    ) == [('A1', 3, 14, 14 / 3), ('B2', 3, 0, 0.0), ('C3', 3, 0, 0.0)]
```

Test `test_connect_builds_the_marts`:

```text
def test_connect_builds_the_marts(con: duckdb.DuckDBPyConnection) -> None:
    """The trip mart over files matches the one over tables."""
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

Test `test_main_writes_a_database_other_clients_can_open`:

```text
def test_main_writes_a_database_other_clients_can_open(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The file keeps the views, so a later connection sees the marts."""
    root = tmp_path_factory.mktemp('pull')
    export_world(root=root)
    database = root / 'marts.duckdb'
    database.write_bytes(b'stale')
    assert main(argv=[str(root), str(database)]) == 0
    con = duckdb.connect(str(database), read_only=True)
    con.execute('LOAD icu')
    row = con.execute(
        "select count(*) from mart_trip where service_date = '2026-09-22'",
    ).fetchone()
    assert row == (8,)
```

## 578583f12342

Set `public`, query `stop_catchment`, line 6: coalesce_drop, `COALESCE(x, ...) -> x`

The change, in the query as DuckDB prints it:

```text
(network_distance_m <= 400))), 0) AS walk_population_400m, [-COALESCE(sum(person_count) FILTER (WHERE ((routing_status = 'routed') AND (network_distance_m <= 800))), 0)-] {+sum(person_count) FILTER (WHERE ((routing_status = 'routed') AND (network_distance_m <= 800)))+} AS walk_population_800m, COALESCE(sum(person_count) FILTER (WHERE (straight_line_distance_m
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `routing_status`: not known to be NOT NULL as `stop_meshblock.routing_status`
- `network_distance_m`: not known to be NOT NULL as `stop_meshblock.network_distance_m`
- `person_count`: not known to be NOT NULL as `stop_meshblock.person_count`

Original query:

```text
   1  select
   2      stop_id,
   3      coalesce(sum(person_count) filter (
   4          routing_status = 'routed' and network_distance_m <= 400
   5      ), 0) as walk_population_400m,
   6      coalesce(sum(person_count) filter (
   7          routing_status = 'routed' and network_distance_m <= 800
   8      ), 0) as walk_population_800m,
   9      coalesce(sum(person_count) filter (
  10          straight_line_distance_m <= 800
  11      ), 0) as straight_population_800m,
  12      count(*) filter (
  13          straight_line_distance_m <= 800
  14          and person_count > 0
  15          and routing_status is distinct from 'routed'
  16      ) as n_unrouted_meshblocks_800m
  17  from stop_meshblock
  18  group by stop_id
```

Mutant, as DuckDB prints it:

```sql
SELECT stop_id, COALESCE(sum(person_count) FILTER (WHERE ((routing_status = 'routed') AND (network_distance_m <= 400))), 0) AS walk_population_400m, sum(person_count) FILTER (WHERE ((routing_status = 'routed') AND (network_distance_m <= 800))) AS walk_population_800m, COALESCE(sum(person_count) FILTER (WHERE (straight_line_distance_m <= 800)), 0) AS straight_population_800m, count_star() FILTER (WHERE ((straight_line_distance_m <= 800) AND (person_count > 0) AND (routing_status IS DISTINCT
FROM 'routed'))) AS n_unrouted_meshblocks_800m
FROM stop_meshblock
GROUP BY stop_id
```

Tables:

```sql
CREATE TABLE stop_meshblock_all (stop_id VARCHAR, mesh_block_code VARCHAR, straight_line_distance_m DOUBLE, network_distance_m DOUBLE, routing_status VARCHAR, person_count INTEGER, vintage DATE);
-- 's1', '10001', 100.0, 300.0, 'routed', 50, '2026-01-01'
-- 's1', '10001', 100.0, 300.0, 'routed', 50, '2026-09-22'
-- 's1', '10002', 500.0, 700.0, 'routed', 20, '2026-09-22'
-- 's1', '10003', 700.0, NULL, 'unroutable', 10, '2026-09-22'
-- no column is declared NOT NULL

create or replace view stop_meshblock as
select *
from stop_meshblock_all
where vintage = (select max(vintage) from stop_meshblock_all);
```

Test `test_stop_context_counts_walking_catchment`:

```text
def test_stop_context_counts_walking_catchment(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Routed pairs only, with the unroutable one counted."""
    assert rows_of(
        con, 'select walk_population_400m, walk_population_800m, '
        'straight_population_800m, n_unrouted_meshblocks_800m, sa2_code '
        "from stop_context where stop_id = 's1'",
    ) == [(50, 70, 80, 1, 'A1')]
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

## 0e36d27b63b8

Set `public`, query `stop_catchment`, line 7: logic, `AND -> OR`

The change, in the query as DuckDB prints it:

```text
COALESCE(sum(person_count) FILTER (WHERE ((routing_status = 'routed') [-AND-] {+OR+} (network_distance_m <= 800))), 0) AS walk_population_800m,
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- `routing_status`: not known to be NOT NULL as `stop_meshblock.routing_status`
- `network_distance_m`: not known to be NOT NULL as `stop_meshblock.network_distance_m`

Original query:

```text
   1  select
   2      stop_id,
   3      coalesce(sum(person_count) filter (
   4          routing_status = 'routed' and network_distance_m <= 400
   5      ), 0) as walk_population_400m,
   6      coalesce(sum(person_count) filter (
   7          routing_status = 'routed' and network_distance_m <= 800
   8      ), 0) as walk_population_800m,
   9      coalesce(sum(person_count) filter (
  10          straight_line_distance_m <= 800
  11      ), 0) as straight_population_800m,
  12      count(*) filter (
  13          straight_line_distance_m <= 800
  14          and person_count > 0
  15          and routing_status is distinct from 'routed'
  16      ) as n_unrouted_meshblocks_800m
  17  from stop_meshblock
  18  group by stop_id
```

Mutant, as DuckDB prints it:

```sql
SELECT stop_id, COALESCE(sum(person_count) FILTER (WHERE ((routing_status = 'routed') AND (network_distance_m <= 400))), 0) AS walk_population_400m, COALESCE(sum(person_count) FILTER (WHERE ((routing_status = 'routed') OR (network_distance_m <= 800))), 0) AS walk_population_800m, COALESCE(sum(person_count) FILTER (WHERE (straight_line_distance_m <= 800)), 0) AS straight_population_800m, count_star() FILTER (WHERE ((straight_line_distance_m <= 800) AND (person_count > 0) AND (routing_status IS DISTINCT
FROM 'routed'))) AS n_unrouted_meshblocks_800m
FROM stop_meshblock
GROUP BY stop_id
```

Tables:

```sql
CREATE TABLE stop_meshblock_all (stop_id VARCHAR, mesh_block_code VARCHAR, straight_line_distance_m DOUBLE, network_distance_m DOUBLE, routing_status VARCHAR, person_count INTEGER, vintage DATE);
-- 's1', '10001', 100.0, 300.0, 'routed', 50, '2026-01-01'
-- 's1', '10001', 100.0, 300.0, 'routed', 50, '2026-09-22'
-- 's1', '10002', 500.0, 700.0, 'routed', 20, '2026-09-22'
-- 's1', '10003', 700.0, NULL, 'unroutable', 10, '2026-09-22'
-- no column is declared NOT NULL

create or replace view stop_meshblock as
select *
from stop_meshblock_all
where vintage = (select max(vintage) from stop_meshblock_all);
```

Test `test_stop_context_counts_walking_catchment`:

```text
def test_stop_context_counts_walking_catchment(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Routed pairs only, with the unroutable one counted."""
    assert rows_of(
        con, 'select walk_population_400m, walk_population_800m, '
        'straight_population_800m, n_unrouted_meshblocks_800m, sa2_code '
        "from stop_context where stop_id = 's1'",
    ) == [(50, 70, 80, 1, 'A1')]
```

Test `test_route_context_weights_stops_by_calls`:

```text
def test_route_context_weights_stops_by_calls(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """14 calls each at s1 and s2, 9 at the unscored s3."""
    assert rows_of(
        con, 'select n_stops, n_calls, n_calls_null_seifa, '
        'irsd_score_call_weighted_mean, irsd_score_call_weighted_median, '
        'irsd_state_decile_min, irsd_state_decile_max, '
        'irsd_quintile_1_call_share, irsd_quintile_3_call_share, '
        'walk_population_800m_call_weighted_mean '
        "from route_context where route_id = 'r_bus'",
    ) == [(3, 37, 9, 950.0, 900.0, 2, 5, 0.5, 0.5, 70.0)]
```

## edf2d92e9821

Set `public`, query `stop_frequency`, line 8: join_type, `INNER JOIN -> LEFT JOIN`

The change, in the query as DuckDB prints it:

```text
AS n_routes FROM (scheduled_call AS "call" [-INNER-] {+LEFT+} JOIN ordinary_route USING (route_id)) WHERE "call".is_boarding
```

Columns in the changed part, and whether they are known to be `NOT NULL`:

- none

Original query:

```text
   1  select
   2      call.stop_id,
   3      call.service_date,
   4      call.service_hour,
   5      count(*) as n_departures,
   6      count(distinct call.route_id) as n_routes
   7  from scheduled_call as call
   8  join ordinary_route using (route_id)
   9  where call.is_boarding
  10  group by all
```

Mutant, as DuckDB prints it:

```sql
SELECT "call".stop_id, "call".service_date, "call".service_hour, count_star() AS n_departures, count(DISTINCT "call".route_id) AS n_routes
FROM (scheduled_call AS "call"
LEFT JOIN ordinary_route USING (route_id))
WHERE "call".is_boarding
GROUP BY ALL
```

Tables:

```sql
CREATE TABLE calendar_exclusion_seed (start_date DATE, end_date DATE, exclusion_type VARCHAR, reason VARCHAR, source VARCHAR);
-- '2026-01-01', '2026-01-01', 'public_holiday', 'New Year''s Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-26', '2026-01-26', 'public_holiday', 'Australia Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-03', '2026-04-03', 'public_holiday', 'Good Friday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-04', '2026-04-04', 'public_holiday', 'Easter Saturday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-05', '2026-04-05', 'public_holiday', 'Easter Sunday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-06', '2026-04-06', 'public_holiday', 'Easter Monday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-04-25', '2026-04-25', 'public_holiday', 'Anzac Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-06-08', '2026-06-08', 'public_holiday', 'King''s Birthday', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-10-05', '2026-10-05', 'public_holiday', 'Labour Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-25', '2026-12-25', 'public_holiday', 'Christmas Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-26', '2026-12-26', 'public_holiday', 'Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-12-28', '2026-12-28', 'public_holiday', 'Additional day for Boxing Day', 'https://www.nsw.gov.au/about-nsw/public-holidays'
-- '2026-01-01', '2026-01-26', 'school_holiday', 'Summer holidays before Term 1', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-07', '2026-04-17', 'school_holiday', 'Autumn holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-06', '2026-07-17', 'school_holiday', 'Winter holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-09-28', '2026-10-09', 'school_holiday', 'Spring holidays', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-12-18', '2026-12-31', 'school_holiday', 'Summer holidays after Term 4', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-01-27', '2026-01-30', 'school_development_day', 'Staff development days (eastern division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-02-03', '2026-02-06', 'school_development_day', 'Staff development days (western division)', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-04-20', '2026-04-21', 'school_development_day', 'Staff development days', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-07-20', '2026-07-20', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
-- '2026-10-12', '2026-10-12', 'school_development_day', 'Staff development day', 'https://education.nsw.gov.au/schooling/calendars/2026'
CREATE TABLE dim_calendar_all (service_id VARCHAR, monday VARCHAR, tuesday VARCHAR, wednesday VARCHAR, thursday VARCHAR, friday VARCHAR, saturday VARCHAR, sunday VARCHAR, start_date VARCHAR, end_date VARCHAR, valid_from VARCHAR);
-- 'wk', '1', '1', '1', '1', '1', '0', '0', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '0', '0', '0', '0', '0', '1', '1', '20260918', '20261231', '2026-09-19T173455Z'
-- 'x', '1', '1', '1', '1', '1', '0', '0', '20260920', '20261231', '2026-09-22T020011Z'
-- 'wk', '0', '0', '0', '0', '0', '1', '1', '20260920', '20261231', '2026-09-22T020011Z'
CREATE TABLE dim_calendar_dates_all (service_id VARCHAR, date VARCHAR, exception_type VARCHAR, valid_from VARCHAR);
-- 'x', '20260923', '2', '2026-09-22T020011Z'
-- 'wk', '20260923', '1', '2026-09-22T020011Z'
CREATE TABLE dim_route_all (route_id VARCHAR, agency_id VARCHAR, route_short_name VARCHAR, route_long_name VARCHAR, route_type VARCHAR, valid_from VARCHAR);
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-19T173455Z'
-- 'r_old', '2459', '401', 'Withdrawn route', '700', '2026-09-19T173455Z'
-- 'r_school', '2459', 'S265', 'Kirrawee PS to Kirrawee HS', '712', '2026-09-22T020011Z'
-- 'r_bus', '2459', '400', 'Bondi to Burwood', '700', '2026-09-22T020011Z'
-- 'r_named', '2459', '753', 'Warabrook to Corpus Christi School', '700', '2026-09-22T020011Z'
-- 'r_sw', '7083', 'SW1', 'Bankstown to Sydenham', '700', '2026-09-22T020011Z'
-- 'r_rr', '7051', 'BMT1', 'Trackwork buses', '714', '2026-09-22T020011Z'
CREATE TABLE dim_scheduled_stop_time_all (trip_id VARCHAR, stop_id VARCHAR, stop_sequence INTEGER, arrival_time VARCHAR, departure_time VARCHAR, timepoint VARCHAR, pickup_type VARCHAR, valid_from VARCHAR);
-- 'a1', 's1', 1, '10:00:00', '10:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a1', 's2', 2, '10:10:00', '10:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's1', 1, '10:30:00', '10:30:00', '1', '0', '2026-09-19T173455Z'
-- 'a2', 's2', 2, '10:40:00', '10:40:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's1', 1, '11:00:00', '11:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a3', 's2', 2, '11:10:00', '11:10:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's1', 1, '11:31:00', '11:31:00', '1', '0', '2026-09-19T173455Z'
-- 'a4', 's2', 2, '11:41:00', '11:41:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's1', 1, '12:00:00', '12:00:00', '1', '0', '2026-09-19T173455Z'
-- 'a5', 's2', 2, '12:10:00', '12:10:00', '1', '0', '2026-09-19T173455Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T020011Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T020011Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T020011Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T020011Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T020011Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T020011Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T020011Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T020011Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T020011Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T020011Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T020011Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T020011Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T020011Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T020011Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T020011Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T020011Z'
-- 'k1', 's1', 1, '08:00:00', '08:00:00', '1', '0', '2026-09-22T150000Z'
-- 'k1', 's2', 2, '08:10:00', '08:10:00', '0', '0', '2026-09-22T150000Z'
-- 'k1', 's3', 3, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's1', 1, '08:10:00', '08:10:00', '1', '0', '2026-09-22T150000Z'
-- 'k2', 's2', 2, '08:20:00', '08:20:00', '0', '0', '2026-09-22T150000Z'
-- 'k2', 's3', 3, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's1', 1, '08:20:00', '08:20:00', '1', '0', '2026-09-22T150000Z'
-- 'k3', 's2', 2, '08:30:00', '08:30:00', '0', '1', '2026-09-22T150000Z'
-- 'k3', 's3', 3, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's1', 1, '08:30:00', '08:30:00', '1', '0', '2026-09-22T150000Z'
-- 'k4', 's2', 2, '08:40:00', '08:40:00', '0', '0', '2026-09-22T150000Z'
-- 'k4', 's3', 3, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's1', 1, '08:40:00', '08:40:00', '1', '0', '2026-09-22T150000Z'
-- 'k5', 's2', 2, '08:50:00', '08:50:00', '0', '0', '2026-09-22T150000Z'
-- 'k5', 's3', 3, '09:00:00', '09:00:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's1', 1, '08:45:00', '08:45:00', '1', '0', '2026-09-22T150000Z'
-- 'ko', 's2', 2, '08:55:00', '08:55:00', '0', '0', '2026-09-22T150000Z'
-- 'ko', 's3', 3, '09:05:00', '09:05:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's1', 1, '08:50:00', '08:50:00', '1', '0', '2026-09-22T150000Z'
-- 'kd', 's2', 2, '09:00:00', '09:00:00', '0', '0', '2026-09-22T150000Z'
-- 'kd', 's3', 3, '09:10:00', '09:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's1', 1, '25:10:00', '25:10:00', '1', '0', '2026-09-22T150000Z'
-- 'kn', 's2', 2, '25:20:00', '25:20:00', '0', '0', '2026-09-22T150000Z'
-- 'kn', 's3', 3, '25:45:00', '25:45:00', '1', '0', '2026-09-22T150000Z'
CREATE TABLE dim_trip_all (trip_id VARCHAR, route_id VARCHAR, service_id VARCHAR, direction_id VARCHAR, valid_from VARCHAR);
-- 'a1', 'r_bus', 'wk', '0', '2026-09-19T173455Z'
-- 'a2', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a3', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a4', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 'a5', 'r_bus', 'x', '0', '2026-09-19T173455Z'
-- 't1', 'r_school', 'none', '0', '2026-09-22T020011Z'
-- 't2', 'r_bus', 'none', '0', '2026-09-22T020011Z'
-- 't3', 'r_named', 'none', '0', '2026-09-22T020011Z'
-- 'k1', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k2', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k3', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k4', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'k5', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kd', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'kn', 'r_bus', 'x', '0', '2026-09-22T020011Z'
-- 'ko', 'r_bus', 'wk', '0', '2026-09-22T020011Z'
CREATE TABLE fact_trip (service_date DATE, trip_id VARCHAR, route_id VARCHAR, final_status VARCHAR, canceled_polls INTEGER, first_canceled_at_utc TIMESTAMP WITH TIME ZONE, had_vehicle BOOLEAN);
-- '2026-09-16', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-17', 'a1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-20', 'a2', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k1', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'k2', 'r_bus', 'CANCELED', 50, '2026-09-21 21:00:00+00:00', false
-- '2026-09-22', 'k3', 'r_bus', 'SCHEDULED', 5, '2026-09-21 21:30:00+00:00', true
-- '2026-09-22', 'k5', 'r_bus', 'CANCELED', 30, '2026-09-21 22:45:00+00:00', true
-- '2026-09-22', 'kn', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kd', 'r_bus', 'SCHEDULED', 0, NULL, true
-- '2026-09-22', 'kadd', 'r_bus', 'ADDED', 0, NULL, true
-- '2026-09-23', 'ko', 'r_bus', 'SCHEDULED', 0, NULL, true
-- no column is declared NOT NULL

create or replace macro gtfs_seconds(value) as
    split_part(value, ':', 1)::integer * 3600
    + split_part(value, ':', 2)::integer * 60
    + split_part(value, ':', 3)::integer;

create or replace macro sydney_instant(service_date, seconds) as
    timezone(
        'Australia/Sydney',
        service_date::timestamp + to_seconds(seconds)
    );

create or replace macro trip_instant(service_date, first_seconds, seconds) as
    sydney_instant(service_date, first_seconds)
    + to_seconds(seconds - first_seconds);

create or replace view calendar_exclusion as
select
    unnest(generate_series(
        seed.start_date,
        seed.end_date,
        interval 1 day
    ))::date as day,
    seed.exclusion_type,
    seed.reason
from calendar_exclusion_seed as seed;

create or replace view term_weekday as
select series.day::date as day
from generate_series(
    (select min(day) from calendar_exclusion),
    (select max(day) from calendar_exclusion),
    interval 1 day
) as series(day)
where isodow(series.day::date) between 1 and 5
  and series.day::date not in (select day from calendar_exclusion);

create or replace view dim_route as
select * exclude (valid_from)
from dim_route_all
qualify row_number() over (
    partition by route_id order by valid_from desc
) = 1;

create or replace view dim_trip as
select * exclude (valid_from)
from dim_trip_all
qualify row_number() over (
    partition by trip_id order by valid_from desc
) = 1;

create or replace view ordinary_route as
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name
from dim_route
where route_type = '700'
  and agency_id not in ('7083', '7084');

create or replace view snapshot as
with labels as (
    select distinct valid_from from dim_scheduled_stop_time_all
),
checks as (
    select
        valid_from,
        timezone(
            'UTC', strptime(valid_from, '%Y-%m-%dT%H%M%SZ')
        ) as checked_at_utc
    from labels
)
select
    valid_from,
    checked_at_utc,
    timezone('Australia/Sydney', checked_at_utc)::date as check_date,
    valid_from in (
        select distinct valid_from from dim_trip_all
    ) as has_trips
from checks;

create or replace view service_day as
with days as (
    select distinct service_date
    from fact_trip
    where service_date >= date '2026-09-17'
)
select
    days.service_date,
    coalesce(
        (select max(valid_from) from snapshot
         where check_date <= days.service_date),
        (select min(valid_from) from snapshot)
    ) as stop_time_valid_from,
    coalesce(
        (select max(valid_from) from snapshot
         where has_trips and check_date <= days.service_date),
        (select min(valid_from) from snapshot where has_trips)
    ) as trip_valid_from,
    not exists (
        select 1 from snapshot where check_date <= days.service_date
    ) as timetable_borrowed,
    case
        when days.service_date in (
            select day from calendar_exclusion
            where exclusion_type = 'public_holiday'
        ) then 'public_holiday'
        when isodow(days.service_date) = 6 then 'saturday'
        when isodow(days.service_date) = 7 then 'sunday'
        when days.service_date in (select day from term_weekday)
            then 'term_weekday'
        else 'holiday_weekday'
    end as day_type
from days;

create or replace view active_service as
with weekly as (
    select day.service_date, cal.valid_from, cal.service_id
    from service_day as day
    join dim_calendar_all as cal
      on cal.valid_from = day.trip_valid_from
     and strftime(day.service_date, '%Y%m%d')
         between cal.start_date and cal.end_date
     and '1' = case isodow(day.service_date)
            when 1 then cal.monday
            when 2 then cal.tuesday
            when 3 then cal.wednesday
            when 4 then cal.thursday
            when 5 then cal.friday
            when 6 then cal.saturday
            else cal.sunday
         end
),
exceptions as (
    select day.service_date, ex.valid_from, ex.service_id,
           ex.exception_type
    from service_day as day
    join dim_calendar_dates_all as ex
      on ex.valid_from = day.trip_valid_from
     and ex.date = strftime(day.service_date, '%Y%m%d')
)
(
    select * from weekly
    union
    select service_date, valid_from, service_id
    from exceptions where exception_type = '1'
)
except
select service_date, valid_from, service_id
from exceptions where exception_type = '2';

create or replace view scheduled_trip as
with timetabled as (
    select active.service_date, trip.trip_id
    from active_service as active
    join dim_trip_all as trip
      on trip.valid_from = active.valid_from
     and trip.service_id = active.service_id
),
reported as (
    select fact.service_date, fact.trip_id
    from fact_trip as fact
    join service_day as day using (service_date)
    where exists (
        select 1 from dim_scheduled_stop_time_all as stop_time
        where stop_time.valid_from = day.stop_time_valid_from
          and stop_time.trip_id = fact.trip_id
    )
),
spine as (
    select service_date, trip_id from timetabled
    union
    select service_date, trip_id from reported
)
select
    spine.service_date,
    spine.trip_id,
    trip.route_id,
    trip.direction_id,
    (spine.service_date, spine.trip_id) in (
        select (service_date, trip_id) from timetabled
    ) as is_timetabled
from spine
join dim_trip as trip using (trip_id);

create or replace view scheduled_call as
with calls as (
    select
        trip.service_date,
        trip.trip_id,
        trip.route_id,
        trip.direction_id,
        trip.is_timetabled,
        stop_time.stop_sequence,
        stop_time.stop_id,
        stop_time.timepoint,
        stop_time.pickup_type,
        gtfs_seconds(stop_time.arrival_time) as arrival_s,
        gtfs_seconds(stop_time.departure_time) as departure_s,
        gtfs_seconds(arg_min(stop_time.departure_time, stop_time.stop_sequence)
            over trip_calls) as trip_start_s,
        stop_time.stop_sequence
            = min(stop_time.stop_sequence) over trip_calls
            as is_first_stop,
        stop_time.stop_sequence
            = max(stop_time.stop_sequence) over trip_calls
            as is_last_stop
    from scheduled_trip as trip
    join service_day as day using (service_date)
    join dim_scheduled_stop_time_all as stop_time
      on stop_time.valid_from = day.stop_time_valid_from
     and stop_time.trip_id = trip.trip_id
    window trip_calls as (partition by trip.service_date, trip.trip_id)
)
select
    calls.*,
    not calls.is_last_stop
        and calls.pickup_type is distinct from '1' as is_boarding,
    trip_instant(calls.service_date, calls.trip_start_s, calls.arrival_s)
        as scheduled_arrival_utc,
    trip_instant(calls.service_date, calls.trip_start_s, calls.departure_s)
        as scheduled_departure_utc,
    case when is_boarding then calls.departure_s else calls.arrival_s end
        // 3600 as service_hour
from calls;
```

Test `test_stop_frequency_combines_routes`:

```text
def test_stop_frequency_combines_routes(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Seven departures from s1 in the 08:00 hour."""
    assert rows_of(
        con, 'select n_departures, n_routes from stop_frequency '
        f"where {TUESDAY} and stop_id = 's1' and service_hour = 8",
    ) == [(7, 1)]
```
