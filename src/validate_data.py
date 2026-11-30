# Create reusable functions to make checks that will run automatically
# after analytics tables are updated.

import duckdb
from pathlib import Path
import logging


# after load_updates
def check_no_duplicates(conn):
    duplicates = conn.execute("""
SELECT site_code,
species_code,
timestamp,
COUNT(*) AS occurances

FROM analytics.readings

GROUP BY site_code,
species_code,
timestamp

HAVING occurances > 1
""").fetchall()

    if duplicates:
        raise ValueError(f"found {len(duplicates)} duplicates.")

    print("PASS: No duplicates found")



def check_no_missing_keys(conn):
    rows = conn.execute("""
SELECT site_code,
species_code,
timestamp

FROM analytics.readings

WHERE site_code IS NULL
OR species_code IS NULL
OR timestamp IS NUlL
""").fetchall()

    if rows:
        raise ValueError(f"found {len(rows)} with missing key(s).")

    print("PASS: No rows with missing keys")




# check every reading is associated with a site in the sites api.
def check_valid_sites(conn):
    rows = conn.execute("""
SELECT DISTINCT r.site_code

FROM analytics.readings AS r
LEFT JOIN analytics.sites AS s
ON r.site_code = s.site_code
WHERE s.site_code IS NULL
""").fetchall()

    if rows:
        raise ValueError(f"found {len(rows)} sites not in analytics.sites")

    print(f"PASS: All sites in readings found in sites.")




# check for valid coordinates in sites
def check_valid_coordinates(conn):
    rows = conn.execute("""
SELECT site_code, latitude, longitude

FROM analytics.sites

WHERE latitude IS NULL

OR longitude IS NULL
OR latitude NOT BETWEEN -90 AND 90
OR longitude NOT BETWEEN -180 AND 180

""").fetchall()

    if rows:
        raise ValueError(f"{len(rows)} sites have invalid coordinates.")
    else:
        print("PASS: All sites have valid coordinates.")



# check for valid dates in site_species
def check_valid_dates(conn):
    rows = conn.execute("""
SELECT site_code, species_code,
date_measurement_start, date_measurement_end

FROM analytics.site_species

WHERE date_measurement_end < date_measurement_start
""").fetchall()

    if rows:
        raise ValueError(f"{len(rows)} sites-species pairs have invalid coordinates.")


    rows = conn.execute("""
SELECT site_code
FROM analytics.sites

WHERE date_closed < date_opened
""").fetchall()

    if rows:
        raise ValueError(
            f"{len(rows)} sites have invalid operating dates."
        )

    print("PASS: All sites have valid measurement dates.")



# check how many missing and negative conecentrations there are
def check_concentrations(conn):
    rows = conn.execute("""
SELECT 
site_code,
COUNT(*) AS total_readings,
COUNT(*) FILTER (WHERE value IS NULL) AS missing_values,
COUNT(*) FILTER (WHERE value < 0) AS negative_values

FROM analytics.readings

GROUP BY site_code

""").fetchall()

    for site_code, total, missing, negative in rows:
        print()
        print(f"Site: {site_code}")
        print(f"Total readings: {total}")
        print(f"Missing concentrations: {missing}")
        print(f"Negative concentrations: {negative}")
        print()






def validate_data(conn):

    logging.info("Starting data validation")

    check_no_duplicates(conn)
    check_no_missing_keys(conn)
    check_valid_sites(conn)
    check_valid_coordinates(conn)
    check_valid_dates(conn)
    check_concentrations(conn)

    logging.info("Data validation completed")






if __name__ == "__main__":

    conn = duckdb.connect("data/london_aircast.duckdb")

    try:
        validate_data(conn)

    finally:
        conn.close()
