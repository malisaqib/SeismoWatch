"""Parts shared by every page.

A new page starts like this:

    from components import start_page

    start_page("Organizations", "Who is taking part in the response.")
"""

from contextlib import contextmanager

import streamlit as st
from api import ApiError, post

SEVERITIES = ["Low", "Medium", "High", "Critical"]
SEVERITY_COLORS = {
    "Low": "#3f8f5b",
    "Medium": "#b8860b",
    "High": "#d2691e",
    "Critical": "#b3261e",
}


def start_page(title, description):
    st.set_page_config(page_title=f"{title} | SeismoWatch", layout="wide")
    sign_in_box()
    st.title(title)
    st.caption(description)
    if message := st.session_state.pop("saved_message", None):
        st.success(message)


def signed_in_user():
    """The signed-in account, or None. Pages can use it to pick sensible defaults."""
    return st.session_state.get("user")


def sign_in_box():
    """Sign in or out from the side menu. The token is kept for this browser tab."""
    user = signed_in_user()
    if user:
        st.sidebar.markdown(f"Signed in as **{user['full_name']}**  \n{user['role']}")
        if st.sidebar.button("Sign out"):
            st.session_state.pop("token", None)
            st.session_state.pop("user", None)
            st.rerun()
        return
    with st.sidebar.form("sign_in"):
        st.markdown("**Sign in**")
        email = st.text_input("Email").strip()
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            try:
                result = post("/auth/login", {"email": email, "password": password})
            except ApiError as error:
                st.error(str(error))
                return
            st.session_state.token = result["token"]
            st.session_state.user = result["user"]
            st.rerun()
    st.sidebar.caption("You can look around without signing in. Saving changes needs an account.")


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
