import logging
import os
from datetime import datetime
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text

from extract_weather import extract_all_weather

# Ensure logs directory exists and configure file + console logging
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("logs/pipeline.log"),
        logging.StreamHandler(),
    ],
)

PIPELINE_NAME = "open_meteo_weather_pipeline"
SERVER = r"DAZAI\SQLEXPRESS"
DATABASE = "weather_api_dw"


def get_engine():
    """Creates a SQLAlchemy engine for SQL Server using Windows Authentication."""
    odbc_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        "Trusted_Connection=yes;"
    )
    connection_url = f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"
    return create_engine(connection_url)


def get_watermarks(engine) -> dict:
    """Fetches the latest observation_time already loaded per city."""
    query = text("""
        SELECT city, MAX(observation_time) AS max_time
        FROM dbo.weather_observations
        GROUP BY city;
    """)
    with engine.connect() as conn:
        rows = conn.execute(query).fetchall()
    return {row.city: pd.to_datetime(row.max_time) for row in rows}


def filter_new_rows(df: pd.DataFrame, watermarks: dict) -> pd.DataFrame:
    """Keeps only rows strictly newer than each city's watermark."""
    if not watermarks:
        return df.copy()

    def is_new(row):
        last_time = watermarks.get(row["city"])
        return True if last_time is None else row["observation_time"] > last_time

    return df[df.apply(is_new, axis=1)].copy()


def log_audit_run(engine, started_at, status, rows_fetched, rows_inserted, error_message=None):
    """Inserts a run summary record into dbo.pipeline_audit_log."""
    insert_sql = text("""
        INSERT INTO dbo.pipeline_audit_log
            (pipeline_name, run_started_at, run_finished_at, status, rows_fetched, rows_inserted, error_message)
        VALUES
            (:pipeline_name, :started_at, :finished_at, :status, :rows_fetched, :rows_inserted, :error_message);
    """)
    with engine.begin() as conn:
        conn.execute(insert_sql, {
            "pipeline_name": PIPELINE_NAME,
            "started_at": started_at,
            "finished_at": datetime.utcnow(),
            "status": status,
            "rows_fetched": int(rows_fetched),
            "rows_inserted": int(rows_inserted),
            "error_message": str(error_message)[:500] if error_message else None,
        })


def run_pipeline():
    started_at = datetime.utcnow()
    rows_fetched = 0
    rows_inserted = 0
    engine = get_engine()

    try:
        logging.info("Starting weather API ETL pipeline...")

        # 1. Extract
        df_all = extract_all_weather()
        rows_fetched = len(df_all)
        logging.info(f"Extracted {rows_fetched} total rows from Open-Meteo API.")

        # 2. Incremental filter (Watermarking)
        watermarks = get_watermarks(engine)
        df_new = filter_new_rows(df_all, watermarks)
        rows_inserted = len(df_new)

        if rows_inserted == 0:
            logging.info("No new observations to insert. Database is already up to date.")
        else:
            # 3. Load new rows into SQL Server
            df_new.to_sql(
                name="weather_observations",
                schema="dbo",
                con=engine,
                if_exists="append",
                index=False,
            )
            logging.info(f"Inserted {rows_inserted} new rows into dbo.weather_observations.")

        # 4. Audit log (SUCCESS)
        log_audit_run(engine, started_at, "SUCCESS", rows_fetched, rows_inserted)
        logging.info("Pipeline completed successfully.")

    except Exception as exc:
        logging.error(f"Pipeline failed: {exc}")
        try:
            log_audit_run(engine, started_at, "FAILED", rows_fetched, 0, error_message=exc)
        except Exception as audit_exc:
            logging.error(f"Could not write to audit log: {audit_exc}")
        raise


if __name__ == "__main__":
    run_pipeline()