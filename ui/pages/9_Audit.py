import streamlit as st
from api import get
from components import show_errors, start_page, table


def describe_change(entry):
    old, new = entry["old_value"] or {}, entry["new_value"] or {}
    return ", ".join(
        f"{field.replace('_', ' ')}: {old.get(field, 'none')} → {new.get(field, 'none')}"
        for field in {**old, **new}
        if old.get(field) != new.get(field)
    )


start_page("Audit log", "Who changed what, and when. The database writes this log by itself.")
table_column, record_column, user_column, from_column, to_column = st.columns(5)
table_name = table_column.text_input("Table", placeholder="Disaster").strip() or None
record_id = record_column.number_input("Record ID", min_value=1, step=1, value=None)
changed_by = user_column.number_input("User ID", min_value=1, step=1, value=None)
date_from = from_column.date_input("From", value=None)
date_to = to_column.date_input("To", value=None)

with show_errors():
    entries = get(
        "/audit",
        table_name=table_name,
        record_id=record_id,
        changed_by=changed_by,
        date_from=date_from,
        date_to=date_to,
    )
    rows = [
        {
            **entry,
            "changed_at": entry["changed_at"].replace("T", " "),
            "change": describe_change(entry),
        }
        for entry in entries
    ]
    table(
        rows,
        {
            "changed_at": "When",
            "changed_by": "User ID",
            "table_name": "Table",
            "record_id": "Record ID",
            "change": "Change",
        },
        "No changes match these filters.",
    )
    st.caption("Shows the latest 100 matching changes.")
