# London AirCast
**Pollution levels are not static. They change from street to street, hour to hour, and year to year.**

*London AirCast* is an end-to-end data engineering project that collects, processes and analyses historical air quality data across London using the London Air Quality Network (LAQN) API.

Through an interactive Streamlit dashboard, users can explore how nitrogen dioxide (NO₂) concentrations vary across monitoring stations and over time, identifying historical trends and differences in air quality across London.

🌍 **[Live Dashboard](https://london-aircast.streamlit.app/)** 🌍

> **Project Status:** complete — automated data pipeline, cloud storage, workflow orchestration, containerisation and interactive dashboard.


## Features

### Data Pipeline

- **API Extraction:** Retrieves hourly NO₂ measurements and monitoring station metadata from the London Air Quality Network (LAQN) API.

- **Data Transformation:** Uses Python and pandas to clean and standardise raw JSON data into structured datasets.

- **Database Management:** Uses DuckDB with separate staging and analytics schemas for data processing.

- **Incremental Loading:** Retrieves new readings, updates existing measurements and prevents duplicates.

### Data Quality & Automation

- **Data Validation:** Checks station references, coordinates, monitoring dates, missing values and negative concentrations.

- **Workflow Orchestration:** Uses Prefect to schedule and manage automated pipeline runs, with retries, logging and failure monitoring.

- **Automated Testing:** Uses pytest to verify data transformations and incremental loading.

### Cloud Infrastructure & CI/CD

- **Cloud Storage:** Integrates Azure Blob Storage to store raw historical data and incremental updates.

- **Containerisation:** Uses Docker and Docker Compose to package the application and its dependencies into a reproducible environment.

- **CI/CD:** Uses GitHub Actions to automate testing, validate code changes and support deployment workflows.

### Visualisation & Analytics

- **Interactive Dashboard:** Provides a Streamlit dashboard with an interactive London map, hourly NO₂ measurements, station comparisons and historical pollution trends.


## Data Architure
```text
                     Prefect
           Scheduling | Retries | Logs
                        │
                        ▼
              Python Data Pipeline
                        │
                        ▼
                     LAQN API
                        │
                        ▼
                Raw JSON Files
                  │          │
                  │          └────► Azure Blob Storage
                  ▼
              Python / pandas
              Transformation
                        │
                        ▼
                      DuckDB
                Staging / Analytics
             Incremental Upserts
              Data Validation
                        │
                        ▼
              Streamlit + PyDeck
             Interactive Dashboard
                 (Dockerised)


   GitHub Actions + pytest
   Automated Testing & Deployment
```





## Technologies & Tools

| Technology | Purpose |
|---|---|
| Python | API extraction, data processing and pipeline development |
| pandas | Data transformation and cleaning |
| SQL / DuckDB | Database management, incremental loading and analytics |
| Streamlit / PyDeck | Interactive dashboard, geospatial visualisation and historical trends |
| pytest | Automated testing and data validation |
| GitHub Actions | CI/CD, automated testing and deployment |
| Docker / Docker Compose | Application containerisation and reproducible environments |
| Prefect | Workflow orchestration, scheduling, retries and monitoring |
| Azure Blob Storage | Cloud storage for historical readings and incremental updates |
 





## Repository Structure

```text
london-aircast/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   ├── raw/
│   │   ├── readings/
│   │   │   └── *.json
│   │   └── updates/
│   │       └── *.json
│   │
│   └── london_aircast.duckdb
│
├── exploration/
│   ├── date_distribution.py
│   ├── inspect_api.py
│   └── monitoring_site_operating_periods.py
│
├── sql/
│   ├── 01_create_staging.sql
│   ├── 02_profile_readings.sql
│   ├── 02_profile_site_species.sql
│   ├── 02_profile_sites.sql
│   ├── 03_clean_readings.sql
│   ├── 03_clean_site_species.sql
│   └── 03_clean_sites.sql
│
├── src/
│   ├── azure_storage.py
│   ├── explore_api.py
│   ├── extract_readings.py
│   ├── load_readings.py
│   ├── load_site_species.py
│   ├── load_sites.py
│   ├── load_updates.py
│   ├── logging_config.py
│   ├── prefect_flow.py
│   ├── run_pipeline.py
│   ├── setup_database.py
│   ├── transform_readings.py
│   ├── transform_site_species.py
│   ├── transform_sites.py
│   ├── update_readings.py
│   └── validate_data.py
│
├── tests/
│   ├── test_load_updates.py
│   └── test_transform_readings.py
│
├── .dockerignore
├── .gitattributes
├── .gitignore
├── Dockerfile
├── compose.yaml
├── app.py
├── requirements.txt
└── README.md
```



## API Endpoints Used

London-AirCast retrieves air quality measurements and monitoring station metadata from the London Air Quality Network (LAQN) API.

**Base URL:** `https://api.erg.ic.ac.uk/AirQuality`

| Endpoint | Purpose |
|---|---|
| `/Information/MonitoringSites/GroupName=London/Json` | Retrieves London monitoring station details, including locations and operating dates. |
| `/Information/MonitoringSiteSpecies/GroupName=London/Json` | Retrieves pollutants monitored at each station and their measurement periods. |
| `/Information/Species/Json` | Retrieves pollutant metadata and descriptions. |
| `/Data/SiteSpecies/.../Json` | Retrieves historical hourly NO₂ measurements for a specified station and date range. |

### Example: Hourly NO₂ Measurements

The following endpoint retrieves NO₂ readings from monitoring station `MY1` for January 2026:

```text id="hshb0j"
https://api.erg.ic.ac.uk/AirQuality/Data/SiteSpecies/SiteCode=MY1/SpeciesCode=NO2/StartDate=2026-01-01/EndDate=2026-02-01/Json
```

The extraction pipeline constructs these URLs using station codes, pollutant codes and date ranges.

Historical extraction uses monthly date windows, while incremental updates retrieve newer measurements based on timestamps already stored in DuckDB.

**API Documentation:** https://api.erg.ic.ac.uk/AirQuality/help

**LAQN website:** https://www.londonair.org.uk/

