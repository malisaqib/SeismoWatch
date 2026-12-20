from datetime import date

import streamlit as st
from api import get, patch, post
from components import saved, show_errors, start_page, table

DISPLACEMENT_STATUSES = ["Displaced", "Sheltering in place", "Returned"]
NO_CAMP = None


def place_name(location):
    return f"{location['tehsil']}, {location['district']} ({location['disaster_name']})"


def household_name(household):
    cnic = household["head_cnic"] or "no CNIC"
    return f"{household['head_name']} ({cnic}) #{household['beneficiary_id']}"


def camp_choice(camps, location_id, label, key, current=NO_CAMP):
    """A camp in this place, or no camp."""
    options = [NO_CAMP] + [row["camp_no"] for row in camps if row["location_id"] == location_id]
    names = {row["camp_no"]: row["camp_name"] for row in camps if row["location_id"] == location_id}
    return st.selectbox(
        label,
        options,
        index=options.index(current) if current in options else 0,
        format_func=lambda number: "Not in a camp" if number is None else names[number],
        key=key,
    )


def find_households(locations):
    left, middle, right = st.columns(3)
    location = left.selectbox(
        "Place",
        [None, *locations],
        format_func=lambda row: "All places" if row is None else place_name(row),
        key="find_place",
    )
    status = middle.selectbox(
        "Status", [None, *DISPLACEMENT_STATUSES], format_func=lambda s: s or "Any"
    )
    search = right.text_input("Name or CNIC contains").strip()
    households = get(
        "/beneficiaries",
        location_id=location and location["location_id"],
        status=status,
        search=search or None,
    )
    table(
        households,
        {
            "beneficiary_id": "ID",
            "head_name": "Head of household",
            "head_cnic": "CNIC",
            "family_size": "Family size",
            "vulnerable_members": "Vulnerable",
            "tehsil": "Tehsil",
            "camp_name": "Camp",
            "displacement_status": "Status",
            "registration_date": "Registered",
        },
        "No households match.",
    )
    return households


def register_form(locations, camps):
    if not locations:
        st.info("Add an affected place on the Disasters page first.")
        return
    # Outside the form, so the camp list follows the chosen place.
    location = st.selectbox("Current place", locations, format_func=place_name, key="new_place")
    camp_no = camp_choice(camps, location["location_id"], "Camp", "new_camp")
    with st.form("register_household", clear_on_submit=True):
        left, right = st.columns(2)
        head_name = left.text_input("Head of household", max_chars=200).strip()
        head_cnic = right.text_input("CNIC (13 digits, no dashes, optional)", max_chars=13).strip()
        contact = left.text_input("Contact number", max_chars=20).strip()
        status = right.selectbox("Displacement status", DISPLACEMENT_STATUSES)
        family_size = left.number_input("Family size", min_value=1, step=1, value=4)
        vulnerable = right.number_input("Vulnerable members", min_value=0, step=1, value=0)
        village = left.text_input("Village of origin", max_chars=100).strip()
        tehsil = right.text_input("Tehsil of origin", max_chars=100).strip()
        district = left.text_input("District of origin", max_chars=100).strip()
        registered = right.date_input("Registered on", date.today())
        if st.form_submit_button("Register household"):
            if not (head_name and contact and village and tehsil and district):
                st.error("Enter the name, contact number and the village, tehsil and district of origin.")
                return
            if head_cnic and not (head_cnic.isdigit() and len(head_cnic) == 13):
                st.error("A CNIC is 13 digits with no dashes. Leave it empty if unknown.")
                return
            with show_errors():
                created = post(
                    "/beneficiaries",
                    {
                        "head_cnic": head_cnic or None,
                        "location_id": location["location_id"],
                        "camp_no": camp_no,
                        "head_name": head_name,
                        "contact_number": contact,
                        "family_size": family_size,
                        "vulnerable_members": vulnerable,
                        "origin_village": village,
                        "origin_tehsil": tehsil,
                        "origin_district": district,
                        "displacement_status": status,
                        "registration_date": registered.isoformat(),
                    },
                )
                saved(f"{created['head_name']}'s household registered as #{created['beneficiary_id']}.")


def household_section(household, camps, programs, products, organizations):
    st.write(
        f"**{household['head_name']}**, family of {household['family_size']} "
        f"({household['vulnerable_members']} vulnerable), from {household['origin_village']}, "
        f"{household['origin_district']}. Now in {household['tehsil']}, {household['district']}"
        f"{', ' + household['camp_name'] if household['camp_name'] else ''}: "
        f"**{household['displacement_status'].lower()}**."
    )
    beneficiary_id = household["beneficiary_id"]

    st.subheader("Aid received")
    history = get(f"/beneficiaries/{beneficiary_id}/aid")
    table(
        history,
        {
            "distribution_date": "Date",
            "product_name": "Product",
            "quantity_distributed": "Quantity",
            "unit_of_measure": "Unit",
            "program_name": "Program",
            "org_name": "Organization",
            "team_name": "Team",
            "notes": "Notes",
        },
        "This household has not received aid yet.",
    )

    status_column, aid_column = st.columns(2)
    with status_column:
        st.subheader("Update status or camp")
        camp_no = camp_choice(
            camps, household["location_id"], "Camp", f"camp_{beneficiary_id}", household["camp_no"]
        )
        with st.form(f"status_{beneficiary_id}"):
            status = st.selectbox(
                "Displacement status",
                DISPLACEMENT_STATUSES,
                index=DISPLACEMENT_STATUSES.index(household["displacement_status"]),
            )
            if st.form_submit_button("Save"):
                with show_errors():
                    patch(
                        f"/beneficiaries/{beneficiary_id}",
                        {"displacement_status": status, "camp_no": camp_no},
                    )
                    saved("Household updated.")

    with aid_column:
        st.subheader("Record aid")
        if not (programs and products and organizations):
            st.info("Aid needs an active program, a product and an approved organization.")
            return
        program = st.selectbox(
            "Program", programs, format_func=lambda row: row["program_name"], key="aid_program"
        )
        organization = st.selectbox(
            "Given by", organizations, format_func=lambda row: row["org_name"], key="aid_org"
        )
        teams = get(
            "/field-teams",
            program_id=program["program_id"],
            org_id=organization["org_id"],
            status="Active",
        )
        with st.form(f"aid_{beneficiary_id}", clear_on_submit=True):
            product = st.selectbox(
                "Product",
                products,
                format_func=lambda row: f"{row['product_name']} ({row['unit_of_measure']})",
            )
            team = st.selectbox(
                "Field team",
                [None, *teams],
                format_func=lambda row: "No team" if row is None else row["team_name"],
            )
            quantity = st.number_input("Quantity", min_value=1, step=1, value=1)
            given_on = st.date_input("Given on", date.today())
            notes = st.text_input("Notes").strip()
            if st.form_submit_button("Record aid"):
                with show_errors():
                    post(
                        f"/beneficiaries/{beneficiary_id}/aid",
                        {
                            "program_id": program["program_id"],
                            "product_id": product["product_id"],
                            "org_id": organization["org_id"],
                            "team_id": team and team["team_id"],
                            "quantity_distributed": quantity,
                            "distribution_date": given_on.isoformat(),
                            "notes": notes or None,
                        },
                    )
                    saved(f"{product['product_name']} recorded for {household['head_name']}.")


def reports_section(locations):
    st.subheader("Coverage of a place")
    if locations:
        location = st.selectbox("Place", locations, format_func=place_name, key="coverage_place")
        coverage = get(f"/locations/{location['location_id']}/coverage")
        columns = st.columns(3)
        columns[0].metric("Households registered", f"{coverage['registered_households']:,}")
        columns[1].metric("Reached at least once", f"{coverage['households_reached']:,}")
        columns[2].metric("Reached", f"{coverage['percent_reached']}%")
        table(
            coverage["by_category"],
            {
                "category": "Category",
                "households_reached": "Households reached",
                "percent_reached": "% of households",
            },
            "No categories.",
        )

    st.subheader("Camp occupancy")
    table(
        get("/camps/occupancy"),
        {
            "camp_name": "Camp",
            "tehsil": "Tehsil",
            "district": "District",
            "camp_status": "Status",
            "households": "Households",
            "people": "People",
            "capacity": "Capacity",
            "occupancy_pct": "Occupancy %",
        },
        "No camps yet.",
        amounts=["people", "capacity"],
    )


start_page("Households", "Register displaced families, keep their status up to date and record the aid they get.")
with show_errors():
    all_locations = get("/locations")
    all_camps = get("/camps/occupancy")
    active_programs = [row for row in get("/programs") if row["status"] == "Active"]
    active_products = [row for row in get("/products") if row["is_active"]]
    approved_organizations = get("/organizations", approval_status="Approved")

    find_tab, register_tab, reports_tab = st.tabs(
        ["Find a household", "Register a household", "Coverage and camps"]
    )
    with find_tab:
        found = find_households(all_locations)
        if found:
            chosen = st.selectbox("Open household", found, format_func=household_name)
            household_section(
                chosen, all_camps, active_programs, active_products, approved_organizations
            )
    with register_tab:
        register_form(all_locations, all_camps)
    with reports_tab:
        reports_section(all_locations)
