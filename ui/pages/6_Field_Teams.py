from datetime import date

import streamlit as st
from api import get, post
from components import saved, show_errors, start_page, table

TEAM_STATUSES = ["Active", "Withdrawn"]


def place_name(location):
    return f"{location['tehsil']}, {location['district']} ({location['disaster_name']})"


def team_list(programs, organizations):
    left, middle, right = st.columns(3)
    program = left.selectbox(
        "Program",
        [None, *programs],
        format_func=lambda row: "All programs" if row is None else row["program_name"],
    )
    organization = middle.selectbox(
        "Organization",
        [None, *organizations],
        format_func=lambda row: "All organizations" if row is None else row["org_name"],
    )
    status = right.selectbox("Status", [None, *TEAM_STATUSES], format_func=lambda s: s or "Any")
    teams = get(
        "/field-teams",
        program_id=program and program["program_id"],
        org_id=organization and organization["org_id"],
        status=status,
    )
    table(
        teams,
        {
            "team_name": "Team",
            "org_name": "Organization",
            "program_name": "Program",
            "tehsil": "Tehsil",
            "district": "District",
            "leader_name": "Leader",
            "leader_phone": "Phone",
            "headcount": "People",
            "deployment_date": "Deployed",
            "withdrawal_date": "Withdrawn",
            "team_status": "Status",
        },
        "No field teams match these filters.",
    )
    return teams


def deploy_form(programs, organizations, locations):
    if not (programs and organizations and locations):
        st.info("A team needs an approved organization, an active program and an affected place first.")
        return
    # Outside the form, so the list of places follows the chosen program.
    program = st.selectbox(
        "Program", programs, format_func=lambda row: row["program_name"], key="deploy_program"
    )
    places = [row for row in locations if row["disaster_id"] == program["disaster_id"]]
    if not places:
        st.info("This program's disaster has no affected places yet.")
        return
    with st.form("deploy_team", clear_on_submit=True):
        organization = st.selectbox(
            "Organization", organizations, format_func=lambda row: row["org_name"]
        )
        location = st.selectbox("Place", places, format_func=place_name)
        team_name = st.text_input("Team name", max_chars=200).strip()
        left, right = st.columns(2)
        leader_name = left.text_input("Team leader", max_chars=200).strip()
        leader_phone = right.text_input("Leader's phone", max_chars=20).strip()
        headcount = left.number_input("Number of people", min_value=1, step=1, value=5)
        deployed = right.date_input("Deployed on", date.today())
        if st.form_submit_button("Deploy team"):
            if not (team_name and leader_name and leader_phone):
                st.error("Enter the team name, leader and phone number.")
                return
            with show_errors():
                post(
                    "/field-teams",
                    {
                        "org_id": organization["org_id"],
                        "program_id": program["program_id"],
                        "location_id": location["location_id"],
                        "team_name": team_name,
                        "leader_name": leader_name,
                        "leader_phone": leader_phone,
                        "headcount": headcount,
                        "deployment_date": deployed.isoformat(),
                    },
                )
                saved(f"{team_name} deployed.")


def withdraw_form(teams):
    active = [row for row in teams if row["team_status"] == "Active"]
    if not active:
        st.info("There are no active teams in the list above.")
        return
    with st.form("withdraw_team"):
        team = st.selectbox(
            "Team", active, format_func=lambda row: f"{row['team_name']} ({row['org_name']})"
        )
        if st.form_submit_button("Mark as withdrawn"):
            with show_errors():
                post(f"/field-teams/{team['team_id']}/withdraw", {})
                saved(f"{team['team_name']} withdrawn.")


start_page("Field teams", "Teams that organizations send to affected places, and when they leave.")
with show_errors():
    all_programs = get("/programs")
    active_programs = [row for row in all_programs if row["status"] == "Active"]
    all_organizations = get("/organizations", approval_status="Approved")
    all_locations = get("/locations")
    list_tab, deploy_tab, withdraw_tab = st.tabs(["Teams", "Deploy a team", "Withdraw a team"])
    with list_tab:
        shown_teams = team_list(all_programs, all_organizations)
    with deploy_tab:
        deploy_form(active_programs, all_organizations, all_locations)
    with withdraw_tab:
        withdraw_form(shown_teams)
