USE weather_api_dw;
GO

-- 1. Daily Weather Summary per City
CREATE OR ALTER VIEW dbo.vw_daily_weather_summary AS
SELECT
    city,
    CAST(observation_time AS DATE) AS observation_date,
    COUNT(*) AS hourly_readings,
    ROUND(AVG(temperature_c), 2) AS avg_temp_c,
    MIN(temperature_c) AS min_temp_c,
    MAX(temperature_c) AS max_temp_c,
    ROUND(AVG(relative_humidity_pct), 1) AS avg_humidity_pct,
    ROUND(MAX(wind_speed_kmh), 2) AS max_wind_speed_kmh,
    ROUND(SUM(precipitation_mm), 2) AS total_precipitation_mm
FROM dbo.weather_observations
GROUP BY city, CAST(observation_time AS DATE);
GO

-- 2. Latest Observation per City (Dashboard Snapshot)
CREATE OR ALTER VIEW dbo.vw_latest_city_weather AS
WITH ranked AS (
    SELECT
        city,
        observation_time,
        temperature_c,
        relative_humidity_pct,
        wind_speed_kmh,
        precipitation_mm,
        ROW_NUMBER() OVER (PARTITION BY city ORDER BY observation_time DESC) AS rn
    FROM dbo.weather_observations
)
SELECT
    city,
    observation_time AS latest_observation_utc,
    temperature_c,
    relative_humidity_pct,
    wind_speed_kmh,
    precipitation_mm
FROM ranked
WHERE rn = 1;
GO

-- 3. Pipeline Health & Audit Summary
CREATE OR ALTER VIEW dbo.vw_pipeline_health AS
SELECT
    pipeline_name,
    COUNT(*) AS total_runs,
    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) AS successful_runs,
    SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_runs,
    SUM(rows_inserted) AS total_rows_inserted,
    MAX(run_finished_at) AS last_run_utc
FROM dbo.pipeline_audit_log
GROUP BY pipeline_name;
GO

-- Verify all views
SELECT * FROM dbo.vw_latest_city_weather ORDER BY city;
SELECT * FROM dbo.vw_daily_weather_summary ORDER BY observation_date DESC, city;
SELECT * FROM dbo.vw_pipeline_health;