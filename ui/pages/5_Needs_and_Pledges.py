from datetime import date, timedelta

import streamlit as st
from api import get, patch, post
from components import saved, show_errors, start_page, table

CATEGORIES = ["Food", "Medicine", "Shelter", "WASH", "Non-Food Item", "Equipment"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
DELIVERY_METHODS = ["Direct", "Via Warehouse", "At Camp"]
FULFILLMENT_STATUSES = ["Unfulfilled", "Partially Fulfilled", "Fulfilled"]


def program_label(program):
    return f"{program['program_name']} (#{program['program_id']})"


def product_label(product):
    state = "" if product["is_active"] else " [retired]"
    return f"{product['product_name']} ({product['unit_of_measure']}){state}"


def requirement_label(req):
    return (
        f"#{req['requirement_id']} — {req['product_name']} at {req['tehsil']}, "
        f"{req['district']} ({req['quantity_fulfilled']}/{req['quantity_required']})"
    )


def needs_and_summary_tab():
    st.subheader("Browse requirements (FR-O04 / FR-R01)")
    disasters = get("/disasters")
    programs = get("/programs")
    locations = get("/locations")
    products = get("/products")

    col1, col2, col3, col4 = st.columns(4)
    open_only = col1.checkbox("Open needs only", value=True, key="req_open_only")
    selected_disaster = col2.selectbox(
        "Disaster filter",
        [None, *disasters],
        format_func=lambda row: "All disasters" if row is None else row["disaster_name"],
        key="req_disaster_filter",
    )
    selected_category = col3.selectbox(
        "Category filter",
        [None, *CATEGORIES],
        format_func=lambda value: "All categories" if value is None else value,
        key="req_category_filter",
    )
    selected_priority = col4.selectbox(
        "Priority filter",
        [None, *PRIORITIES],
        format_func=lambda value: "All priorities" if value is None else value,
        key="req_priority_filter",
    )

    col5, col6, col7 = st.columns(3)
    selected_program = col5.selectbox(
        "Program filter",
        [None, *programs],
        format_func=lambda row: "All programs" if row is None else program_label(row),
        key="req_program_filter",
    )
    district = col6.text_input("District filter", key="req_district_filter").strip() or None
    province = col7.text_input("Province filter", key="req_province_filter").strip() or None

    requirements = get(
        "/requirements",
        open_only=open_only,
        disaster_id=selected_disaster["disaster_id"] if selected_disaster else None,
        program_id=selected_program["program_id"] if selected_program else None,
        province=province,
        district=district,
        category=selected_category,
        priority=selected_priority,
    )
    table(
        requirements,
        {
            "requirement_id": "ID",
            "program_name": "Program",
            "district": "District",
            "tehsil": "Tehsil",
            "product_name": "Product",
            "category": "Category",
            "priority": "Priority",
            "quantity_required": "Required",
            "quantity_committed": "Committed",
            "quantity_fulfilled": "Delivered",
            "fulfillment_pct": "Fulfilled %",
            "fulfillment_status": "Status",
            "needed_by_date": "Needed by",
        },
        "No requirements match these filters.",
        amounts=["quantity_required", "quantity_committed", "quantity_fulfilled"],
    )

    st.divider()
    st.subheader("Add a resource requirement (Admin, FR-A09)")
    active_products = [p for p in products if p["is_active"]]
    if not (programs and locations and active_products):
        st.info("Create a program, affected location and active product first.")
        return

    with st.form("add_requirement_form", clear_on_submit=True):
        program = st.selectbox(
            "Program", programs, format_func=program_label, key="add_req_program"
        )
        matching_locations = [
            loc for loc in locations if loc["disaster_id"] == program["disaster_id"]
        ]
        location_choices = matching_locations or locations
        location = st.selectbox(
            "Location",
            location_choices,
            format_func=lambda loc: (
                f"{loc['tehsil']}, {loc['district']} (Disaster #{loc['disaster_id']})"
            ),
            key="add_req_location",
        )
        product = st.selectbox(
            "Product", active_products, format_func=product_label, key="add_req_product"
        )
        left, mid, right = st.columns(3)
        quantity = left.number_input(
            "Quantity required", min_value=1, step=10, value=50, key="add_req_qty"
        )
        priority = mid.selectbox("Priority", PRIORITIES, index=1, key="add_req_priority")
        needed_by = right.date_input(
            "Needed by",
            value=date.today() + timedelta(days=30),
            key="add_req_needed_by",
        )
        if st.form_submit_button("Add requirement"):
            with show_errors():
                created = post(
                    "/requirements",
                    {
                        "program_id": program["program_id"],
                        "location_id": location["location_id"],
                        "product_id": product["product_id"],
                        "quantity_required": int(quantity),
                        "priority": priority,
                        "needed_by_date": needed_by.isoformat(),
                    },
                )
                saved(
                    f"Requirement #{created['requirement_id']} added for {created['product_name']}."
                )


def gap_report_tab():
    st.subheader("Requirement gap report (FR-R02 / SP4)")
    programs = get("/programs")
    left, right = st.columns(2)
    selected_program = left.selectbox(
        "Program",
        [None, *programs],
        format_func=lambda row: "All active programs" if row is None else program_label(row),
        key="gap_program",
    )
    threshold = right.slider(
        "Fulfillment threshold (%)",
        min_value=0,
        max_value=100,
        value=70,
        step=5,
        key="gap_threshold",
    )
    rows = get(
        "/requirements/gap-report",
        program_id=selected_program["program_id"] if selected_program else None,
        threshold_pct=float(threshold),
    )
    table(
        rows,
        {
            "requirement_id": "ID",
            "program_name": "Program",
            "district": "District",
            "tehsil": "Tehsil",
            "product_name": "Product",
            "priority": "Priority",
            "quantity_required": "Required",
            "quantity_committed": "Committed",
            "quantity_fulfilled": "Delivered",
            "unmet_quantity": "Unmet gap",
            "fulfillment_pct": "Fulfilled %",
            "needed_by_date": "Needed by",
        },
        f"No requirements are below {threshold}% fulfilled.",
        amounts=[
            "quantity_required",
            "quantity_committed",
            "quantity_fulfilled",
            "unmet_quantity",
        ],
    )


def pledges_tab():
    st.subheader("Commitments / pledges (FR-O05, FR-O06)")
    commitments = get("/commitments")
    table(
        commitments,
        {
            "commitment_id": "ID",
            "org_name": "Organization",
            "program_name": "Program",
            "tehsil": "Tehsil",
            "product_name": "Product",
            "quantity_committed": "Pledged",
            "quantity_delivered": "Delivered",
            "quantity_remaining": "Remaining",
            "expected_delivery_date": "Expected delivery",
            "commitment_status": "Status",
        },
        "No commitments recorded yet.",
        amounts=["quantity_committed", "quantity_delivered", "quantity_remaining"],
    )

    pledge_col, cancel_col = st.columns(2)
    with pledge_col:
        st.subheader("Make a pledge (Org Coordinator)")
        open_reqs = get("/requirements", open_only=True)
        if not open_reqs:
            st.info("No open requirements are available for pledging.")
        else:
            with st.form("create_pledge_form"):
                req = st.selectbox(
                    "Open requirement",
                    open_reqs,
                    format_func=requirement_label,
                    key="pledge_req",
                )
                qty = st.number_input(
                    "Quantity to pledge", min_value=1, step=5, value=10, key="pledge_qty"
                )
                expected = st.date_input(
                    "Expected delivery date",
                    value=date.today() + timedelta(days=14),
                    key="pledge_expected_date",
                )
                if st.form_submit_button("Submit pledge"):
                    with show_errors():
                        created = post(
                            "/commitments",
                            {
                                "requirement_id": req["requirement_id"],
                                "quantity_committed": int(qty),
                                "expected_delivery_date": expected.isoformat(),
                            },
                        )
                        saved(f"Pledge #{created['commitment_id']} recorded.")

    with cancel_col:
        st.subheader("Cancel a pledge (FR-O06)")
        active_commitments = [c for c in commitments if c["commitment_status"] == "Active"]
        if not active_commitments:
            st.info("There are no active commitments to cancel.")
        else:
            with st.form("cancel_pledge_form"):
                target = st.selectbox(
                    "Active commitment",
                    active_commitments,
                    format_func=lambda c: (
                        f"#{c['commitment_id']} — {c['org_name']}: {c['product_name']} "
                        f"({c['quantity_remaining']} undelivered)"
                    ),
                    key="cancel_pledge_target",
                )
                if st.form_submit_button("Cancel pledge"):
                    with show_errors():
                        result = post(f"/commitments/{target['commitment_id']}/cancel", {})
                        saved(
                            f"Pledge #{result['commitment_id']} cancelled. "
                            f"Returned {result['quantity_returned']} units to stock."
                        )


def deliveries_tab():
    st.subheader("Deliveries / fulfillments (FR-O07, FR-A10)")
    fulfillments = get("/fulfillments")
    table(
        fulfillments,
        {
            "fulfillment_id": "ID",
            "commitment_id": "Commitment #",
            "org_name": "Organization",
            "product_name": "Product",
            "quantity_delivered": "Delivered",
            "delivery_date": "Delivery date",
            "delivery_method": "Method",
            "verified_by": "Verified by",
            "verified_at": "Verified at",
        },
        "No deliveries logged yet.",
        amounts=["quantity_delivered"],
    )

    log_col, verify_col = st.columns(2)
    commitments = get("/commitments")
    active_commitments = [c for c in commitments if c["commitment_status"] == "Active"]
    with log_col:
        st.subheader("Log a delivery (Org Coordinator)")
        if not active_commitments:
            st.info("No active commitments waiting for delivery.")
        else:
            with st.form("log_delivery_form"):
                commitment = st.selectbox(
                    "Commitment",
                    active_commitments,
                    format_func=lambda c: (
                        f"#{c['commitment_id']} — {c['org_name']}: {c['product_name']} "
                        f"({c['quantity_remaining']} remaining)"
                    ),
                    key="delivery_commitment",
                )
                qty = st.number_input(
                    "Quantity delivered", min_value=1, step=5, value=10, key="delivery_qty"
                )
                delivery_date = st.date_input(
                    "Delivery date", value=date.today(), key="delivery_date"
                )
                method = st.selectbox(
                    "Delivery method", DELIVERY_METHODS, key="delivery_method"
                )
                if st.form_submit_button("Log delivery"):
                    with show_errors():
                        created = post(
                            f"/commitments/{commitment['commitment_id']}/fulfillments",
                            {
                                "quantity_delivered": int(qty),
                                "delivery_date": delivery_date.isoformat(),
                                "delivery_method": method,
                            },
                        )
                        saved(f"Delivery #{created['fulfillment_id']} logged.")

    with verify_col:
        st.subheader("Verify a delivery (Admin, FR-A10)")
        unverified = [f for f in fulfillments if f["verified_at"] is None]
        if not unverified:
            st.info("All logged deliveries are verified.")
        else:
            with st.form("verify_delivery_form"):
                target = st.selectbox(
                    "Unverified delivery",
                    unverified,
                    format_func=lambda f: (
                        f"#{f['fulfillment_id']} — {f['quantity_delivered']} "
                        f"{f['product_name']} (Commitment #{f['commitment_id']})"
                    ),
                    key="verify_delivery_target",
                )
                if st.form_submit_button("Verify delivery"):
                    with show_errors():
                        verified = post(f"/fulfillments/{target['fulfillment_id']}/verify", {})
                        saved(f"Delivery #{verified['fulfillment_id']} verified.")


def products_tab():
    st.subheader("Product catalogue (Admin, FR-A03)")
    products = get("/products")
    table(
        products,
        {
            "product_id": "ID",
            "product_name": "Product",
            "category": "Category",
            "unit_of_measure": "Unit",
            "redistribution_interval_days": "Redistribution interval (days)",
            "is_active": "Active",
        },
        "No products in the catalogue yet.",
    )

    add_col, edit_col = st.columns(2)
    with add_col:
        st.subheader("Add product")
        with st.form("add_product_form", clear_on_submit=True):
            name = st.text_input("Product name", max_chars=200, key="add_prod_name").strip()
            category = st.selectbox("Category", CATEGORIES, key="add_prod_category")
            unit = st.text_input("Unit of measure", max_chars=50, key="add_prod_unit").strip()
            interval = st.number_input(
                "Minimum redistribution interval (days)",
                min_value=0,
                step=1,
                value=0,
                key="add_prod_interval",
            )
            if st.form_submit_button("Add product"):
                if not (name and unit):
                    st.error("Enter both the product name and unit of measure.")
                    return
                with show_errors():
                    created = post(
                        "/products",
                        {
                            "product_name": name,
                            "category": category,
                            "unit_of_measure": unit,
                            "redistribution_interval_days": int(interval),
                        },
                    )
                    saved(f"{created['product_name']} added.")

    with edit_col:
        st.subheader("Edit or retire product")
        if not products:
            st.info("Add a product first.")
            return
        product = st.selectbox(
            "Product to manage",
            products,
            format_func=product_label,
            key="edit_prod_select",
        )
        with st.form(f"edit_product_{product['product_id']}"):
            new_unit = st.text_input(
                "Unit of measure",
                value=product["unit_of_measure"],
                max_chars=50,
                key="edit_prod_unit",
            ).strip()
            new_interval = st.number_input(
                "Minimum redistribution interval (days)",
                min_value=0,
                step=1,
                value=product["redistribution_interval_days"],
                key="edit_prod_interval",
            )
            if st.form_submit_button("Save product"):
                with show_errors():
                    patch(
                        f"/products/{product['product_id']}",
                        {
                            "unit_of_measure": new_unit,
                            "redistribution_interval_days": int(new_interval),
                        },
                    )
                    saved(f"{product['product_name']} updated.")

        if product["is_active"]:
            if st.button("Retire product", key=f"retire_prod_{product['product_id']}"):
                with show_errors():
                    post(f"/products/{product['product_id']}/retire", {})
                    saved(f"{product['product_name']} retired.")


start_page(
    "Needs and Pledges",
    "Manage products, program requirements, pledges, deliveries and fulfillment gaps.",
)
with show_errors():
    needs_tab, gap_tab, pledge_tab, delivery_tab, prod_tab = st.tabs(
        ["Open needs & summary", "Gap report", "Pledges", "Deliveries", "Products"]
    )
    with needs_tab:
        needs_and_summary_tab()
    with gap_tab:
        gap_report_tab()
    with pledge_tab:
        pledges_tab()
    with delivery_tab:
        deliveries_tab()
    with prod_tab:
        products_tab()
