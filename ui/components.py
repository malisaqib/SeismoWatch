"""Parts shared by every page.

A new page starts like this:

    from components import start_page

    start_page("Organizations", "Who is taking part in the response.")
"""

from contextlib import contextmanager

import streamlit as st
from api import ApiError

SEVERITIES = ["Low", "Medium", "High", "Critical"]
SEVERITY_COLORS = {
    "Low": "#3f8f5b",
    "Medium": "#b8860b",
    "High": "#d2691e",
    "Critical": "#b3261e",
}


def start_page(title, description):
    st.set_page_config(page_title=f"{title} | SeismoWatch", layout="wide")
    # Re-saving keeps the value when the user moves to another page.
    st.session_state.user_id = st.session_state.get("user_id")
    st.sidebar.number_input(
        "Your user ID",
        min_value=1,
        step=1,
        key="user_id",
        placeholder="Not set",
        help="Recorded in the audit log. This is replaced when login is ready.",
    )
    st.title(title)
    st.caption(description)
    if message := st.session_state.pop("saved_message", None):
        st.success(message)


@contextmanager
def show_errors():
    """Show API errors on the page. Work after the failed call is skipped."""
    try:
        yield
    except ApiError as error:
        st.error(str(error))


def saved(message):
    """Reload the page with fresh data and show a message at the top."""
    st.session_state.saved_message = message
    st.rerun()


def table(rows, columns, empty_message, amounts=()):
    """Show rows as a table.

    `columns` maps field names to headings, in order. `amounts` lists the fields
    to show with thousands separators.
    """
    if not rows:
        st.info(empty_message)
        return
    st.dataframe(
        [{heading: row[field] for field, heading in columns.items()} for row in rows],
        width="stretch",
        hide_index=True,
        column_config={
            columns[field]: st.column_config.NumberColumn(format="localized") for field in amounts
        },
    )
