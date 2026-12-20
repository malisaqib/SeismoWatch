from datetime import date, timedelta

import streamlit as st
from api import get, patch, post
from components import saved, show_errors, start_page, table

PROGRAM_STATUSES = ["Planning", "Active", "Closed"]


def program_label(program):
    return f"{program['program_name']} (#{program['program_id']})"


def browse_programs():
    programs = []
    disasters = []
    with show_errors():
        programs = get("/programs")
        disasters = get("/disasters")

    table(
        programs,
        {
            "program_name": "Program",
            "disaster_id": "Disaster ID",
            "status": "Status",
            "start_date": "Starts",
            "end_date": "Ends",
            "closeout_date": "Closed on",
        },
        "No relief programs have been created.",
    )
    if not programs:
        return

    program = st.selectbox(
        "Program to update",
        programs,
        format_func=program_label,
    )
    with st.form(f"program_status_{program['program_id']}"):
        status = st.selectbox(
            "Status",
            PROGRAM_STATUSES,
            index=PROGRAM_STATUSES.index(program["status"]),
        )
        if st.form_submit_button("Save status"):
            with show_errors():
                patch(f"/programs/{program['program_id']}", {"status": status})
                saved(f"{program['program_name']} marked {status.lower()}.")

    disaster_names = {row["disaster_id"]: row["disaster_name"] for row in disasters}
    st.caption(
        "Disaster: "
        + disaster_names.get(program["disaster_id"], str(program["disaster_id"]))
    )
    if program["summary"]:
        st.write(program["summary"])


def create_program():
    disasters = []
    with show_errors():
        disasters = get("/disasters")
    if not disasters:
        st.info("Declare a disaster before creating a relief program.")
        return

    with st.form("create_program", clear_on_submit=True):
        disaster = st.selectbox(
            "Disaster",
            disasters,
            format_func=lambda row: f"{row['disaster_name']} (#{row['disaster_id']})",
        )
        name = st.text_input("Program name", max_chars=200).strip()
        objectives = st.text_area("Objectives").strip()
        summary = st.text_area("Summary").strip()
        left, right = st.columns(2)
        start_date = left.date_input("Start date", value=date.today())
        end_date = right.date_input(
            "End date", value=date.today() + timedelta(days=90)
        )
        if st.form_submit_button("Create program"):
            if not name:
                st.error("Enter a program name.")
                return
            if end_date < start_date:
                st.error("The end date must be on or after the start date.")
                return
            with show_errors():
                created = post(
                    "/programs",
                    {
                        "disaster_id": disaster["disaster_id"],
                        "program_name": name,
                        "objectives": objectives or None,
                        "summary": summary or None,
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                    },
                )
                saved(f"{created['program_name']} created in Planning status.")


def manage_enrollment():
    programs = []
    with show_errors():
        programs = get("/programs")
    if not programs:
        st.info("There are no programs to enroll in.")
        return

    program = st.selectbox(
        "Program",
        programs,
        format_func=program_label,
    )
    st.write(f"Current status: **{program['status']}**")
    enroll_column, withdraw_column = st.columns(2)
    with enroll_column:
        with st.form(f"enroll_{program['program_id']}"):
            st.write("Join this program using your organization account.")
            if st.form_submit_button("Enroll"):
                with show_errors():
                    post(f"/programs/{program['program_id']}/enroll", {})
                    saved(f"Enrolled in {program['program_name']}.")
    with withdraw_column:
        with st.form(f"withdraw_{program['program_id']}"):
            st.write("Withdraw your organization from this program.")
            if st.form_submit_button("Withdraw"):
                with show_errors():
                    post(f"/programs/{program['program_id']}/withdraw", {})
                    saved(f"Withdrawn from {program['program_name']}.")


start_page("Programs", "Create relief programs, update their status and manage enrollment.")
view_tab, create_tab, enrollment_tab = st.tabs(
    ["View and update", "Create program", "Enrollment"]
)
with view_tab:
    browse_programs()
with create_tab:
    create_program()
with enrollment_tab:
    manage_enrollment()
