"""Field reports, deployment summary and semantic search (Pack 5)."""

import streamlit as st

from api import get, post
from components import saved, show_errors, start_page

start_page("Reports and Search", "Submit field reports, see team status and ask questions about relief operations.")

reports_tab, teams_tab, search_tab = st.tabs(["Incident reports", "Active teams", "AI search"])

with reports_tab:
    with show_errors():
        teams = get("/incidents/teams")
        if teams:
            with st.form("submit_report"):
                team = st.selectbox("Field team", teams, format_func=lambda t: (
                    f"{t['team_name']} - {t['district']}"
                ))
                title = st.text_input("Report title", max_chars=200)
                body = st.text_area("Report details", max_chars=16000)
                severity = st.selectbox("Severity", ["Info", "Warning", "Critical"])
                status = st.selectbox("Team status", ["Operational", "Needs Support", "Suspended"])
                if st.form_submit_button("Submit report"):
                    if not title.strip() or not body.strip():
                        st.error("Enter a title and details.")
                    else:
                        post("/incidents", {
                            "team_id": team["team_id"], "location_id": team["location_id"],
                            "report_title": title, "report_body": body, "severity_flag": severity,
                            "team_status_reported": status,
                        })
                        saved("Incident report submitted.")
        else:
            st.info("No active teams are available yet.")
    st.subheader("Submitted reports")
    with show_errors():
        reports = get("/incidents")
        if reports:
            st.dataframe(reports, hide_index=True, width="stretch")
            selected = st.selectbox("Open original report", reports, format_func=lambda r: (
                f"#{r['report_id']} - {r['report_title']}"
            ))
            st.write(selected["report_body"])
        else:
            st.info("No reports have been submitted.")

with teams_tab:
    with show_errors():
        teams = get("/incidents/teams")
        if teams:
            st.dataframe([
                {
                    "Team": t["team_name"], "Organization": t["org_name"],
                    "District": t["district"], "Tehsil": t["tehsil"],
                    "Latest status": t["team_status_reported"] or "No report yet",
                    "Report ID": t["report_id"], "Report date": t["report_date"],
                } for t in teams
            ], hide_index=True, width="stretch")
        else:
            st.info("No active teams are available.")

with search_tab:
    st.caption("Search uses existing report and program text. Answers show the source IDs.")
    if st.button("Refresh search index"):
        with st.spinner("Indexing reports and programs..."):
            with show_errors():
                result = post("/search/refresh", {})
                st.success(f"Indexed {result['indexed']} records; {result['total']} total.")
    with st.form("semantic_question"):
        question = st.text_input("Ask a question", placeholder="Which places reported water shortages?")
        district = st.text_input("District (optional)")
        disaster = st.number_input("Disaster ID (0 = all)", min_value=0, step=1)
        left, right = st.columns(2)
        date_from = left.date_input("From date", value=None)
        date_to = right.date_input("To date", value=None)
        if st.form_submit_button("Search"):
            if not question.strip():
                st.error("Enter a question first.")
            else:
                with st.spinner("Searching reports..."):
                    with show_errors():
                        st.session_state.pack5_answer = post("/search/ask", {
                            "question": question,
                            "district": district.strip() or None, "disaster_id": int(disaster) or None,
                            "date_from": date_from.isoformat() if date_from else None,
                            "date_to": date_to.isoformat() if date_to else None,
                        })
    result = st.session_state.get("pack5_answer")
    if result:
        st.write(result["answer"])
        for source in result["sources"]:
            with st.expander(f"Source: {source['id']}"):
                st.write(source["excerpt"])
