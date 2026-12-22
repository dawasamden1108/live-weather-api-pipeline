# Live Weather API Data Pipeline (`live-weather-api-pipeline`)

An automated, end-to-end **Data Engineering pipeline** that extracts live hourly weather data from the **Open-Meteo REST API**, flattens nested JSON using Python, performs **incremental watermark loading** into **SQL Server (`weather_api_dw`)**, logs every run to an audit table, and runs automatically on a schedule via **Windows Task Scheduler**.

---

## Architecture & Workflow

```text
Open-Meteo REST API (JSON)
        │
        ▼
Python Extraction (src/extract_weather.py)
  • requests + pandas JSON flattening
        │
        ▼
Incremental Loader (src/load_weather_dw.py)
  • Watermarking (MAX observation_time per city)
  • Zero-duplicate inserts + Audit Logging
        │
        ▼
SQL Server (weather_api_dw)
  • dbo.weather_observations (Fact Table)
  • dbo.pipeline_audit_log (Run Telemetry)
  • Analytical Views (vw_daily_weather_summary, vw_latest_city_weather, vw_pipeline_health)
        │
        ▲
Windows Task Scheduler (run_pipeline.bat — runs hourly)
```

---

## Project Structure

```text
live-weather-api-pipeline/
├── images/
│   ├── audit_log_result.png       # Verification of incremental load & audit logging
│   └── views_result.png           # Verification of analytical SQL views
├── logs/                          # Local runtime logs (ignored by Git)
├── sql/
│   ├── 01_init_weather_db.sql     # Database, fact table & audit log DDL
│   └── 02_analytical_views.sql    # BI-ready analytical SQL views
├── src/
│   ├── extract_weather.py         # REST API extraction & JSON flattening
│   └── load_weather_dw.py         # Incremental SQL Server loader & logger
├── .gitignore
├── run_pipeline.bat               # Windows Task Scheduler runner script
└── README.md
```

---

## Tech Stack

- **Language:** Python 3.13 (`requests`, `pandas`, `sqlalchemy`, `pyodbc`)
- **Data Source:** [Open-Meteo Weather API](https://open-meteo.com/) (Live REST API, no API key required)
- **Database:** Microsoft SQL Server / SSMS (`weather_api_dw`)
- **Orchestration:** Windows Task Scheduler (`run_pipeline.bat`)
- **Version Control:** Git & GitHub (Conventional Commits)

---

## Verification Results

### 1. Incremental Loading & Pipeline Audit Log
Running the pipeline twice back-to-back demonstrates watermark filtering in action:
- **Run 1 (`run_id = 1`):** Fetched **285** rows, inserted **285** rows (`SUCCESS`).
- **Run 2 (`run_id = 2`):** Fetched **285** rows, inserted **0** rows (`SUCCESS`, zero duplicates).

![Audit Log and Row Count Verification](images/audit_log_result.png)

### 2. Analytical SQL Views
Summary of latest city observations (`vw_latest_city_weather`), daily weather aggregates (`vw_daily_weather_summary`), and overall pipeline health (`vw_pipeline_health`):

![Analytical SQL Views Verification](images/views_result.png)

---

## How to Run Locally

1. Clone the repository:
   ```powershell
   git clone https://github.com/dawasamden1108/live-weather-api-pipeline.git
   cd live-weather-api-pipeline
   ```
2. Install dependencies:
   ```powershell
   pip install requests pandas sqlalchemy pyodbc python-dotenv
   ```
3. Run `sql/01_init_weather_db.sql` and `sql/02_analytical_views.sql` in SSMS.
4. Execute the pipeline:
   ```powershell
   python src/load_weather_dw.py
   ```
5. *(Optional)* Update the Python path in `run_pipeline.bat` and schedule it hourly in **Windows Task Scheduler**.