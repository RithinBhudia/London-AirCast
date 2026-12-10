
# ============================================================
# Extract Historical Readings
# ============================================================
#
# This file creates:
# - Monthly NO2 JSON files for eligible London monitoring stations
# - Files stored in data/raw/readings/
#
# This file uses:
# - Live London Air Quality Network (LAQN) API
# - data/raw/site_species.json (station monitoring periods)
#
# This script:
# - Identifies stations that measured NO2 from January 2024 onwards
# - Downloads hourly NO2 readings month by month
# - Skips months outside each station's monitoring period
# - Skips files that have already been downloaded
# - Validates API responses before saving JSON files
#
# Functions created:
# - parse_date(): Converts API date strings into Python dates
# - get_no2_periods(): Finds NO2 monitoring periods for each station
# - monthly_periods(): Generates monthly date ranges
# - fetch_readings(): Retrieves readings from the LAQN API
# - main(): Coordinates the extraction and saves JSON files
#
# ============================================================

from pathlib import Path
import json
import requests
from datetime import date

import time

# Readded HR1 beacue I live there
sites = ["MY1", "BG1", # The originals
         "HR1", "BL0", "HK6", "HG1", "HG4", "LH0", "BX1", "GN5",
         "CR9", "WAC", "LB4", "WAA", "HI0"]
species = ["NO2"]



START_DATE = date(2024,1,1)
end_year = 2026



ROOT_URL = "https://api.erg.ic.ac.uk/AirQuality"

# create readings folder in data
readings_dir = Path("data/raw/readings")
readings_dir.mkdir(parents = True, exist_ok = True)


# Convert dates from LAQN data
def parse_date(value, default):
    if not value:
        return default
    return date.fromisoformat(str(value)[:10])

def get_no2_periods():

    with open("data/raw/site_species.json", "r") as file:
        data = json.load(file)

    stations = data["Sites"]["Site"]

    if isinstance(stations, dict):
        stations = [stations]

    site_periods = {}

    for station in stations:

        site_code = station["@SiteCode"]
        species_list = station.get("Species") or []

        if isinstance(species_list, dict):
            species_list = [species_list]

        for species in species_list:

            if species.get("@SpeciesCode") != "NO2":
                continue

            started = parse_date(
                species.get("@DateMeasurementStarted"),
                START_DATE
            )

            finished = parse_date(
                species.get("@DateMeasurementFinished"),
                date.max
            )

            # Ignore periods outside 2024 onwards
            if finished < START_DATE:
                continue

            if started > date.today():
                continue

            site_periods.setdefault(site_code, []).append(
                (started, finished)
            )

    return site_periods

def monthly_periods():

    current = START_DATE

    while current <= date.today():

        if current.month == 12:
            next_month = date(current.year + 1, 1, 1)
        else:
            next_month = date(current.year, current.month + 1, 1)

        yield current, next_month

        current = next_month










# move function to the outside
def fetch_readings(site_code, species_code, start_date, end_date):
    url = ROOT_URL + f"/Data/SiteSpecies/SiteCode={site_code}/SpeciesCode={species_code}/StartDate={start_date}/EndDate={end_date}/Json"

    # get request to url
    response = requests.get(url, timeout = (30, 90))

    # error:
    response.raise_for_status()
    # check file is json
    return response.json()




def main():
    site_periods = get_no2_periods()

    print(f"Found {len(site_periods)} eligible NO2 stations")

    failures = 0

    for site, monitoring_periods in sorted(site_periods.items()):

        print(f"Processing station: {site}")

        for month_start, month_end in monthly_periods():

            # Only download months overlapping monitoring periods
            overlaps = any(started < month_end and finished >= month_start
                           for started, finished in monitoring_periods)

            if not overlaps:
                continue

            file_path = (readings_dir / f"{site}_NO2_{month_start:%Y-%m}.json")

            # Keep existing historical files
            if file_path.exists():
                continue

            try:
                response = fetch_readings(site,
                                          "NO2",
                                          str(month_start),
                                          str(month_end))

                raw_data = response.get("RawAQData")

                if not isinstance(raw_data, dict):
                    print(f"No data: {file_path.name}")
                    continue

                readings = raw_data.get("Data")

                if isinstance(readings, dict):
                    readings = [readings]
                    raw_data["Data"] = readings

                if not isinstance(readings, list) or not readings:
                    print(f"No readings: {file_path.name}")
                    continue

                with open(file_path, "w") as file:
                    json.dump(response, file)

                print(f"Downloaded: {file_path.name}")

                time.sleep(0.2)

            except (requests.RequestException, ValueError, TypeError) as error:
                failures += 1
                print(f"Failed: {file_path.name} - {error}")

    print(f"Historical extraction complete. Failed requests: {failures}")



if __name__ == "__main__":
    main()