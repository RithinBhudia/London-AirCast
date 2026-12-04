
import streamlit as st
import duckdb
from datetime import datetime

import pydeck as pdk


st.set_page_config(page_title="London AirCast",
                   page_icon="🌍",
                   layout="wide")




st.html("""
<div style="padding: 8px 0 20px 0;">

    <p style="
        color: #A9B1BA;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 2px;
        margin-bottom: 10px;
    ">
        LONDON AIR QUALITY INTELLIGENCE
    </p>

    <h1 style="
        color: #F5F5F4;
        font-size: 56px;
        font-weight: 750;
        letter-spacing: -2px;
        line-height: 1.1;
        margin: 0;
    ">
        London <span style="color: #FBBF24;">Air</span>Cast
    </h1>


    <p style="
        color: #A9B1BA;
        font-size: 17px;
        margin: 0;
    ">
        Explore London's historical air quality.
    </p>

</div>
""")





def section_heading(title, subtitle=None):
    st.markdown(
        f"""
        <div style="margin-top: 28px; margin-bottom: 14px;">
            <h2 style="
                font-size: 28px;
                color: #F5F5F4;
                margin-bottom: 0.5px;
            ">
                {title}
            </h2>
            <div style="
                height: 3px;
                width: 750px;
                background: linear-gradient(
                    90deg,
                    #FBBF24 0%,
                    #66512F 55%,
                    #15191E 100%
                );
                border-radius: 999px;
                margin-bottom: 10px;
            "></div>
            {f'<p style="color:#A1A1AA; margin-top:0;">{subtitle}</p>' if subtitle else ''}
        </div>
        """,
        unsafe_allow_html=True
    )





def get_marker_color(value):
    if value < 20:
        return "#22c55e"
    elif value < 40:
        return "#eab308"
    else:
        return "#ef4444"

    



# Connect to your existing analytics database
with duckdb.connect("data/london_aircast.duckdb",
                    read_only=True) as conn:

    # Get the latest valid NO2 measurement for each station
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


latest_readings["color"] = latest_readings["value"].apply(get_marker_color)


if latest_readings.empty:
    st.error("No valid NO₂ readings available.")
    st.stop()


latest_timestamp = latest_readings["timestamp"].max()








with st.sidebar:

    st.header("Explore air quality")
    st.caption("Choose a historical date and hour.")

    selected_date = st.date_input("Select a date",
                                  value=latest_timestamp.date())

    selected_hour = st.slider("Hour (GMT)",
                              min_value=0,
                              max_value=23,
                              value=int(latest_timestamp.hour))

selected_timestamp = datetime.combine(selected_date,datetime.min.time()
                                      ).replace(hour=selected_hour)









with duckdb.connect("data/london_aircast.duckdb",
                    read_only=True
                    ) as conn:

    selected_readings = conn.execute("""
    SELECT
    s.site_code, s.site_name,
    s.latitude, s.longitude,

    r.timestamp,
    r.value

    FROM analytics.sites AS s
    LEFT JOIN analytics.readings AS r
    ON s.site_code = r.site_code

    AND r.species_code = 'NO2'
    AND r.timestamp = ?

    WHERE s.latitude IS NOT NULL

    AND s.longitude IS NOT NULL

    """, [selected_timestamp]).df()












# Prepare valid measurements
valid_readings = selected_readings[selected_readings["value"].notna()& (selected_readings["value"] >= 0)].copy()

valid_readings["color"] = valid_readings["value"].apply(get_marker_color)


# Station selector in sidebar
with st.sidebar:
    st.divider()

    selected_site = st.selectbox("Monitoring station",
                                 latest_readings["site_code"].tolist())


# Retrieve historical data
with duckdb.connect("data/london_aircast.duckdb",
                    read_only=True
                    ) as conn:

    history = conn.execute("""
    SELECT timestamp, value

    FROM analytics.readings

    WHERE site_code = ?

    AND species_code = 'NO2'
    AND value IS NOT NULL
    AND value >= 0

    ORDER BY timestamp DESC
    LIMIT 1000
    """, [selected_site]).df()

history = history.sort_values("timestamp")




section_heading("Air Quality Overview",
                f"NO₂ measurements | {selected_timestamp:%d %B %Y, %H:00} GMT")


## KPI cards:

col1, col2, col3 = st.columns(3, gap = "medium")

with col1:
    reporting = len(valid_readings)
    total = len(selected_readings)
    coverage = reporting / total if total > 0 else 0

    with st.container(border=True, height=130):
        st.metric("Reporting stations",
                  f"{reporting}/{total}",
                  delta = f"{coverage:.0%} coverage",
                  delta_color = "off",
                  delta_arrow = "off")


with col2:
    average = valid_readings["value"].mean()

    with st.container(border = True, height = 130):
        st.metric("Average NO₂ (µg/m³)",
                  f"{average:.1f}" if not valid_readings.empty else "N/A",
                  border = False)


with col3:
    highest = valid_readings["value"].max()

    with st.container(border = True, height = 130):
        st.metric("Highest NO₂ (µg/m³)",
                  f"{highest:.1f}" if not valid_readings.empty else "N/A",
                  border = False)





section_heading("London Monitoring Map")

with st.container(border = True):

    # Include all stations, even those without measurements
    map_data = selected_readings.copy()

    # Grey markers for missing measurements
    map_data["color"] = "#64748B"

    # Identify stations with valid measurements
    has_reading = (map_data["value"].notna()& (map_data["value"] >= 0))

    # Apply pollution colours where readings exist
    map_data.loc[has_reading, "color"] = (map_data.loc[has_reading, "value"]
                                          .apply(get_marker_color))

    # Text to display when hovering over with mouse
    map_data["no2_display"] = "No valid reading"


    map_data.loc[has_reading, "no2_display"] = (map_data.loc[has_reading, "value"]
                                                .apply(lambda value: f"{value:.1f} µg/m³")
    )






    if not map_data.empty:


        map_data["rgb"] = map_data["color"].apply(lambda c: list(bytes.fromhex(c[1:])))

        # Create the station markers
        layer = pdk.Layer("ScatterplotLayer",
                          data=map_data,
                          get_position="[longitude, latitude]",
                          get_fill_color="rgb",
                          get_radius=200,
                          radius_min_pixels=8,
                          pickable=True,
                          auto_highlight=True,
                          stroked=True,
                          get_line_color=[255, 255, 255],
                          line_width_min_pixels=2)

        # Create the map
        deck = pdk.Deck(layers=[layer],
                        initial_view_state=pdk.ViewState(latitude=51.5074,
                                                         longitude=-0.1278,
                                                         zoom=10.5),
                                                         map_style=None,
                        tooltip={"text": "{site_name}\nNO₂: {value} µg/m³"})

        # Display the map
        st.pydeck_chart(deck, height=600, width="stretch")









    else:
        st.info("No valid readings for this hour.")

    st.caption("🟢 Below 20  |  🟡 20–39.9  |  🔴 40+ µg/m³  |  ⚪ No valid reading")

    st.caption("Colour bands are illustrative and do not represent official UK health-risk categories.")


section_heading('Historical <span style="color:#C58B21;">NO₂</span> Trends',
                f"Hourly NO₂ concentrations | Station: {selected_site}")

with st.container(border=True):

    st.caption(f"Selected station: {selected_site}")

    if not history.empty:
        st.line_chart(history, 
                      x="timestamp",
                      y="value",
                      height=350,
                      x_label="Time (GMT)",
                      y_label="NO₂ (µg/m³)")
    else:
        st.info("No historical measurements found.")

    st.caption("Showing the latest 1,000 valid measurements")





with st.expander("View hourly station data"):

    st.dataframe(
        selected_readings[
            ["site_name", "timestamp", "value"]
        ],
        hide_index=True
    )



st.divider()

st.caption("London AirCast | "
           "Data source: London Air Quality Network (LAQN)")
