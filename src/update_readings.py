# incramental script

import duckdb
from datetime import datetime, timedelta, timezone
from extract_readings import fetch_readings
from pathlib import Path
import json

import logging

from azure_storage import upload_raw_file


def get_latest_timestamps(conn):
    ans = conn.execute("""
SELECT r.site_code,
r.species_code,
MAX(timestamp) AS latest_timestamp

FROM analytics.readings r

JOIN analytics.sites s
ON r.site_code = s.site_code

WHERE r.species_code = 'NO2'
AND (
s.date_closed IS NULL
OR s.date_closed >= CURRENT_DATE
)




GROUP BY r.site_code, r.species_code
""").fetchall()
    
    return ans


def get_extraction_dates(conn):
    latest_readings = get_latest_timestamps(conn)

    updating_periods = []

    for site_code, species_code, latest_timestamp in latest_readings:
        start_date = latest_timestamp.date() - timedelta(days = 2)

        end_date = datetime.now(timezone.utc).date() + timedelta(days = 1)

        logging.info(
            "getting%s %s readings from %s to %s",
            site_code,
            species_code,
            start_date,
            end_date
        )

        updating_periods.append([site_code, species_code, start_date, end_date])

    return updating_periods





ROOT_URL = "https://api.erg.ic.ac.uk/AirQuality"

updating_readings_dir = Path("data/raw/updates")
updating_readings_dir.mkdir(parents = True, exist_ok = True)


def update_readings(conn):
    updating_readings = get_extraction_dates(conn)

    for updating_reading in updating_readings:
        response = fetch_readings(updating_reading[0], updating_reading[1],updating_reading[2],updating_reading[3])

        extraction_time = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

        file_path = updating_readings_dir/f"{updating_reading[0]}_{updating_reading[1]}_{extraction_time}.json"

        if file_path.exists():
            logging.info("File already exists, skipping: %s", file_path.name)
            continue

        with open(file_path, "w") as file:
            json.dump(response, file)

            

        logging.info("Saved update file: %s", file_path.name)

        # Upload the saved JSON file to Azure
        upload_raw_file(file_path, folder="updates")




if __name__ == "__main__":
    conn = duckdb.connect("data/london_aircast.duckdb")

    try:
        update_readings(conn)
    finally:
        conn.close()