# London AirCast
Pollution levels are not static. They change from street to street, hour to hour, and year to year.

London-AirCast is an end-to-end data engineering project that collects, processes and analyses historical air quality data across London using the London Air Quality Network (LAQN) API.

The project aims to make pollution patterns easier to explore through an interactive Streamlit dashboard, allowing users to visualise how nitrogen dioxide (NO₂) concentrations vary across monitoring stations and over time.

> **Project Status:** I am planning to containerise the pipeline using Docker, to orchestrate workflows with Prefect, to integrate Azure Blob Storage and automate testing and deployment through GitHub Actions CI/CD.

### Features

- **API Extraction:** Retrieves hourly NO₂ measurements and monitoring station metadata from the LAQN API.

- **Data Transformation:** Uses Python and pandas to standardise raw JSON data into structured datasets.

- **Database Management:** Uses DuckDB with separate staging and analytics schemas for data processing.

- **Incremental Loading:** Retrieves new readings and updates existing measurements while preventing duplicates.

- **Data Validation:** Checks station references, coordinates, monitoring dates, missing values and negative concentrations.

- **Automated Testing:** Uses pytest to test data transformations and incremental loading, with GitHub Actions for CI.

- **Interactive Dashboard:** Streamlit interface under development for exploring historical pollution measurements.



## Technologies & Tools

| Technology | Purpose | Status |
|---|---|---|
| Python | API extraction and data processing | Implemented |
| pandas | Data transformation and cleaning | Implemented |
| SQL / DuckDB | Database management and analytics | Implemented |
| Streamlit | Interactive dashboard and visualisation | In Development |
| pytest | Automated testing and data validation | Implemented |
| GitHub Actions | Continuous integration and automated testing | Implemented |
| Docker | Application containerisation | Planned |
| Prefect | Workflow orchestration and scheduling | Planned |
| Microsoft Azure | Cloud storage and infrastructure | Planned |
| CI/CD | Automated testing and deployment | Partially Implemented |
 



### Repository structure (Needs to be updated)

```text
london-aircast/
│
├── data/
│   ├── raw/
│   │   ├── readings/
│   │   │   └── *.json
│   │   ├── site_species.json
│   │   ├── sites.json
│   │   └── species.json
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
│   └── 02_profile_readings.sql
│
├── src/
│   ├── explore_api.py
│   ├── extract_readings.py
│   ├── load_staging.py
│   ├── setup_database.py
│   └── transform_readings.py
│
├── .gitignore
│
└── README.md
```

### Source
The project uses data from the London Air Quality Network (LAQN), operated by the Environmental Research Group at Imperial Collage London.

**API documentation:**
https://api.erg.ic.ac.uk/AirQuality/help

**LAQN website:**
https://www.londonair.org.uk/

### AIP endpoints used
...


### Folder descriptions
**data/**:
Contains API responses and the local DuckDB database.

**exploration/**:
Contains scripts used to explore the API.

**src/**:
Contains the Python scripts used to extract, transform and load data.

**sql/**:
Contains SQL scripts for setting up the database, data profiling and further transformations.