
import streamlit as st
import duckdb
from datetime import datetime, date

import pydeck as pdk
import pandas as pd
from azure.storage.blob import BlobClient

from pathlib import Path
import os
import base64


st.set_page_config(page_title="London AirCast",
                   page_icon="🌍",
                   layout="wide")




# so i can run the app locally as well
@st.cache_resource(ttl= 21600, 
                   show_spinner = "loading latest data...")
def get_database_path():

    try:
        azure_url = st.secrets["AZURE_BLOB_URL"]
    except (KeyError, FileNotFoundError):
        azure_url = None

    if not azure_url:
        return "data/london_aircast.duckdb"

    blob = BlobClient.from_blob_url(azure_url)

    database_path = Path("/tmp/london_aircast.duckdb")
    temporary_path = Path("/tmp/london_aircast.download")

    try:
        with open(temporary_path, "wb") as file:
            blob.download_blob().readinto(file)

        os.replace(temporary_path, database_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return str(database_path)


DB_PATH = get_database_path()



# Shared checkbox state
if "hide_inactive_sidebar" not in st.session_state:
    st.session_state.hide_inactive_sidebar = True

if "hide_inactive_map" not in st.session_state:
    st.session_state.hide_inactive_map = True


def sync_from_sidebar():
    st.session_state.hide_inactive_map = (st.session_state.hide_inactive_sidebar)


def sync_from_map():
    st.session_state.hide_inactive_sidebar = (st.session_state.hide_inactive_map)



# for informational sidebar
def jump_to_date(target_date, target_hour):
    st.session_state["view_date"] = target_date
    st.session_state["view_hour"] = target_hour




st.html("""
<style>


/* reduce spacing in pmap  */
.st-key-aircast_map_panel [data-testid="stVerticalBlock"] {
    gap: 0.5rem !important;
}


@media (min-width: 601px) {
    .st-key-aircast_mobile_map {
        display: none !important;
    }

    .st-key-mobile_legend {
        display: none !important;
    }
}

/* reduce the spacing */
@media (min-width: 601px) {

    /* Reduce spacing between main page elements */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {
        gap: 0.75rem !important;
    }

    /* Reduce spacing around section headings */
    .aircast-section {
        margin-top: 12px !important;
        margin-bottom: 8px !important;
    }

    /* Reduce space below the main title */
    .aircast-hero {
        padding-bottom: 0 !important;
    }
}




/* Reduce spacing between map and disclaimer */
.st-key-aircast_desktop_map,
.st-key-aircast_mobile_map {
    margin-bottom: 0 !important;
}



.st-key-desktop_legend {
    display: block;
}

.st-key-mobile_legend {
    display: none !important;
}

@media (max-width: 600px) {
    .st-key-desktop_legend {
        display: none !important;
    }

    .st-key-mobile_legend {
        display: block !important;
    }
}



/* mobile formatting */
@media (max-width: 600px) {

    

    /* Reduce vertical spacing */
    .stMainBlockContainer [data-testid="stVerticalBlock"] {
        gap: 0.5rem !important;
    }

    /* Reduce space below title */
    .aircast-hero {
        padding-bottom: 0 !important;
    }

    /* Reduce spacing around headings */
    .aircast-section {
        margin-top: 8px !important;
        margin-bottom: 6px !important;
    }


    /* Reduce page boader spacing */
    .stMainBlockContainer {
        padding-left: 0.7rem;
        padding-right: 0.7rem;
        padding-top: 4rem !important;
    }

    /* title */
    .aircast-title {
        font-size: 28px !important;
        letter-spacing: -1px !important;
    }

    /* subtitle */
    .aircast-subtitle {
        font-size: 13px !important;
    }


    /* headings */
    .aircast-section-title {
        font-size: 20px !important;
    }

    /* KPI values */
    [data-testid="stMetricValue"] {
        font-size: 22px !important;
    }

    /* KPI labels */
    [data-testid="stMetricLabel"] {
        font-size: 12px !important;
    }

    /* captions */
    [data-testid="stCaptionContainer"] {
        font-size: 11px !important;
    }
}



/* Hide mobile map on desktop */
.st-key-aircast_mobile_map {
    display: none;
}



@media (max-width: 600px) {
    /* hide desktop map on phones */
    .st-key-aircast_desktop_map {
        display: none !important;
    }

    /* show mobile map */
    .st-key-aircast_mobile_map {
        display: block !important;
    }
}



</style>
""")






def section_heading(title, subtitle=None):
    st.html(
        f"""
        <div class="aircast-section" style="margin-top: 16px; margin-bottom: 12px;">
            <h2 style="
                font-size: clamp(20px, 4vw, 28px);

                color: #F5F5F4;
                margin-bottom: 0.5px;
            ">
                {title}
            </h2>
            <div class="aircast-section-title" style="
                height: 3px;
                width: 100%;
                max-width: 750px;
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
        """
    )





def get_marker_color(value):
    if value < 20:
        return "#22c55e"
    elif value < 40:
        return "#eab308"
    else:
        return "#ef4444"

    



# Connect to your existing analytics database
with duckdb.connect(DB_PATH, read_only=True) as conn:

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

latest_display = latest_timestamp.strftime("%d %b %Y, %H:%M GMT")



st.html("""
<style>


.aircast-title {
    font-size: clamp(32px, 6vw, 56px);
    font-weight: 750;
    letter-spacing: -1.5px;
    line-height: 1.15;
    margin-top: 0;
    margin-bottom: 0;
}

.aircast-subtitle {
    font-size: clamp(14px, 2vw, 17px);
    color: #A9B1BA;
    margin-top: 8px;
}

.aircast-hero {
    padding: 0 !important;
}

.aircast-hero h1,
.aircast-hero p {
    margin-top: 0 !important;
}

.aircast-hero h1 {
    margin-bottom: 8px !important;
}

.aircast-hero .aircast-eyebrow {
    margin-bottom: 12px !important;
}

.aircast-hero .aircast-subtitle {
    margin-bottom: 0 !important;
}


</style>




""")



st.html(f"""
<div class="aircast-hero">

    <p class="aircast-eyebrow" style="
        color: #A9B1BA;
        font-size: 11px;
        letter-spacing: 1.5px;
        font-weight: 600;
    ">
        LONDON AIR QUALITY INTELLIGENCE
    </p>

    <h1 class="aircast-title">
        London <span style="color: #FBBF24;">Air</span>Cast
    </h1>


    <p class="aircast-subtitle">
        Explore hourly NO₂ concentrations across London's monitoring
        network, compare stations and investigate historical trends.
    </p>



<div style="
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 12px;
">

    <span style="
        background: #203329;
        color: #86EFAC;
        font-size: 12px;
        font-weight: 600;
        padding: 5px 11px;
        border-radius: 999px;
    ">
        ● Data available
    </span>

    <span style="
        color: #A9B1BA;
        font-size: 12px;
    ">
        Latest reading: {latest_display}
    </span>

</div>


</div>
""")





with st.sidebar:

    st.header("Explore air quality")
    st.caption("Choose a historical date and hour.")


    hide_inactive = st.checkbox("Hide inactive stations",
                                key = "hide_inactive_sidebar",
                                on_change = sync_from_sidebar)



    # important dates to explore in the sidebar
    selected_date = st.date_input("Select a date",
                                  value = latest_timestamp.date(),
                                  key = "view_date")

    selected_hour = st.slider("Hour (GMT)",
                              min_value = 0,
                              max_value = 23,
                              value =int(latest_timestamp.hour),key="view_hour")

    with st.expander("📅 Notable Dates to Explore"):

        st.caption("Explore NO₂ measurements around major events and celebrations in London.")

        st.button("🔥 Bonfire Night · 5 Nov 2026 · 22:00",
                  on_click = jump_to_date,
                  args = (date(2026, 11, 5), 22))

        st.button("🧨 Fireworks Weekend · 7 Nov 2026 · 20:00",
                  on_click = jump_to_date,
                  args =(date(2026, 11, 7), 20))

        st.button("🪔 Diwali · 8 Nov 2026 · 19:00",
                  on_click = jump_to_date,
            args=(date(2026, 11, 8), 19))

        st.caption("Suggested times for exploration; elevated NO₂ levels are not guaranteed.")






selected_timestamp = datetime.combine(selected_date,datetime.min.time()
                                      ).replace(hour=selected_hour)





with duckdb.connect(DB_PATH, read_only=True) as conn:

    selected_readings = conn.execute("""
    SELECT
    s.site_code, s.site_name,
    s.latitude, s.longitude,
    s.date_closed,

    r.timestamp,
    r.value

    FROM analytics.sites AS s
    LEFT JOIN analytics.readings AS r
    ON s.site_code = r.site_code

    AND r.species_code = 'NO2'
    AND r.timestamp = ?

    WHERE s.latitude IS NOT NULL

    AND s.longitude IS NOT NULL



    AND (
    ? = FALSE
    OR s.date_closed IS NULL
    OR CAST(s.date_closed AS DATE) >= CURRENT_DATE)

    """, [selected_timestamp, hide_inactive]).df()





# Prepare valid measurements
valid_readings = selected_readings[selected_readings["value"].notna()& (selected_readings["value"] >= 0)].copy()

valid_readings["color"] = valid_readings["value"].apply(get_marker_color)


# Station selector in sidebar
with st.sidebar:
    st.divider()

    site_names = dict(zip(latest_readings["site_code"],
                          latest_readings["site_name"]))

    selected_site = st.selectbox("Monitoring station",
                                 latest_readings["site_code"].tolist(),
                                 format_func=lambda code: f"{code} — {site_names[code]}")




# Retrieve historical data
with duckdb.connect(DB_PATH, read_only=True) as conn:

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

# KPI calculations
reporting = len(valid_readings)
total = len(selected_readings)
coverage = reporting / total if total > 0 else 0

average = valid_readings["value"].mean()
highest = valid_readings["value"].max()

average_text = f"{average:.1f}" if reporting else "N/A"
highest_text = f"{highest:.1f}" if reporting else "N/A"

# KPI cards
st.html("""
<style>
/* dont show mobile cards on desktop */
.aircast-mobile-kpis {
    display: none;
}

@media (max-width: 600px) {
    /* dont show desktop cards on phones */
    .st-key-aircast_desktop_kpis {
        display: none !important;
    }

    /* show all three cards in on wrow */
    .aircast-mobile-kpis {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 6px;
        width: 100%;
    }

    .aircast-mobile-card {
        min-width: 0;
        padding: 10px 6px;
        border: 1px solid #374151;
        border-radius: 10px;
        text-align: center;
    }

    .aircast-mobile-label {
        color: #A9B1BA;
        font-size: 11px;
        white-space: nowrap;
    }

    .aircast-mobile-value {
        color: #F5F5F4;
        font-size: 20px;
        font-weight: 700;
        margin-top: 5px;
    }

    /* yellow middle card*/
    .aircast-mobile-card:nth-child(2) .aircast-mobile-value {
        color: #FBBF24;
    }

    .aircast-mobile-note {
        color: #A9B1BA;
        font-size: 10px;
        margin-top: 3px;
    }
}
</style>
""")



# desktop KPI cards
with st.container(key="aircast_desktop_kpis"):

    st.html("""
    <style>
    .desktop-kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
    }

    .desktop-kpi-card {
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        align-items: center;
        min-height: 150px;
        min-width: 0;
        padding: 16px 12px;
        border: 1px solid #374151;
        border-radius: 12px;
        text-align: center;
        box-sizing: border-box;
    }

    .desktop-kpi-label {
        color: #A9B1BA;
        font-size: 16px;
    }

    .desktop-kpi-value {
        color: #F5F5F4;
        font-size: 34px;
        font-weight: 700;
    }

    /* yellow the middle card */
    .desktop-kpi-card:nth-child(2) .desktop-kpi-value {
        color: #FBBF24;
    }


    .desktop-kpi-note {
        color: #A9B1BA;
        font-size: 14px;
    }
    </style>
    """)

    st.html(f"""
    <div class="desktop-kpi-grid">

        <div class="desktop-kpi-card">
            <div class="desktop-kpi-label">Reporting Stations</div>
            <div class="desktop-kpi-value">{reporting}/{total}</div>
            <div class="desktop-kpi-note">{coverage:.0%} coverage</div>
        </div>

        <div class="desktop-kpi-card">
            <div class="desktop-kpi-label">Average NO₂</div>
            <div class="desktop-kpi-value">{average_text}</div>
            <div class="desktop-kpi-note">µg/m³</div>
        </div>

        <div class="desktop-kpi-card">
            <div class="desktop-kpi-label">Highest NO₂</div>
            <div class="desktop-kpi-value">{highest_text}</div>
            <div class="desktop-kpi-note">µg/m³</div>
        </div>

    </div>
    """)



# Mobile KPI cards
st.html(f"""
<div class="aircast-mobile-kpis">

    <div class="aircast-mobile-card">
        <div class="aircast-mobile-label">Stations</div>
        <div class="aircast-mobile-value">{reporting}/{total}</div>
        <div class="aircast-mobile-note">{coverage:.0%} coverage</div>
    </div>

    <div class="aircast-mobile-card">
        <div class="aircast-mobile-label">Avg NO₂</div>
        <div class="aircast-mobile-value">{average_text}</div>
        <div class="aircast-mobile-note">µg/m³</div>
    </div>

    <div class="aircast-mobile-card">
        <div class="aircast-mobile-label">Max NO₂</div>
        <div class="aircast-mobile-value">{highest_text}</div>
        <div class="aircast-mobile-note">µg/m³</div>
    </div>

</div>
""")







section_heading("London Monitoring Map")

with st.container(border=True, key="aircast_map_panel"):

    left, right = st.columns([1.5, 3], vertical_alignment="center")

    with left:
        hide_inactive = st.checkbox("Hide inactive stations",
                                    key = "hide_inactive_map",
                                    help = "Hide monitoring stations that have closed.",
                                    on_change = sync_from_map)

    with right:
        with st.container(key="desktop_legend"):
            st.html("""
            <div style="text-align:right; font-size:11px; color:#A9B1BA;">
                🟢 Below 20 &nbsp;|&nbsp;
                🟡 20–39.9 &nbsp;|&nbsp;
                🔴 40+ &nbsp;|&nbsp;
                ⚪ No reading (µg/m³)
            </div>
            """)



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

        # make the station markers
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

        
        # smaller station markers for mobile
        mobile_layer = pdk.Layer("ScatterplotLayer",
                                 data=map_data,
                                 get_position="[longitude, latitude]",
                                 get_fill_color="rgb",
                                 get_radius=100,
                                 radius_min_pixels=4,
                                 pickable=True,
                                 auto_highlight=True,
                                 stroked=True,
                                 get_line_color=[255, 255, 255],
                                 line_width_min_pixels=1)


        # Create the map
        deck = pdk.Deck(layers=[layer],
                        initial_view_state=pdk.ViewState(latitude=51.5074,
                                                         longitude=-0.1278,
                                                         zoom=9.5),
                                                         map_style=None,
                        tooltip={"text": "{site_name}\nNO₂: {value} µg/m³"})

        

        # Mobile map - starts more zoomed out
        mobile_deck = pdk.Deck(layers=[mobile_layer],
                               initial_view_state=pdk.ViewState(latitude=51.5074,
                                                                longitude=-0.1138,
                                                                zoom=8.65),
                               map_style=None,
                               tooltip={"text": "{site_name}\nNO₂: {value} µg/m³"})






        ## Display the map
        with st.container(key = "aircast_desktop_map"):
            st.pydeck_chart(deck,
                            height = 500,
                            width = "stretch",
                            key = "desktop_map")
            st.html("""
            <div style="
                margin-top: 0;
                margin-bottom: 0;
                color: #A9B1BA;
                font-size: 12px;
                line-height: 1.4;
            ">
                Colour bands are illustrative and do not represent
                official UK health-risk categories.
            </div>
            """)


        # phone map
        with st.container(key = "aircast_mobile_map"):
            st.pydeck_chart(mobile_deck,
                            height = 300,
                            width = "stretch",
                            key = "mobile_map")

            st.caption(
        "🟢 Below 20 | 🟡 20–39.9 | 🔴 40+ | ⚪ No reading (µg/m³)"
    )




    else:
        st.info("No valid readings for this hour.")



section_heading('Historical <span style="color:#C58B21;">NO₂</span> Trends',
                f"Hourly NO₂ concentrations | Station: {selected_site}")

# show smaller chart on phones
st.html("""
<style>
.st-key-aircast_mobile_trends {
    display: none;
}

@media (max-width: 600px) {
    .st-key-aircast_desktop_trends {
        display: none !important;
    }

    .st-key-aircast_mobile_trends {
        display: block !important;
    }
}
</style>
""")

with st.container(border=True):

    if not history.empty:

        #  hourly measurements for desktop
        with st.container(key="aircast_desktop_trends"):
            st.caption(f"Selected station: {selected_site}")

            st.line_chart(history,
                    x="timestamp",
                    y="value",
                    height=350,
                    x_label="Time (GMT)",
                    y_label="NO₂ (µg/m³)")

        # daily averages for mobile
        with st.container(key="aircast_mobile_trends"):

            daily_history = (history.assign(day=history["timestamp"].dt.floor("D"))
                .groupby("day", as_index=False)["value"]
                .mean())

            st.caption(f"Station: {selected_site} | Daily average (µg/m³)")

            st.line_chart(daily_history,
                          x="day",
                          y="value",
                          height=220,
                          x_label="",
                          y_label="",
                          color="#FBBF24")

        st.caption("Based on the latest 1,000 valid hourly measurements")

    else:
        st.info("No historical measurements found.")






with st.expander("View hourly station data"):

    st.dataframe(selected_readings[["site_name", "timestamp", "value"]],  hide_index=True)




st.divider()

st.caption("""
London AirCast | Data: London Air Quality Network (LAQN) | Built with Python, DuckDB & Streamlit

Hourly NO₂ measurements across London's monitoring stations. Missing and negative readings are excluded. Colour bands are illustrative and do not represent official UK health-risk categories.

[View on GitHub](https://github.com/RithinBhudia/London-AirCast)
""")
