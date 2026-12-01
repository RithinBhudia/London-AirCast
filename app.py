
import streamlit as st
import duckdb
from datetime import datetime



st.set_page_config(page_title="London AirCast",
                   page_icon="🌍",
                   layout="wide")

st.title("London AirCast")
st.write("Explore London's historical air quality.")



# Connect to the existing analytics database
with duckdb.connect("data/london_aircast.duckdb",
                    read_only=True) as conn:

    # Get latest valid NO2 measurement for each station
    latest_readings = conn.execute("""
    SELECT
    s.site_code, s.site_name,
    s.latitude, s.longitude,
    r.timestamp,
    r.value

    FROM analytics.readings AS r

    INNER JOIN analytics.sites AS s
    ON r.site_code = s.site_code
    WHERE r.species_code = 'NO2'

    AND r.value IS NOT NULL
    AND r.value >= 0
    AND s.latitude IS NOT NULL
    AND s.longitude IS NOT NULL

    QUALIFY ROW_NUMBER() OVER (
    PARTITION BY r.site_code
    ORDER BY r.timestamp DESC) = 1
    """).df()


if latest_readings.empty:
    st.error("No valid NO₂ readings available.")
    st.stop()


latest_timestamp = latest_readings["timestamp"].max()







st.header("Explore air quality")
st.caption("Choose a historical date and hour.")

selected_date = st.date_input("Select a date",
                                  value=latest_timestamp.date())

selected_hour = st.slider("Hour (GMT)",
                          min_value=0,
                          max_value=23,
                          value=int(latest_timestamp.hour))








