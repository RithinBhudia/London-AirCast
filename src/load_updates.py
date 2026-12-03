import duckdb
from transform_readings import get_combined_readings

import logging




def load_updates(conn, updates_path="data/raw/updates", ending="*.json", historical=False):
    # Transform Json files
    updates_df = get_combined_readings(updates_path, ending = ending)

    if updates_df.empty:
        logging.info("No update readings found.")
        return

    # keep track of row order to resolve duplicates
    updates_df["row_order"] = range(len(updates_df))

    # register dataframe in duckdb
    conn.register("duckdb_updates_df", updates_df)

    # number of rows before
    count_before_update = conn.execute("""
SELECT COUNT(*) FROM analytics.readings
""").fetchall()[0][0]



    if historical:
        conflict_action = "DO NOTHING"
    else:
        conflict_action = """
        DO UPDATE SET
            value = EXCLUDED.value,
            is_negative = EXCLUDED.is_negative

        WHERE EXCLUDED.value IS NOT NULL
        AND analytics.readings.value IS DISTINCT FROM EXCLUDED.value
        """


    conn.begin()

    # clean the data as in clean_readings
    try:
        conn.execute(f"""
INSERT INTO analytics.readings(
site_code,
species_code,
timestamp,
value,
is_negative
)

WITH first_readings AS(
SELECT 
NULLIF(TRIM(site_code), '') AS site_code,
NULLIF(TRIM(species_code), '') AS species_code,
TRY_CAST(timestamp AS TIMESTAMP) AS timestamp,
TRY_CAST(value AS DOUBLE) AS value,
row_order

FROM duckdb_updates_df
    ),

    deduplicated AS(

    SELECT
    site_code,
    species_code,
    timestamp,
    value,

    ROW_NUMBER() OVER(
    PARTITION BY 
    site_code,
    species_code,
    timestamp

    ORDER BY (value IS NOT NULL) DESC,
    row_order DESC
    ) AS occurances

    FROM first_readings
    WHERE site_code IS NOT NULL
    AND species_code IS NOT NULL
    AND timestamp IS NOT NULL
    )

    SELECT site_code,
    species_code,
    timestamp,
    value,
    COALESCE(value < 0, FALSE)
    FROM deduplicated
    WHERE occurances = 1

    ON CONFLICT (site_code, species_code, timestamp)
    {conflict_action}
    """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    # 4. Check how many new rows were inserted
    after = conn.execute("""
        SELECT COUNT(*)
        FROM analytics.readings
    """).fetchall()[0][0]

    logging.info("Rows before update: %s", count_before_update)
    logging.info("Rows after update %s:", after)
    logging.info("New rows inserted: %s", after - count_before_update)

# You can test this by running the script twice,
# the second run should give you "New rows inserted: 0".


if __name__ == "__main__":

    conn = duckdb.connect("data/london_aircast.duckdb")

    try:
        load_updates(conn)
    finally:
        conn.close()

