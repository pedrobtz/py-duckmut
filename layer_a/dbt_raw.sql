-- The dbt project's landing tables, empty: dbt reads the column types of a
-- unit test's inputs from them. Types as declared in the project's
-- ingest/sources/*.py, and only the columns its models read.
CREATE SCHEMA raw;
CREATE TABLE raw.owid_co2 (
    country VARCHAR, iso_code VARCHAR, year BIGINT, co2 DOUBLE, co2_per_capita DOUBLE,
    co2_per_gdp DOUBLE, share_global_co2 DOUBLE, coal_co2 DOUBLE, oil_co2 DOUBLE, gas_co2 DOUBLE,
    consumption_co2 DOUBLE, consumption_co2_per_capita DOUBLE, trade_co2 DOUBLE,
    trade_co2_share DOUBLE, cumulative_co2 DOUBLE, share_global_cumulative_co2 DOUBLE,
    _dlt_load_id VARCHAR
);
CREATE TABLE raw.owid_energy (
    country VARCHAR, iso_code VARCHAR, year BIGINT, primary_energy_consumption DOUBLE,
    renewables_share_energy DOUBLE, fossil_share_energy DOUBLE, energy_per_capita DOUBLE,
    energy_per_gdp DOUBLE, electricity_generation DOUBLE, carbon_intensity_elec DOUBLE,
    low_carbon_share_elec DOUBLE, renewables_share_elec DOUBLE, solar_share_elec DOUBLE,
    wind_share_elec DOUBLE, nuclear_share_elec DOUBLE, coal_share_elec DOUBLE,
    gas_share_elec DOUBLE, _dlt_load_id VARCHAR
);
CREATE TABLE raw.wb_country (
    id VARCHAR, iso2_code VARCHAR, name VARCHAR, region__value VARCHAR,
    income_level__value VARCHAR, capital_city VARCHAR, longitude VARCHAR, latitude VARCHAR,
    _dlt_load_id VARCHAR
);
CREATE TABLE raw.wb_wdi (
    indicator VARCHAR, country_code VARCHAR, country_iso3 VARCHAR, year BIGINT, value DOUBLE,
    _dlt_load_id VARCHAR
);
CREATE TABLE raw.eu_elec_prices (
    geo VARCHAR, period VARCHAR, year BIGINT, price_eur_kwh DOUBLE, _dlt_load_id VARCHAR
);
CREATE TABLE raw.ecb_fx_rates (
    rate_date DATE, base_currency VARCHAR, quote_currency VARCHAR, rate DOUBLE,
    _dlt_load_id VARCHAR
);
CREATE TABLE raw.om_weather_daily (
    country_iso3 VARCHAR, weather_date DATE, grid_latitude DOUBLE, grid_longitude DOUBLE,
    elevation_m DOUBLE, temperature_2m_mean DOUBLE, temperature_2m_max DOUBLE,
    temperature_2m_min DOUBLE, precipitation_sum DOUBLE, wind_speed_10m_max DOUBLE,
    shortwave_radiation_sum DOUBLE, _dlt_load_id VARCHAR
);
CREATE TABLE raw.retail_invoice_lines (
    invoice VARCHAR, line_number BIGINT, stock_code VARCHAR, description VARCHAR,
    quantity BIGINT, invoice_ts TIMESTAMP, invoice_month VARCHAR, unit_price DOUBLE,
    customer_id VARCHAR, country VARCHAR, sheet_name VARCHAR, _dlt_load_id VARCHAR
);
