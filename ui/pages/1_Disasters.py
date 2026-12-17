from datetime import date, timedelta

import streamlit as st
from api import ApiError, get, patch, post
from components import SEVERITIES, saved, show_errors, start_page, table

STATUSES = ["Active", "Recovery", "Closed"]
PROVINCES = ["Punjab", "Sindh", "KP", "Balochistan", "GB", "AJK", "ICT"]
CAMP_STATUSES = ["Open", "Full", "Closed"]
LOCATION_STATUSES = ["Active", "Cleared"]
DEFAULT_RESPONSE_DAYS = 90


def location_fields():
    """The inputs for one affected place, for use inside a form."""
    left, right = st.columns(2)
    return {
        "province": left.selectbox("Province", PROVINCES),
        "district": right.text_input("District", max_chars=100).strip(),
        "tehsil": left.text_input("Tehsil", max_chars=100).strip(),
        "affected_population": right.number_input("People affected", min_value=0, step=100),
        "latitude": left.number_input("Latitude", 23.0, 38.0, 30.0, format="%.6f"),
        "longitude": right.number_input("Longitude", 60.0, 78.0, 70.0, format="%.6f"),
    }


def place_name(location):
    return f"{location['tehsil']}, {location['district']}"


def show_impact(disaster_id):
    try:
        impact = get(f"/disasters/{disaster_id}/impact")
    except ApiError as error:
        st.info(f"Impact totals are not available. {error}")
        return
    totals = {
        "People affected": "affected_population",
        "Places": "location_count",
        "Camps": "camp_count",
        "Households registered": "registered_households",
        "People registered": "registered_people",
        "Units given out": "units_distributed",
        "Organizations": "active_organizations",
        "Field teams": "active_field_teams",
    }
    columns = st.columns(4)
    for position, (label, field) in enumerate(totals.items()):
        columns[position % 4].metric(label, f"{impact[field]:,}")


def edit_disaster_form(disaster):
    with st.form(f"edit_{disaster['disaster_id']}"):
        severity = st.selectbox(
            "Severity", SEVERITIES, index=SEVERITIES.index(disaster["severity_level"])
        )
        status = st.selectbox("Status", STATUSES, index=STATUSES.index(disaster["status"]))
        actual_end = disaster["actual_end_date"]
        ended_on = st.date_input(
            "Ended on (leave empty while it is open)",
            value=date.fromisoformat(actual_end) if actual_end else None,
        )
        description = st.text_area("Description", disaster["description"] or "")
        if st.form_submit_button("Save changes"):
            changes = {
                "severity_level": severity,
                "status": status,
                "actual_end_date": ended_on.isoformat() if ended_on else None,
                "description": description.strip() or None,
            }
            with show_errors():
                patch(f"/disasters/{disaster['disaster_id']}", changes)
                saved("Disaster updated.")


def add_location_form(disaster_id):
    with st.form(f"location_{disaster_id}"):
        location = location_fields()
        if st.form_submit_button("Add place"):
            if not (location["district"] and location["tehsil"]):
                st.error("Enter the district and tehsil.")
                return
            with show_errors():
                post(f"/disasters/{disaster_id}/locations", location)
                saved(f"{place_name(location)} added.")


def edit_location_form(locations):
    location = st.selectbox("Place", locations, format_func=place_name, key="edit_place")
    location_id = location["location_id"]
    with st.form(f"edit_location_{location_id}"):
        population = st.number_input(
            "People affected", min_value=0, step=100, value=location["affected_population"]
        )
        status = st.selectbox(
            "Status",
            LOCATION_STATUSES,
            index=LOCATION_STATUSES.index(location["location_status"]),
        )
        if st.form_submit_button("Save place"):
            with show_errors():
                changes = {"affected_population": population, "location_status": status}
                patch(f"/locations/{location_id}", changes)
                saved(f"{place_name(location)} updated.")


def add_camp_form(locations):
    location = st.selectbox("Place", locations, format_func=place_name, key="camp_place")
    location_id = location["location_id"]
    next_number = max((camp["camp_no"] for camp in location["camps"]), default=0) + 1
    with st.form(f"camp_{location_id}"):
        camp_no = st.number_input("Camp number", min_value=1, step=1, value=next_number)
        name = st.text_input("Camp name", max_chars=200).strip()
        capacity = st.number_input("Capacity (people)", min_value=1, step=50, value=500)
        if st.form_submit_button("Add camp"):
            if not name:
                st.error("Enter the camp name.")
                return
            with show_errors():
                camp = {"camp_no": camp_no, "camp_name": name, "capacity": capacity}
                post(f"/locations/{location_id}/camps", camp)
                saved(f"{name} added.")


def edit_camp_form(camps):
    if not camps:
        st.info("There are no camps to update yet.")
        return
    camp = st.selectbox("Camp", camps, format_func=lambda row: row["camp_name"])
    path = f"/locations/{camp['location_id']}/camps/{camp['camp_no']}"
    with st.form(path):
        status = st.selectbox(
            "Status", CAMP_STATUSES, index=CAMP_STATUSES.index(camp["camp_status"])
        )
        capacity = st.number_input(
            "Capacity (people)", min_value=1, step=50, value=camp["capacity"]
        )
        if st.form_submit_button("Save camp"):
            with show_errors():
                patch(path, {"camp_status": status, "capacity": capacity})
                saved(f"{camp['camp_name']} updated.")


def show_disaster(disaster_id):
    disaster = get(f"/disasters/{disaster_id}")
    locations = disaster["locations"]
    camps = [
        {**camp, "place": place_name(location)}
        for location in locations
        for camp in location["camps"]
    ]

    ended = f", ended {disaster['actual_end_date']}" if disaster["actual_end_date"] else ""
    st.write(
        f"**{disaster['severity_level']}** {disaster['disaster_type'].lower()}, "
        f"**{disaster['status'].lower()}**. Declared {disaster['declaration_date']}, "
        f"expected to end {disaster['projected_end_date']}{ended}."
    )
    if disaster["description"]:
        st.write(disaster["description"])
    show_impact(disaster_id)

    st.subheader("Affected places")
    table(
        locations,
        {
            "province": "Province",
            "district": "District",
            "tehsil": "Tehsil",
            "affected_population": "People affected",
            "location_status": "Status",
        },
        "No places added yet.",
        amounts=["affected_population"],
    )
    st.subheader("Relief camps")
    table(
        camps,
        {
            "place": "Place",
            "camp_no": "Camp no.",
            "camp_name": "Name",
            "capacity": "Capacity",
            "camp_status": "Status",
        },
        "No camps opened yet.",
        amounts=["capacity"],
    )

    st.subheader("Make a change")
    actions = {
        "Update disaster": lambda: edit_disaster_form(disaster),
        "Add a place": lambda: add_location_form(disaster_id),
        "Update a place": lambda: edit_location_form(locations),
        "Add a camp": lambda: add_camp_form(locations),
        "Update a camp": lambda: edit_camp_form(camps),
    }
    chosen = st.radio("What do you want to do?", actions, horizontal=True)
    actions[chosen]()


def declare_disaster_form(disaster_types):
    with st.form("declare"):
        disaster_type = st.selectbox(
            "Type", disaster_types, format_func=lambda row: row["type_name"]
        )
        name = st.text_input("Name", max_chars=200).strip()
        severity = st.selectbox("Severity", SEVERITIES, index=1)
        left, right = st.columns(2)
        declared = left.date_input("Declared on", date.today())
        expected_end = right.date_input(
            "Expected end", date.today() + timedelta(days=DEFAULT_RESPONSE_DAYS)
        )
        description = st.text_area("Description").strip()
        st.markdown("**First affected place** (you can add more afterwards)")
        location = location_fields()
        if st.form_submit_button("Declare disaster"):
            if not (name and location["district"] and location["tehsil"]):
                st.error("Enter the name, district and tehsil.")
                return
            with show_errors():
                created = post(
                    "/disasters",
                    {
                        "disaster_type_id": disaster_type["disaster_type_id"],
                        "disaster_name": name,
                        "severity_level": severity,
                        "declaration_date": declared.isoformat(),
                        "projected_end_date": expected_end.isoformat(),
                        "description": description or None,
                        "locations": [location],
                    },
                )
                saved(f"{created['disaster_name']} declared.")


def disaster_types_section(disaster_types):
    table(
        disaster_types,
        {"type_name": "Type", "description": "Description"},
        "No disaster types yet.",
    )
    with st.form("add_type", clear_on_submit=True):
        name = st.text_input("New type", max_chars=100).strip()
        description = st.text_input("Description").strip()
        if st.form_submit_button("Add type"):
            if not name:
                st.error("Enter a name for the type.")
                return
            with show_errors():
                post("/disaster-types", {"type_name": name, "description": description or None})
                saved(f"{name} added.")


start_page("Disasters", "Declare a disaster, then keep its places, camps and status up to date.")
with show_errors():
    all_disasters = {row["disaster_id"]: row["disaster_name"] for row in get("/disasters")}
    all_types = get("/disaster-types")
    view_tab, declare_tab, types_tab = st.tabs(["View and update", "Declare", "Disaster types"])
    with view_tab:
        if all_disasters:
            selected_id = st.selectbox("Disaster", all_disasters, format_func=all_disasters.get)
            show_disaster(selected_id)
        else:
            st.info("No disasters yet. Declare the first one in the next tab.")
    with declare_tab:
        declare_disaster_form(all_types)
    with types_tab:
        disaster_types_section(all_types)
