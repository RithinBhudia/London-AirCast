from pathlib import Path
import json
import pytest
import duckdb

from src.load_updates import load_updates
from src.transform_readings import get_combined_readings




@pytest.fixture
def test_db():

    conn = duckdb.connect(":memory:")

    conn.execute("""
CREATE SCHEMA analytics;

CREATE TABLE analytics.readings(
site_code VARCHAR,
species_code VARCHAR,
timestamp TIMESTAMP,
value DOUBLE,
is_negative BOOLEAN,

PRIMARY KEY (site_code, species_code, timestamp)

);
""")

    yield conn

    conn.close()





def test_insert_new_readings(test_db, tmp_path):
    sample_1 = {
        "RawAQData": {
            "@SiteCode": "MY1",
            "@SpeciesCode": "NO2",
            "Data": [
                {
                    "@MeasurementDateGMT": "2025-01-01 10:00:00",
                    "@Value": "25.4"
                },
                {
                    "@MeasurementDateGMT": "2025-01-01 11:00:00",
                    "@Value": "30.2"
                }
            ]
        }
    }

    file_path = tmp_path / "MY1_NO2_test.json"

    with open(file_path, "w") as file:
        json.dump(sample_1, file)

    load_updates(test_db, tmp_path)

    values = test_db.execute("""
SELECT value
FROM analytics.readings

WHERE site_code = 'MY1'
ORDER BY timestamp
""").fetchall()

    assert values == [(25.4,), (30.2,)]





    # prevent duplicate records
def test_duplicate_records(test_db, tmp_path):
    sample_1 = {
            "RawAQData": {
                "@SiteCode": "MY1",
                "@SpeciesCode": "NO2",
                "Data": [
                    {
                        "@MeasurementDateGMT": "2025-01-01 10:00:00",
                        "@Value": "25.4"
                    },
                    {
                        "@MeasurementDateGMT": "2025-01-01 11:00:00",
                        "@Value": "30.2"
                    }
                ]
            }
        }

    file_path = tmp_path / "duplicate.json"

    with open(file_path, "w") as file:
        json.dump(sample_1, file)

    # load the same readings twice
    load_updates(test_db, tmp_path)
    load_updates(test_db, tmp_path)

    rows = test_db.execute("""
SELECT site_code,
species_code,
timestamp,
COUNT(*) AS occurances

FROM analytics.readings
GROUP BY site_code, species_code, timestamp
HAVING occurances > 1
""").fetchall()

    # rows should be empty
    assert rows == []




# check if it updates missing measurements correctly
# check if it preserves valid measurements if invalid ones are inserted after
# check that readings with invalid timestamps are not included

# nOTE TO SELF: SEPERATE OUT THESE THREE CHECKS AT SOMEPOINT (I am feeling lazy right now)
def test_update_missing_measurements_and_more(test_db,tmp_path):
    test_db.execute("""
INSERT INTO analytics.readings(
site_code,
species_code,
timestamp,
value,
is_negative
)

VALUES(
'MY1',
'NO2',
'2025-01-01 10:00:00',
NULL,
FALSE
),
(
'MY1',
'NO2',
'2025-01-01 11:00:00',
30.2,
FALSE
)

""")

    sample_1 = {
            "RawAQData": {
                "@SiteCode": "MY1",
                "@SpeciesCode": "NO2",
                "Data": [
                    {
                        "@MeasurementDateGMT": "2025-01-01 10:00:00",
                        "@Value": "25.4"
                    },
                    {
                        "@MeasurementDateGMT": "2025-01-01 11:00:00",
                        "@Value": "something silly here"
                    },
                    {
                        "@MeasurementDateGMT": "invalid time here",
                        "@Value": "32.6"
                    }
                ]
            }
        }

    file_path = tmp_path/ "test_missing_measurement.json"

    with open(file_path, "w") as file:
        json.dump(sample_1, file)

    load_updates(test_db, tmp_path)

    values = test_db.execute("""
SELECT value

FROM analytics.readings

WHERE site_code = 'MY1'
ORDER BY timestamp
""").fetchall()

    assert values == [(25.4,), (30.2,)]


    # check that readings with invalid timestamps are not included
    rows = test_db.execute("""
SELECT site_code, species_code, timestamp,
COUNT(*) AS occurances

FROM analytics.readings

GROUP BY site_code, species_code, timestamp

HAVING occurances > 1
ORDER BY timestamp
""").fetchall()

    assert rows == []

