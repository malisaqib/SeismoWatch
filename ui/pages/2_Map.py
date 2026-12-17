from html import escape
from math import sqrt

import folium
import streamlit as st
from api import get
from components import SEVERITY_COLORS, show_errors, start_page
from streamlit_folium import st_folium

PAKISTAN_CENTER = [30.4, 69.4]
SMALLEST_CIRCLE = 6
PEOPLE_PER_SIZE_STEP = 900  # a circle's area grows with the number of people


def popup_text(location):
    # Names are typed in by users, so escape them before they go into HTML.
    return (
        f"<b>{escape(location['disaster_name'])}</b><br>"
        f"{escape(location['tehsil'])}, {escape(location['district'])}<br>"
        f"{location['affected_population']:,} people affected<br>"
        f"Severity: {location['severity_level']}<br>"
        f"Disaster: {location['status']}. Place: {location['location_status']}"
    )


def build_map(locations):
    area_map = folium.Map(PAKISTAN_CENTER, zoom_start=5, tiles="OpenStreetMap")
    for location in locations:
        color = SEVERITY_COLORS[location["severity_level"]]
        folium.CircleMarker(
            [location["latitude"], location["longitude"]],
            radius=SMALLEST_CIRCLE + sqrt(location["affected_population"] / PEOPLE_PER_SIZE_STEP),
            color=color,
            fill_color=color,
            fill_opacity=0.5,
            tooltip=escape(f"{location['tehsil']}: {location['severity_level']}"),
            popup=folium.Popup(popup_text(location), max_width=280),
        ).add_to(area_map)
    return area_map


start_page("Map", "Every affected place. Larger circles mean more people. Click one for details.")
with show_errors():
    choice = st.segmented_control(
        "Disaster status", ["All", "Active", "Recovery", "Closed"], default="All"
    )
    places = get("/locations", status=None if choice in (None, "All") else choice)
    st.markdown(
        "  ".join(
            f"<span style='color:{color}'>&#9679;</span> {severity}&nbsp;&nbsp;"
            for severity, color in SEVERITY_COLORS.items()
        ),
        unsafe_allow_html=True,
    )
    if not places:
        st.info("No places match this status.")
    st_folium(build_map(places), width="stretch", height=560, returned_objects=[])
