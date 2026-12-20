"""Sign-in, tokens, and the rule that an organization's details match its type."""

import pytest
from mysql.connector import Error
from sign_in import signed_in

from app.security import hash_password, make_token, read_token, verify_password

DEMO_PASSWORD = "seismowatch-demo"


def test_password_hash_round_trip():
    stored = hash_password("correct horse")
    assert stored.startswith("pbkdf2_sha256$")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong horse", stored)
    assert not verify_password("anything", "not a hash")


def test_token_cannot_be_changed():
    token = make_token(4)
    assert read_token(token) == 4
    payload, signature = token.split(".")
    other_payload = make_token(1).split(".")[0]
    assert read_token(f"{other_payload}.{signature}") is None
    assert read_token("garbage") is None


def test_sample_admin_can_sign_in(client):
    response = client.post(
        "/auth/login", json={"email": "admin@example.test", "password": DEMO_PASSWORD}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["user"]["role"] == "Admin"
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['token']}"})
    assert me.json()["email"] == "admin@example.test"


@pytest.mark.parametrize(
    "email, password",
    [("admin@example.test", "not-the-password"), ("nobody@example.test", DEMO_PASSWORD)],
)
def test_wrong_details_are_refused_with_one_message(client, email, password):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "Wrong email or password."


def test_bad_token_is_refused(client):
    response = client.get("/users", headers={"Authorization": "Bearer made.up"})
    assert response.status_code == 401


def test_typed_user_id_is_no_longer_trusted(client):
    response = client.get("/users", headers={"X-User-Id": "1"})
    assert response.status_code == 401
    assert client.get("/users", headers=signed_in(1)).status_code == 200


def test_ngo_details_on_a_government_organization_are_rejected(root):
    with pytest.raises(Error, match="Only an NGO can have NGO details"):
        root.execute(
            """INSERT INTO NonGovernmentOrg
                   (org_id, registration_number, registration_authority, focus_area)
               VALUES (1, 'TEST-NGO-X', 'Test authority', 'Food')"""
        )


def test_government_details_on_an_ngo_are_rejected(root):
    with pytest.raises(Error, match="Only a Government organization"):
        root.execute(
            "INSERT INTO GovernmentUnit (org_id, government_tier) VALUES (3, 'District')"
        )


def test_organization_type_cannot_change(root):
    with pytest.raises(Error, match="type cannot be changed"):
        root.execute("UPDATE Organization SET org_type = 'NGO' WHERE org_id = 1")
