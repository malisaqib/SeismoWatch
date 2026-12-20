import pytest
from sign_in import signed_in

LOCATION = {
    "province": "KP",
    "district": "Swat",
    "tehsil": "Bahrain",
    "affected_population": 5000,
    "latitude": 35.21,
    "longitude": 72.55,
}
DISASTER = {
    "disaster_type_id": 1,
    "disaster_name": "Swat flash flood",
    "severity_level": "High",
    "declaration_date": "2026-11-01",
    "projected_end_date": "2027-01-31",
    "locations": [LOCATION],
}
AS_USER_9 = signed_in(9)


@pytest.fixture
def disaster(client):
    response = client.post("/disasters", json=DISASTER, headers=AS_USER_9)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def location_id(disaster):
    return disaster["locations"][0]["location_id"]


def test_declared_disaster_can_be_read_back(client, disaster):
    detail = client.get(f"/disasters/{disaster['disaster_id']}").json()
    assert detail == disaster
    assert detail["disaster_type"] == "Flood"
    assert detail["status"] == "Active"
    assert detail["locations"][0]["tehsil"] == "Bahrain"
    assert detail["locations"][0]["camps"] == []


def test_disaster_without_a_location_is_rejected(client):
    assert client.post("/disasters", json={**DISASTER, "locations": []}).status_code == 422


def test_bad_location_means_no_disaster_is_saved(client):
    before = len(client.get("/disasters").json())
    bad = {**LOCATION, "tehsil": "Nowhere", "latitude": 10}
    response = client.post("/disasters", json={**DISASTER, "locations": [LOCATION, bad]})
    assert response.status_code == 400
    assert "chk_location_latitude" in response.json()["detail"]
    assert len(client.get("/disasters").json()) == before


def test_list_filters_by_status_and_severity(client, disaster):
    found = client.get("/disasters", params={"status": "Active", "severity": "High"}).json()
    assert disaster["disaster_id"] in [row["disaster_id"] for row in found]
    assert {(row["status"], row["severity_level"]) for row in found} == {("Active", "High")}


def test_status_change_appears_in_the_audit_log(client, disaster):
    disaster_id = disaster["disaster_id"]
    changes = {"status": "Closed", "actual_end_date": "2026-12-01"}
    updated = client.patch(f"/disasters/{disaster_id}", json=changes, headers=AS_USER_9).json()
    assert (updated["status"], updated["actual_end_date"]) == ("Closed", "2026-12-01")

    entries = client.get("/audit", params={"table_name": "Disaster", "record_id": disaster_id}).json()
    assert len(entries) == 1
    assert entries[0]["changed_by"] == 9
    assert entries[0]["old_value"] == {"severity_level": "High", "status": "Active"}
    assert entries[0]["new_value"] == {"severity_level": "High", "status": "Closed"}


def test_audit_log_filters(client, disaster):
    disaster_id = disaster["disaster_id"]
    client.patch(f"/disasters/{disaster_id}", json={"severity_level": "Low"}, headers=AS_USER_9)

    def count(**filters):
        return len(client.get("/audit", params={"record_id": disaster_id, **filters}).json())

    day = client.get("/audit", params={"record_id": disaster_id}).json()[0]["changed_at"][:10]
    assert count(date_from=day, date_to=day, changed_by=9) == 1
    assert count(changed_by=8) == 0
    assert count(table_name="Other") == 0
    assert count(date_from="2999-01-01") == 0
    assert count(date_to="2000-01-01") == 0


def test_required_value_cannot_be_cleared(client, disaster):
    response = client.patch(f"/disasters/{disaster['disaster_id']}", json={"disaster_name": None})
    assert response.status_code == 400


def test_same_tehsil_twice_gives_a_clear_error(client, disaster):
    response = client.post(f"/disasters/{disaster['disaster_id']}/locations", json=LOCATION)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_camp_can_be_added_and_updated(client, disaster, location_id):
    camps = f"/locations/{location_id}/camps"
    camp = {"camp_no": 3, "camp_name": "Bahrain School", "capacity": 250}
    assert client.post(camps, json=camp).json()["camp_status"] == "Open"
    assert client.post(camps, json=camp).status_code == 400
    assert client.patch(f"{camps}/3", json={"camp_status": "Full"}).json()["camp_status"] == "Full"
    detail = client.get(f"/disasters/{disaster['disaster_id']}").json()
    assert [row["camp_no"] for row in detail["locations"][0]["camps"]] == [3]


def test_location_can_be_updated_and_mapped(client, location_id):
    changes = {"affected_population": 7000, "location_status": "Cleared"}
    updated = client.patch(f"/locations/{location_id}", json=changes).json()
    assert (updated["affected_population"], updated["location_status"]) == (7000, "Cleared")
    mapped = {row["location_id"]: row for row in client.get("/locations").json()}
    assert mapped[location_id]["disaster_name"] == "Swat flash flood"
    assert mapped[location_id]["latitude"] == 35.21


def test_disaster_types_can_be_added_once(client):
    new_type = {"type_name": "Avalanche", "description": "Snow slide"}
    assert client.post("/disaster-types", json=new_type).status_code == 201
    assert client.post("/disaster-types", json=new_type).status_code == 400
    assert "Avalanche" in [row["type_name"] for row in client.get("/disaster-types").json()]


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("GET", "/disasters/99999", None),
        ("PATCH", "/disasters/99999", {"status": "Closed"}),
        ("POST", "/disasters/99999/locations", LOCATION),
        ("PATCH", "/locations/99999", {"location_status": "Cleared"}),
        ("POST", "/locations/99999/camps", {"camp_no": 1, "camp_name": "X", "capacity": 1}),
        ("PATCH", "/locations/1/camps/99", {"camp_status": "Full"}),
    ],
)
def test_missing_records_give_404(client, method, path, body):
    assert client.request(method, path, json=body).status_code == 404


def test_number_too_large_for_the_database_is_rejected(client, location_id):
    response = client.patch(f"/locations/{location_id}", json={"affected_population": 9_999_999_999})
    assert response.status_code == 400


def test_impact_explains_when_other_packs_are_missing(client):
    response = client.get("/disasters/1/impact")
    if response.status_code == 503:
        assert "not been built yet" in response.json()["detail"]
    else:
        assert response.json()["affected_population"] == 715_000
