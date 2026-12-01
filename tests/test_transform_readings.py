from src.transform_readings import get_combined_readings
import json


def test_transform_readings(tmp_path):

    # sample API response:
    sample_data = {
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

    file_path = tmp_path / "MY1_NO2.json"

    with open(file_path, "w") as file:
        json.dump(sample_data, file)

        # run the transformation:
    df = get_combined_readings(tmp_path)

    #checks

    assert len(df) == 2

    assert set(df.columns) == {"timestamp",
                               "value",
                               "site_code",
                               "species_code"}

    assert df["site_code"].iloc[0] == "MY1"
    assert df["species_code"].iloc[0] == "NO2"
    assert df["timestamp"].iloc[0] == "2025-01-01 10:00:00"
    assert df["value"].iloc[0] == "25.4"
    assert df["value"].iloc[1] == "30.2"

def test_empty_folder(tmp_path):

    df = get_combined_readings(tmp_path)

    assert df.empty

    assert set(df.columns) == {"timestamp",
                               "value",
                               "site_code",
                               "species_code"}
