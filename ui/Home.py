"""SeismoWatch home page. Start it with: streamlit run ui/Home.py"""

import streamlit as st
from api import get
from components import show_errors, start_page, table

start_page("SeismoWatch", "Disaster response coordination and aid tracking for Pakistan.")

with show_errors():
    open_disasters = [row for row in get("/disasters") if row["status"] != "Closed"]
    open_ids = {row["disaster_id"] for row in open_disasters}
    places = [row for row in get("/locations") if row["disaster_id"] in open_ids]

    disasters_column, places_column, people_column = st.columns(3)
    disasters_column.metric("Open disasters", len(open_disasters))
    places_column.metric("Places affected", len(places))
    people_column.metric("People affected", f"{sum(row['affected_population'] for row in places):,}")

    st.subheader("Open disasters")
    table(
        open_disasters,
        {
            "disaster_name": "Disaster",
            "disaster_type": "Type",
            "severity_level": "Severity",
            "status": "Status",
            "declaration_date": "Declared",
            "projected_end_date": "Expected end",
        },
        "No open disasters. Declare one on the Disasters page.",
    )
