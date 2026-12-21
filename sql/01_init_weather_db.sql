-- 1. Create a dedicated isolated database
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'weather_api_dw')
BEGIN
    CREATE DATABASE weather_api_dw;
END
GO

USE weather_api_dw;
GO

-- 2. Main Fact Table: Stores hourly live weather observations per city
DROP TABLE IF EXISTS dbo.weather_observations;
CREATE TABLE dbo.weather_observations (
    observation_id        INT IDENTITY(1,1) PRIMARY KEY,
    city                  VARCHAR(100) NOT NULL,
    latitude              DECIMAL(8,4) NOT NULL,
    longitude             DECIMAL(8,4) NOT NULL,
    observation_time      DATETIME2 NOT NULL,
    temperature_c         DECIMAL(5,2),
    relative_humidity_pct INT,
    wind_speed_kmh        DECIMAL(6,2),
    precipitation_mm      DECIMAL(6,2),
    ingested_at           DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    -- Prevents duplicate rows for the same city + hour
    CONSTRAINT UQ_city_obs_time UNIQUE (city, observation_time)
);
GO

-- 3. Pipeline Audit Log Table: Tracks every automated run
DROP TABLE IF EXISTS dbo.pipeline_audit_log;
CREATE TABLE dbo.pipeline_audit_log (
    run_id                INT IDENTITY(1,1) PRIMARY KEY,
    pipeline_name         VARCHAR(100) NOT NULL,
    run_started_at        DATETIME2 NOT NULL,
    run_finished_at       DATETIME2 NULL,
    status                VARCHAR(20) NOT NULL, -- 'SUCCESS' or 'FAILED'
    rows_fetched          INT NOT NULL DEFAULT 0,
    rows_inserted         INT NOT NULL DEFAULT 0,
    error_message         VARCHAR(500) NULL
);
GO

-- 4. Verify tables exist
SELECT name AS table_name FROM sys.tables;