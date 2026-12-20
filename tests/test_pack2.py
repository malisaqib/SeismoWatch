from uuid import uuid4

import pytest

from app.database import get_cursor
from sign_in import signed_in

ADMIN_HEADERS = signed_in(1)


def test_admin_can_have_no_organization_and_password_is_hashed(client, needs_tables):
    needs_tables("SystemUser")
    email = f"pack2-{uuid4().hex}@example.test"
    password = "test-only-password"

    response = client.post(
        "/users",
        headers=ADMIN_HEADERS,
        json={
            "full_name": "Pack 2 Test Administrator",
            "email": email,
            "password": password,
            "role": "Admin",
            "org_id": None,
        },
    )
    assert response.status_code == 201, response.text
    user = response.json()
    assert user["org_id"] is None
    assert "password_hash" not in user

    with get_cursor() as cursor:
        cursor.execute(
            "SELECT password_hash FROM SystemUser WHERE user_id = %s",
            (user["user_id"],),
        )
        row = cursor.fetchone()
    assert row is not None, f"SystemUser not found for {email}: {response.text}"
    stored_hash = row["password_hash"]
    assert stored_hash.startswith("pbkdf2_sha256$600000$")
    assert password not in stored_hash


def test_non_admin_without_organization_is_rejected(client):
    response = client.post(
        "/users",
        headers=ADMIN_HEADERS,
        json={
            "full_name": "Unattached Field Officer",
            "email": f"pack2-{uuid4().hex}@example.test",
            "password": "test-only-password",
            "role": "FieldOfficer",
            "org_id": None,
        },
    )
    assert response.status_code == 422
    assert "need an organization" in response.text


@pytest.mark.parametrize(
    "user_id, program_id, expected_detail",
    [
        ("5", 1, "Organization must be Approved"),
        ("2", 3, "Relief program must be Active"),
        ("2", 1, "already enrolled"),
    ],
)
def test_sp1_rejects_ineligible_or_duplicate_enrollment(
    client, needs_tables, user_id, program_id, expected_detail
):
    needs_tables("Organization", "SystemUser", "ReliefProgram", "ProgramEnrollment")
    response = client.post(
        f"/programs/{program_id}/enroll",
        headers=signed_in(user_id),
    )
    assert response.status_code == 400
    assert expected_detail in response.json()["detail"]


def test_approval_records_admin_and_date(client, root, needs_tables):
    needs_tables("Organization", "SystemUser")
    try:
        response = client.patch(
            "/organizations/4/approval",
            headers=ADMIN_HEADERS,
            json={"approval_status": "Approved"},
        )
        assert response.status_code == 200, response.text
        organization = response.json()
        assert organization["approval_status"] == "Approved"
        assert organization["approved_by"] == 1
        assert organization["approval_date"] is not None
    finally:
        root.execute(
            """UPDATE Organization
                  SET approval_status = 'Pending',
                      approved_by = NULL,
                      approval_date = NULL
                WHERE org_id = 4"""
        )


def test_reliability_counts_multiple_deliveries_once_per_commitment(
    client, root, needs_tables
):
    needs_tables(
        "Product",
        "ResourceRequirement",
        "Commitment",
        "Fulfillment",
        "OrgInventory",
    )
    suffix = uuid4().hex
    product_id = None

    try:
        root.execute(
            """INSERT INTO Product
                   (product_name, category, unit_of_measure,
                    redistribution_interval_days, is_active)
               VALUES (%s, 'Food', 'packs', 0, TRUE)""",
            (f"Pack 2 test product {suffix}",),
        )
        product_id = root.lastrowid
        root.execute(
            """INSERT INTO ResourceRequirement
                   (program_id, location_id, product_id, quantity_required,
                    quantity_committed, quantity_fulfilled, priority,
                    fulfillment_status, needed_by_date)
               VALUES (1, 4, %s, 10, 10, 0, 'High', 'Unfulfilled', '2027-01-31')""",
            (product_id,),
        )
        requirement_id = root.lastrowid
        root.execute(
            """INSERT INTO Commitment
                   (requirement_id, org_id, quantity_committed, commitment_date,
                    expected_delivery_date, commitment_status)
               VALUES (%s, 1, 10, '2026-10-01', '2026-10-15', 'Active')""",
            (requirement_id,),
        )
        commitment_id = root.lastrowid
        root.execute(
            """INSERT INTO Fulfillment
                   (commitment_id, quantity_delivered, delivery_date, delivery_method)
               VALUES (%s, 3, '2026-10-05', 'Direct'),
                      (%s, 2, '2026-10-08', 'Direct')""",
            (commitment_id, commitment_id),
        )
        # The API uses its own connection, which only sees committed rows.
        root.execute("COMMIT")

        response = client.get("/organizations/1/reliability")
        assert response.status_code == 200, response.text
        report = response.json()
        assert report["quantity_committed"] == 10
        assert report["quantity_delivered"] == 5
        assert report["reliability_ratio"] == pytest.approx(0.5)
    finally:
        if product_id is not None:
            root.execute(
                """DELETE f
                     FROM Fulfillment f
                     JOIN Commitment c ON c.commitment_id = f.commitment_id
                     JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
                    WHERE rr.product_id = %s""",
                (product_id,),
            )
            root.execute(
                """DELETE c
                     FROM Commitment c
                     JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
                    WHERE rr.product_id = %s""",
                (product_id,),
            )
            root.execute(
                "DELETE FROM ResourceRequirement WHERE product_id = %s",
                (product_id,),
            )
            root.execute("DELETE FROM OrgInventory WHERE product_id = %s", (product_id,))
            root.execute("DELETE FROM Product WHERE product_id = %s", (product_id,))
            root.execute("COMMIT")
