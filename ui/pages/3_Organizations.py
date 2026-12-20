import streamlit as st
from api import get, patch, post
from components import saved, show_errors, signed_in_user, start_page, table

ORG_TYPES = ["Government", "NGO"]
GOVERNMENT_TIERS = ["Federal", "Provincial", "District"]
FOCUS_AREAS = ["Medical", "Food", "Shelter", "WASH", "Logistics", "Multi-sector"]
ORG_STATUSES = ["Approved", "Rejected", "Suspended"]
USER_ROLES = ["Admin", "OrgCoordinator", "FieldOfficer"]


def organization_label(organization):
    return f"{organization['org_name']} (#{organization['org_id']})"


def registration_form():
    # Outside the form, so the fields below change as soon as the type is picked.
    org_type = st.selectbox("Organization type", ORG_TYPES)
    with st.form("register_organization", clear_on_submit=True):
        org_name = st.text_input("Organization name", max_chars=200).strip()
        contact_email = st.text_input("Contact email", max_chars=254).strip()
        contact_phone = st.text_input("Contact phone", max_chars=30).strip()
        head_office_city = st.text_input("Head office city", max_chars=100).strip()

        if org_type == "Government":
            government_tier = st.selectbox("Government tier", GOVERNMENT_TIERS)
            parent_authority = st.text_input("Parent authority", max_chars=200).strip()
            registration_number = registration_authority = focus_area = None
            is_international = None
        else:
            registration_number = st.text_input("Registration number", max_chars=100).strip()
            registration_authority = st.text_input(
                "Registration authority", max_chars=200
            ).strip()
            focus_area = st.selectbox("Focus area", FOCUS_AREAS)
            is_international = st.checkbox("International organization")
            government_tier = parent_authority = None

        if st.form_submit_button("Submit registration"):
            if not (org_name and contact_email):
                st.error("Enter the organization name and contact email.")
                return
            payload = {
                "org_name": org_name,
                "org_type": org_type,
                "contact_email": contact_email,
                "contact_phone": contact_phone or None,
                "head_office_city": head_office_city or None,
            }
            if org_type == "Government":
                payload.update(
                    {
                        "government_tier": government_tier,
                        "parent_authority": parent_authority or None,
                    }
                )
            else:
                if not (registration_number and registration_authority):
                    st.error("Enter the NGO registration number and authority.")
                    return
                payload.update(
                    {
                        "registration_number": registration_number,
                        "registration_authority": registration_authority,
                        "focus_area": focus_area,
                        "is_international": is_international,
                    }
                )
            with show_errors():
                post("/organizations", payload)
                saved("Registration submitted for approval.")


def review_organizations():
    pending = []
    with show_errors():
        pending = get("/organizations", approval_status="Pending")
        table(
            pending,
            {
                "org_name": "Organization",
                "org_type": "Type",
                "contact_email": "Email",
                "head_office_city": "City",
            },
            "There are no pending registrations.",
        )
        if not pending:
            return

        organization = st.selectbox(
            "Registration to review",
            pending,
            format_func=organization_label,
        )
        with st.form(f"review_{organization['org_id']}"):
            status = st.selectbox("Decision", ORG_STATUSES)
            if st.form_submit_button("Save decision"):
                patch(
                    f"/organizations/{organization['org_id']}/approval",
                    {"approval_status": status},
                )
                saved(f"{organization['org_name']} marked {status.lower()}.")


def signed_in_role():
    user = signed_in_user()
    return user and user["role"]


def account_management():
    if signed_in_role() != "Admin":
        st.info("Sign in as an administrator to create and edit accounts.")
        return
    st.subheader("Create an account")
    organizations = []
    with show_errors():
        organizations = get("/organizations")

    org_by_id = {row["org_id"]: row for row in organizations}
    org_options = [None, *org_by_id]
    with st.form("create_user", clear_on_submit=True):
        full_name = st.text_input("Full name", max_chars=200).strip()
        email = st.text_input("Account email", max_chars=254).strip()
        role = st.selectbox("Role", USER_ROLES)
        org_id = st.selectbox(
            "Organization",
            org_options,
            format_func=lambda value: (
                "No organization" if value is None else organization_label(org_by_id[value])
            ),
        )
        password = st.text_input("Initial password", type="password", max_chars=128)
        if st.form_submit_button("Create account"):
            if not (full_name and email and password):
                st.error("Enter the name, email and initial password.")
                return
            if role != "Admin" and org_id is None:
                st.error("Organization Coordinators and Field Officers need an organization.")
                return
            with show_errors():
                post(
                    "/users",
                    {
                        "full_name": full_name,
                        "email": email,
                        "role": role,
                        "org_id": org_id,
                        "password": password,
                    },
                )
                saved(f"Account for {full_name} created.")

    st.subheader("Edit or deactivate an account")
    users = []
    with show_errors():
        users = get("/users")
    if not users:
        st.info("An active administrator account is required to manage users.")
        return

    user = st.selectbox(
        "Account",
        users,
        format_func=lambda row: f"{row['full_name']} ({row['email']})",
    )
    with st.form(f"edit_user_{user['user_id']}"):
        full_name = st.text_input("Name", value=user["full_name"], max_chars=200).strip()
        email = st.text_input("Email", value=user["email"], max_chars=254).strip()
        role = st.selectbox(
            "Account role",
            USER_ROLES,
            index=USER_ROLES.index(user["role"]),
        )
        current_org_id = user["org_id"]
        if current_org_id not in org_options:
            org_options.append(current_org_id)
        org_id = st.selectbox(
            "Account organization",
            org_options,
            index=org_options.index(current_org_id),
            format_func=lambda value: (
                "No organization" if value is None else organization_label(org_by_id[value])
            ),
        )
        active = st.checkbox("Account active", value=user["is_active"])
        password = st.text_input(
            "New password (leave blank to keep current)",
            type="password",
            max_chars=128,
        )
        if st.form_submit_button("Save account"):
            if not (full_name and email):
                st.error("Name and email cannot be blank.")
                return
            if role != "Admin" and org_id is None:
                st.error("Organization Coordinators and Field Officers need an organization.")
                return
            changes = {
                "full_name": full_name,
                "email": email,
                "role": role,
                "org_id": org_id,
                "is_active": active,
            }
            if password:
                changes["password"] = password
            with show_errors():
                patch(f"/users/{user['user_id']}", changes)
                saved(f"Account for {full_name} updated.")


def inventory_management():
    organizations = []
    with show_errors():
        organizations = get("/organizations", approval_status="Approved")
    if not organizations:
        st.info("There are no approved organizations to manage.")
        return

    organization = st.selectbox(
        "Organization stock",
        organizations,
        format_func=organization_label,
    )
    with show_errors():
        inventory = get(f"/organizations/{organization['org_id']}/inventory")
        table(
            inventory,
            {
                "product_id": "Product ID",
                "quantity_available": "Available",
                "last_updated": "Last updated",
            },
            "No inventory has been declared.",
            amounts=["quantity_available"],
        )

    with st.form(f"inventory_{organization['org_id']}"):
        product_id = st.number_input("Product ID", min_value=1, step=1)
        quantity = st.number_input("Available quantity", min_value=0, step=1)
        if st.form_submit_button("Save stock"):
            with show_errors():
                post(
                    f"/organizations/{organization['org_id']}/inventory",
                    {"product_id": product_id, "quantity_available": quantity},
                )
                saved("Inventory updated.")


def performance_reports():
    programs = []
    with show_errors():
        programs = get("/programs")
    if programs:
        program = st.selectbox(
            "Program leaderboard",
            programs,
            format_func=lambda row: f"{row['program_name']} (#{row['program_id']})",
        )
        with show_errors():
            leaderboard = get(
                "/organizations/leaderboard",
                program_id=program["program_id"],
            )
            table(
                leaderboard,
                {
                    "rank_within_program": "Rank",
                    "org_name": "Organization",
                    "total_units_delivered": "Units delivered",
                },
                "No organizations have enrolled in this program.",
                amounts=["total_units_delivered"],
            )
    else:
        st.info("Create a program before viewing its leaderboard.")

    organizations = []
    with show_errors():
        organizations = get("/organizations")
    if organizations:
        organization = st.selectbox(
            "Organization reliability",
            organizations,
            format_func=organization_label,
        )
        with show_errors():
            report = get(f"/organizations/{organization['org_id']}/reliability")
            columns = st.columns(4)
            columns[0].metric("Committed", f"{report['quantity_committed']:,}")
            columns[1].metric("Delivered", f"{report['quantity_delivered']:,}")
            columns[2].metric("Reliability", f"{report['reliability_ratio']:.0%}")
            columns[3].metric("Cancelled commitments", report["cancelled_commitments"])

    st.subheader("My organization's commitments")
    if signed_in_role() != "OrgCoordinator":
        st.info("Sign in as an organization coordinator to see your organization's commitments.")
        return
    with show_errors():
        dashboard = get("/organizations/me/dashboard")
        table(
            dashboard,
            {
                "program_name": "Program",
                "quantity_committed": "Committed",
                "quantity_delivered": "Delivered",
            },
            "No commitments are available for this account.",
            amounts=["quantity_committed", "quantity_delivered"],
        )


start_page(
    "Organizations",
    "Register response organizations, manage accounts and stock, and review participation.",
)
organization_tab, account_tab, stock_report_tab = st.tabs(
    ["Organizations", "User accounts", "Stock and reports"]
)
with organization_tab:
    st.subheader("Register an organization")
    registration_form()
    st.divider()
    st.subheader("Review registrations")
    review_organizations()
with account_tab:
    account_management()
with stock_report_tab:
    st.subheader("Declared inventory")
    inventory_management()
    st.divider()
    st.subheader("Organization performance")
    performance_reports()
