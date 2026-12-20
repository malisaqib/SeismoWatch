"""Pack 3 tests: products, requirements, T1/T3/T4, SP2, CancelCommitment, SP4, API and UI."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import threading
from uuid import uuid4

import mysql.connector
import pytest
import requests
from mysql.connector import Error, errorcode
from streamlit.testing.v1 import AppTest

ADMIN_HEADERS = {"X-User-Id": "1"}
NDMA_HEADERS = {"X-User-Id": "2"}  # org_id = 1, enrolled in program 1 (Active)
PDMA_HEADERS = {"X-User-Id": "3"}  # org_id = 2, enrolled in program 2 (Active)
EDHI_HEADERS = {"X-User-Id": "4"}  # org_id = 3, enrolled in programs 1 and 2 (Active)
PENDING_HEADERS = {"X-User-Id": "5"}  # org_id = 4, Pending (not enrolled)
UI = Path(__file__).resolve().parent.parent / "ui"


def connect_root(settings):
    return mysql.connector.connect(
        host=settings["MYSQL_HOST"],
        port=int(settings["MYSQL_PORT"]),
        database=settings["MYSQL_DATABASE"],
        user="root",
        password=settings["MYSQL_ROOT_PASSWORD"],
        autocommit=False,
    )


def create_fixture_data(settings, *, required=100, stock_org3=100, stock_org2=100, program_id=1, location_id=4):
    """Create an isolated product, requirement and stock rows, committed for multi-connection tests."""
    conn = connect_root(settings)
    cur = conn.cursor(dictionary=True, buffered=True)
    suffix = uuid4().hex[:10]
    future_date = (date.today() + timedelta(days=30)).isoformat()
    try:
        cur.execute(
            """INSERT INTO Product
                   (product_name, category, unit_of_measure, redistribution_interval_days, is_active)
               VALUES (%s, 'Food', 'packs', 7, TRUE)""",
            (f"Pack3 Test Item {suffix}",),
        )
        product_id = cur.lastrowid

        cur.execute(
            """INSERT INTO ResourceRequirement
                   (program_id, location_id, product_id, quantity_required,
                    quantity_committed, quantity_fulfilled, priority, fulfillment_status, needed_by_date)
               VALUES (%s, %s, %s, %s, 0, 0, 'Critical', 'Unfulfilled', %s)""",
            (program_id, location_id, product_id, required, future_date),
        )
        requirement_id = cur.lastrowid

        cur.execute(
            """INSERT INTO OrgInventory (org_id, product_id, quantity_available)
               VALUES (3, %s, %s), (2, %s, %s)""",
            (product_id, stock_org3, product_id, stock_org2),
        )
        conn.commit()
        return {
            "product_id": product_id,
            "requirement_id": requirement_id,
            "future_date": future_date,
        }
    finally:
        cur.close()
        conn.close()


def cleanup_fixture_data(settings, product_id):
    conn = connect_root(settings)
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            """DELETE f FROM Fulfillment f
                 JOIN Commitment c ON c.commitment_id = f.commitment_id
                 JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
                WHERE rr.product_id = %s""",
            (product_id,),
        )
        cur.execute(
            """DELETE c FROM Commitment c
                 JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
                WHERE rr.product_id = %s""",
            (product_id,),
        )
        cur.execute("DELETE FROM ResourceRequirement WHERE product_id = %s", (product_id,))
        cur.execute("DELETE FROM OrgInventory WHERE product_id = %s", (product_id,))
        cur.execute("DELETE FROM Product WHERE product_id = %s", (product_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()


@pytest.fixture
def isolated_req(settings, needs_tables):
    needs_tables("Product", "ResourceRequirement", "Commitment", "Fulfillment", "OrgInventory")
    data = create_fixture_data(settings, required=100, stock_org3=80, stock_org2=80)
    try:
        yield data
    finally:
        cleanup_fixture_data(settings, data["product_id"])


def read_state(settings, product_id, requirement_id, org_id=3):
    conn = connect_root(settings)
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT quantity_required, quantity_committed, quantity_fulfilled, fulfillment_status "
            "FROM ResourceRequirement WHERE requirement_id = %s",
            (requirement_id,),
        )
        req = cur.fetchone()
        cur.execute(
            "SELECT quantity_available FROM OrgInventory WHERE org_id = %s AND product_id = %s",
            (org_id, product_id),
        )
        inv = cur.fetchone()
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM Commitment WHERE requirement_id = %s",
            (requirement_id,),
        )
        commitments = cur.fetchone()["cnt"]
        return req, (inv["quantity_available"] if inv else None), commitments
    finally:
        cur.close()
        conn.close()


# ── T4: Same disaster constraint on ResourceRequirement (FR-D04) ──────────────


def test_t4_rejects_location_from_different_disaster_on_insert_and_update(
    root, needs_tables
):
    needs_tables("Product", "ResourceRequirement")
    future = (date.today() + timedelta(days=20)).isoformat()
    root.execute(
        """INSERT INTO Product (product_name, category, unit_of_measure, redistribution_interval_days)
           VALUES (%s, 'WASH', 'kits', 0)""",
        (f"T4 product {uuid4().hex}",),
    )
    product_id = root.lastrowid

    # Program 1 belongs to disaster 2; location 6 belongs to disaster 3.
    with pytest.raises(Error) as caught:
        root.execute(
            """INSERT INTO ResourceRequirement
                   (program_id, location_id, product_id, quantity_required, priority, needed_by_date)
               VALUES (1, 6, %s, 20, 'High', %s)""",
            (product_id, future),
        )
    assert caught.value.sqlstate == "45000"
    assert "same disaster" in caught.value.msg

    # Valid insert (location 4 belongs to disaster 2), then invalid update to location 6.
    root.execute(
        """INSERT INTO ResourceRequirement
               (program_id, location_id, product_id, quantity_required, priority, needed_by_date)
           VALUES (1, 4, %s, 20, 'High', %s)""",
        (product_id, future),
    )
    requirement_id = root.lastrowid
    with pytest.raises(Error) as caught_update:
        root.execute(
            "UPDATE ResourceRequirement SET location_id = 6 WHERE requirement_id = %s",
            (requirement_id,),
        )
    assert caught_update.value.sqlstate == "45000"
    assert "same disaster" in caught_update.value.msg


def test_t4_api_rejects_mismatched_disaster_location(client, needs_tables):
    needs_tables("Product", "ResourceRequirement")
    response = client.post(
        "/requirements",
        headers=ADMIN_HEADERS,
        json={
            "program_id": 1,
            "location_id": 6,
            "product_id": 1,
            "quantity_required": 10,
            "priority": "High",
            "needed_by_date": (date.today() + timedelta(days=15)).isoformat(),
        },
    )
    assert response.status_code == 400
    assert "same disaster" in response.json()["detail"]


# ── SP2: CommitToRequirement rules (FR-D06, FR-O05) ───────────────────────────


def test_sp2_rejects_over_stock_over_requirement_unenrolled_and_inactive(
    settings, needs_tables
):
    needs_tables("Product", "ResourceRequirement", "Commitment", "OrgInventory")
    data = create_fixture_data(settings, required=50, stock_org3=30, stock_org2=60)
    planning_data = create_fixture_data(
        settings, required=20, stock_org3=50, stock_org2=50, program_id=3, location_id=4
    )
    try:
        conn = connect_root(settings)
        cur = conn.cursor(dictionary=True, buffered=True)
        try:
            # 1. More than stock (org 3 has 30, asks for 35)
            with pytest.raises(Error) as e_stock:
                cur.callproc(
                    "CommitToRequirement", (3, data["requirement_id"], 35, data["future_date"])
                )
            assert e_stock.value.sqlstate == "45000"
            assert "inventory" in e_stock.value.msg.lower()

            # 2. Unenrolled org (org 2 has 60 stock, not enrolled in program 1)
            with pytest.raises(Error) as e_req:
                cur.callproc(
                    "CommitToRequirement", (2, data["requirement_id"], 30, data["future_date"])
                )
            assert e_req.value.sqlstate == "45000"
            assert "enrolled" in e_req.value.msg.lower()

            # Verify rolled back state: org 3 still has 30 stock, 0 committed, 0 commitments.
            req, stock, count = read_state(settings, data["product_id"], data["requirement_id"], 3)
            assert req["quantity_committed"] == 0
            assert stock == 30
            assert count == 0

            # 3. Valid pledge by enrolled org 3 for 20 leaves 30 remaining;
            #    trying to pledge 35 exceeds remaining requirement (30) even if stock were enough.
            cur2 = conn.cursor(dictionary=True, buffered=True)
            cur2.execute(
                "UPDATE OrgInventory SET quantity_available = 100 WHERE org_id = 3 AND product_id = %s",
                (data["product_id"],),
            )
            conn.commit()
            cur2.callproc("CommitToRequirement", (3, data["requirement_id"], 20, data["future_date"]))
            for r in cur2.stored_results():
                r.fetchall()
            with pytest.raises(Error) as e_exceed:
                cur2.callproc("CommitToRequirement", (3, data["requirement_id"], 31, data["future_date"]))
            assert e_exceed.value.sqlstate == "45000"
            assert "remaining required" in e_exceed.value.msg.lower()

            req, stock, count = read_state(settings, data["product_id"], data["requirement_id"], 3)
            assert req["quantity_committed"] == 20
            assert stock == 80
            assert count == 1

            # 4. Non-Active (Planning) program is rejected.
            with pytest.raises(Error) as e_prog:
                cur2.callproc(
                    "CommitToRequirement",
                    (3, planning_data["requirement_id"], 5, planning_data["future_date"]),
                )
            assert e_prog.value.sqlstate == "45000"
            assert "Active" in e_prog.value.msg
            cur2.close()
        finally:
            cur.close()
            conn.close()
    finally:
        cleanup_fixture_data(settings, data["product_id"])
        cleanup_fixture_data(settings, planning_data["product_id"])


def test_sp2_concurrent_last_units_only_one_succeeds(settings, needs_tables):
    """Two organizations racing for the last 10 units cannot both succeed."""
    needs_tables("Product", "ResourceRequirement", "Commitment", "OrgInventory", "ProgramEnrollment")
    data = create_fixture_data(settings, required=10, stock_org3=10, stock_org2=10)
    # Temporarily enroll org 2 in program 1 so both org 2 and org 3 are eligible.
    setup = connect_root(settings)
    setup_cur = setup.cursor()
    setup_cur.execute(
        """INSERT INTO ProgramEnrollment (program_id, org_id, enrolled_date, enrollment_status)
           VALUES (1, 2, CURRENT_DATE, 'Active')"""
    )
    enrollment_id = setup_cur.lastrowid
    setup.commit()
    setup_cur.close()
    setup.close()

    barrier = threading.Barrier(2)

    def attempt(org_id):
        conn = connect_root(settings)
        cur = conn.cursor()
        try:
            barrier.wait(timeout=10)
            cur.callproc(
                "CommitToRequirement", (org_id, data["requirement_id"], 10, data["future_date"])
            )
            for res in cur.stored_results():
                res.fetchall()
            return ("ok", None)
        except Error as exc:
            return ("err", exc.msg)
        finally:
            cur.close()
            conn.close()

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, [2, 3]))
        outcomes = [status for status, _ in results]
        assert outcomes.count("ok") == 1, results
        assert outcomes.count("err") == 1, results

        req, _, count = read_state(settings, data["product_id"], data["requirement_id"], 3)
        assert req["quantity_committed"] == 10
        assert count == 1
    finally:
        cleanup_fixture_data(settings, data["product_id"])
        teardown = connect_root(settings)
        teardown_cur = teardown.cursor()
        teardown_cur.execute("DELETE FROM ProgramEnrollment WHERE enrollment_id = %s", (enrollment_id,))
        teardown.commit()
        teardown_cur.close()
        teardown.close()


# ── T1 + T3: Partial deliveries, status transitions and over-delivery (FR-D01, FR-D03) ──


def test_t1_and_t3_two_part_delivery_and_over_delivery_blocked(settings, isolated_req):
    conn = connect_root(settings)
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.callproc(
            "CommitToRequirement",
            (3, isolated_req["requirement_id"], 60, isolated_req["future_date"]),
        )
        commitment_id = next(iter(cur.stored_results())).fetchone()["commitment_id"]

        # Part 1: 25 of 60 committed (and 100 required)
        cur.execute(
            """INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_date, delivery_method)
               VALUES (%s, 25, CURRENT_DATE, 'Direct')""",
            (commitment_id,),
        )
        conn.commit()
        req, _, _ = read_state(settings, isolated_req["product_id"], isolated_req["requirement_id"])
        assert req["quantity_committed"] == 60
        assert req["quantity_fulfilled"] == 25
        assert req["fulfillment_status"] == "Partially Fulfilled"

        # Over-delivery: 25 + 40 = 65 > 60 committed -> rejected by T3
        with pytest.raises(Error) as caught:
            cur.execute(
                """INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_date, delivery_method)
                   VALUES (%s, 40, CURRENT_DATE, 'At Camp')""",
                (commitment_id,),
            )
        assert caught.value.sqlstate == "45000"
        assert "exceed" in caught.value.msg.lower()

        # Part 2: 35 completes the 60 commitment (requirement still 60/100 Partially Fulfilled)
        cur.execute(
            """INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_date, delivery_method)
               VALUES (%s, 35, CURRENT_DATE, 'Via Warehouse')""",
            (commitment_id,),
        )
        conn.commit()

        cur.execute(
            "SELECT commitment_status FROM Commitment WHERE commitment_id = %s",
            (commitment_id,),
        )
        assert cur.fetchone()["commitment_status"] == "Fulfilled"
        req, _, _ = read_state(settings, isolated_req["product_id"], isolated_req["requirement_id"])
        assert req["quantity_committed"] == 60
        assert req["quantity_fulfilled"] == 60
        assert req["fulfillment_status"] == "Partially Fulfilled"

        # Deliver remaining 40 (new commitment from org 3 is impossible because stock=20; top up stock).
        cur.execute(
            "UPDATE OrgInventory SET quantity_available = 40 WHERE org_id = 3 AND product_id = %s",
            (isolated_req["product_id"],),
        )
        conn.commit()
        cur.callproc(
            "CommitToRequirement",
            (3, isolated_req["requirement_id"], 40, isolated_req["future_date"]),
        )
        c2 = next(iter(cur.stored_results())).fetchone()["commitment_id"]
        cur.execute(
            """INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_date, delivery_method)
               VALUES (%s, 40, CURRENT_DATE, 'Direct')""",
            (c2,),
        )
        conn.commit()
        req, _, _ = read_state(settings, isolated_req["product_id"], isolated_req["requirement_id"])
        assert req["quantity_committed"] == 100
        assert req["quantity_fulfilled"] == 100
        assert req["fulfillment_status"] == "Fulfilled"
    finally:
        cur.close()
        conn.close()


# ── CancelCommitment after partial delivery (FR-O06) ─────────────────────────


def test_cancel_commitment_after_partial_delivery_returns_undelivered_only(
    settings, isolated_req
):
    conn = connect_root(settings)
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        # Stock starts at 80; pledge 50 -> stock 30, committed 50.
        cur.callproc(
            "CommitToRequirement",
            (3, isolated_req["requirement_id"], 50, isolated_req["future_date"]),
        )
        commitment_id = next(iter(cur.stored_results())).fetchone()["commitment_id"]

        # Deliver 20 -> fulfilled 20, undelivered 30.
        cur.execute(
            """INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_date, delivery_method)
               VALUES (%s, 20, CURRENT_DATE, 'Direct')""",
            (commitment_id,),
        )
        conn.commit()

        # Cancel -> returns 30 to stock (30+30=60), lowers committed (50-30=20), preserves fulfilled (20).
        cur.callproc("CancelCommitment", (commitment_id,))
        outcome = next(iter(cur.stored_results())).fetchone()
        assert outcome["quantity_delivered"] == 20
        assert outcome["quantity_returned"] == 30

        req, stock, _ = read_state(settings, isolated_req["product_id"], isolated_req["requirement_id"])
        assert req["quantity_committed"] == 20
        assert req["quantity_fulfilled"] == 20
        assert stock == 60

        # Cannot deliver against a cancelled commitment (T3).
        with pytest.raises(Error) as e_del:
            cur.execute(
                """INSERT INTO Fulfillment (commitment_id, quantity_delivered, delivery_date, delivery_method)
                   VALUES (%s, 5, CURRENT_DATE, 'Direct')""",
                (commitment_id,),
            )
        assert e_del.value.sqlstate == "45000"
        assert "cancelled" in e_del.value.msg.lower()

        # Cannot cancel a second time.
        with pytest.raises(Error) as e_dup:
            cur.callproc("CancelCommitment", (commitment_id,))
        assert e_dup.value.sqlstate == "45000"
        assert "already cancelled" in e_dup.value.msg.lower()
    finally:
        cur.close()
        conn.close()


# ── RequirementGapView & SP4 (FR-D08, FR-D09, FR-R01, FR-R02) ────────────────


def test_gap_view_and_sp4_filtering_and_ordering(root, needs_tables):
    needs_tables("ResourceRequirement", "RequirementGapView")
    root.execute("SELECT * FROM RequirementGapView WHERE requirement_id = 2")
    req2 = root.fetchone()
    assert req2["quantity_required"] == 80
    assert req2["quantity_fulfilled"] == 80
    assert float(req2["fulfillment_pct"]) == 100.0
    assert req2["unmet_quantity"] == 0

    root.execute("SELECT * FROM RequirementGapView WHERE requirement_id = 5")
    req5 = root.fetchone()
    assert float(req5["fulfillment_pct"]) == 75.0

    # At 70% threshold, neither req 2 (100%) nor req 5 (75%) appears; rows sorted by unmet_quantity DESC.
    root.callproc("GenerateRequirementGapReport", (None, 70))
    rows = []
    for result in root.stored_results():
        cols = result.column_names
        rows.extend(
            row if isinstance(row, dict) else dict(zip(cols, row))
            for row in result.fetchall()
        )
    ids = [r["requirement_id"] for r in rows]
    assert 2 not in ids
    assert 5 not in ids
    assert 1 in ids and 4 in ids and 3 in ids and 6 in ids
    unmet = [r["unmet_quantity"] for r in rows]
    assert unmet == sorted(unmet, reverse=True)


# ── Restricted app account privileges ─────────────────────────────────────────


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO Commitment (requirement_id, org_id, quantity_committed, expected_delivery_date) "
        "VALUES (1, 3, 1, DATE_ADD(CURRENT_DATE, INTERVAL 5 DAY))",
        "UPDATE ResourceRequirement SET quantity_committed = 999 WHERE requirement_id = 1",
        "UPDATE ResourceRequirement SET quantity_fulfilled = 999 WHERE requirement_id = 1",
        "UPDATE ResourceRequirement SET fulfillment_status = 'Fulfilled' WHERE requirement_id = 1",
        "UPDATE Fulfillment SET quantity_delivered = 999 WHERE fulfillment_id = 1",
    ],
)
def test_app_account_cannot_bypass_rules(app_user, needs_tables, sql):
    needs_tables("ResourceRequirement", "Commitment", "Fulfillment")
    with pytest.raises(Error) as caught:
        app_user.execute(sql)
    assert caught.value.errno in (
        errorcode.ER_TABLEACCESS_DENIED_ERROR,
        errorcode.ER_COLUMNACCESS_DENIED_ERROR,
    )


# ── API route tests (Products, Requirements, Commitments, Fulfillments) ───────


def test_api_products_requirements_pledge_deliver_verify_and_cancel(client, settings, needs_tables):
    needs_tables("Product", "ResourceRequirement", "Commitment", "Fulfillment", "OrgInventory")
    suffix = uuid4().hex[:8]
    product_id = None
    try:
        # Non-admin cannot add product.
        denied = client.post(
            "/products",
            headers=EDHI_HEADERS,
            json={"product_name": f"Denied {suffix}", "category": "Food", "unit_of_measure": "packs"},
        )
        assert denied.status_code == 403

        # Admin adds, updates and lists product.
        created_prod = client.post(
            "/products",
            headers=ADMIN_HEADERS,
            json={
                "product_name": f"API Pack3 Kit {suffix}",
                "category": "WASH",
                "unit_of_measure": "kits",
                "redistribution_interval_days": 14,
            },
        )
        assert created_prod.status_code == 201, created_prod.text
        product_id = created_prod.json()["product_id"]

        patched = client.patch(
            f"/products/{product_id}",
            headers=ADMIN_HEADERS,
            json={"redistribution_interval_days": 21},
        )
        assert patched.status_code == 200
        assert patched.json()["redistribution_interval_days"] == 21

        # Give org 3 stock via inventory endpoint.
        inv = client.post(
            "/organizations/3/inventory",
            headers=EDHI_HEADERS,
            json={"product_id": product_id, "quantity_available": 50},
        )
        assert inv.status_code == 200, inv.text

        # Admin creates requirement in program 1 / location 4 (same disaster 2).
        req_resp = client.post(
            "/requirements",
            headers=ADMIN_HEADERS,
            json={
                "program_id": 1,
                "location_id": 4,
                "product_id": product_id,
                "quantity_required": 40,
                "priority": "Critical",
                "needed_by_date": (date.today() + timedelta(days=20)).isoformat(),
            },
        )
        assert req_resp.status_code == 201, req_resp.text
        req_id = req_resp.json()["requirement_id"]

        # Browse open needs filtered by district + category + priority.
        listed = client.get(
            "/requirements",
            params={"open_only": True, "district": "Harnai", "category": "WASH", "priority": "Critical"},
        )
        assert listed.status_code == 200
        assert req_id in [row["requirement_id"] for row in listed.json()]

        # Gap report endpoint works.
        gap = client.get("/requirements/gap-report", params={"program_id": 1, "threshold_pct": 70})
        assert gap.status_code == 200
        assert req_id in [row["requirement_id"] for row in gap.json()]

        # Summary endpoint works.
        summary = client.get("/requirements/summary", params={"program_id": 1})
        assert summary.status_code == 200
        assert req_id in [row["requirement_id"] for row in summary.json()]

        # Lowering quantity_required below committed fails with 400 after pledge.
        pledge = client.post(
            "/commitments",
            headers=EDHI_HEADERS,
            json={"requirement_id": req_id, "quantity_committed": 30},
        )
        assert pledge.status_code == 201, pledge.text
        commitment_id = pledge.json()["commitment_id"]

        too_low = client.patch(
            f"/requirements/{req_id}",
            headers=ADMIN_HEADERS,
            json={"quantity_required": 20},
        )
        assert too_low.status_code == 400

        # Another org cannot log delivery on Edhi's commitment.
        wrong_org = client.post(
            f"/commitments/{commitment_id}/fulfillments",
            headers=NDMA_HEADERS,
            json={"quantity_delivered": 5, "delivery_method": "Direct"},
        )
        assert wrong_org.status_code == 403

        # Edhi logs partial delivery (10 of 30).
        delivery = client.post(
            f"/commitments/{commitment_id}/fulfillments",
            headers=EDHI_HEADERS,
            json={"quantity_delivered": 10, "delivery_method": "Direct"},
        )
        assert delivery.status_code == 201, delivery.text
        fulfillment_id = delivery.json()["fulfillment_id"]

        # Admin verifies delivery; verifying twice returns 409.
        verify = client.post(f"/fulfillments/{fulfillment_id}/verify", headers=ADMIN_HEADERS)
        assert verify.status_code == 200
        assert verify.json()["verified_by"] == 1
        assert verify.json()["verified_at"] is not None

        verify_again = client.post(f"/fulfillments/{fulfillment_id}/verify", headers=ADMIN_HEADERS)
        assert verify_again.status_code == 409

        # Cancel commitment returns the remaining 20 units.
        cancelled = client.post(f"/commitments/{commitment_id}/cancel", headers=EDHI_HEADERS)
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["quantity_delivered"] == 10
        assert cancelled.json()["quantity_returned"] == 20

        # Retire product.
        retired = client.post(f"/products/{product_id}/retire", headers=ADMIN_HEADERS)
        assert retired.status_code == 200
        assert retired.json()["is_active"] is False

        # Pending/unenrolled user cannot pledge.
        pending_pledge = client.post(
            "/commitments",
            headers=PENDING_HEADERS,
            json={"requirement_id": req_id, "quantity_committed": 5},
        )
        assert pending_pledge.status_code == 400
    finally:
        if product_id is not None:
            cleanup_fixture_data(settings, product_id)


# ── Streamlit UI smoke test ───────────────────────────────────────────────────


def test_needs_and_pledges_page_opens(client, monkeypatch, needs_tables):
    needs_tables("Product", "ResourceRequirement", "Commitment", "Fulfillment")

    def send(method, url, **kwargs):
        kwargs.pop("timeout")
        response = client.request(method, url, **kwargs)
        response.ok = response.status_code < 400
        return response

    monkeypatch.setattr(requests, "request", send)
    monkeypatch.syspath_prepend(str(UI))
    page = AppTest.from_file(str(UI / "pages/5_Needs_and_Pledges.py"), default_timeout=30).run()
    assert not page.exception
    assert not page.error
