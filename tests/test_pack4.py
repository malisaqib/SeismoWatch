"""Pack 4 tests: field teams, households and aid (T4, SP3, views, routes).

SQL rules are tested through `root`, which undoes its changes. Anything that goes
through the API stays in the test database until the next run, so each test
creates its own households with their own CNICs.
"""

from datetime import date, timedelta
from uuid import uuid4

import pytest
from mysql.connector import Error, errorcode
from sign_in import signed_in

USER = signed_in(1)
EDHI = 3  # organization 3 is enrolled in programs 1 and 2
FOOD_PACK = 1  # redistribution interval: 30 days
ORS = 2  # redistribution interval: 7 days

ADD_HOUSEHOLD = """
    INSERT INTO Beneficiary
        (head_cnic, location_id, camp_no, head_name, contact_number, family_size,
         origin_village, origin_tehsil, origin_district, displacement_status)
    VALUES (%s, %s, %s, 'Test head', '+92-300-0000000', 4,
            'Village', 'Tehsil', 'District', 'Displaced')
"""
ADD_TEAM = """
    INSERT INTO FieldTeam
        (org_id, program_id, location_id, team_name, leader_name, leader_phone, headcount)
    VALUES (3, %s, %s, 'Test team', 'Test leader', '+92-300-0000001', 5)
"""


def new_cnic():
    return f"{uuid4().int % 10**13:013d}"


def assert_rejected(cursor, expected_error, sql, values=()):
    with pytest.raises(Error) as caught:
        cursor.execute(sql, values)
    assert caught.value.errno == expected_error
    return caught.value


def household(location_id=4, **overrides):
    return {
        "head_cnic": new_cnic(),
        "location_id": location_id,
        "head_name": "Test head",
        "contact_number": "+92-300-0000000",
        "family_size": 4,
        "origin_village": "Village",
        "origin_tehsil": "Tehsil",
        "origin_district": "District",
        "displacement_status": "Displaced",
        **overrides,
    }


def register(client, location_id=4, **overrides):
    response = client.post("/beneficiaries", json=household(location_id, **overrides), headers=USER)
    assert response.status_code == 201, response.text
    return response.json()


def give(client, beneficiary_id, product_id=FOOD_PACK, program_id=1, on=None, **overrides):
    body = {
        "program_id": program_id,
        "product_id": product_id,
        "org_id": EDHI,
        "quantity_distributed": 1,
        **({"distribution_date": on} if on else {}),
        **overrides,
    }
    return client.post(f"/beneficiaries/{beneficiary_id}/aid", json=body, headers=USER)


@pytest.fixture
def new_location(client):
    """A place of its own, so counts do not depend on the sample data."""
    disaster = {
        "disaster_type_id": 1,
        "disaster_name": f"Pack 4 test {uuid4().hex[:8]}",
        "severity_level": "Low",
        "declaration_date": "2026-11-01",
        "projected_end_date": "2027-01-31",
        "locations": [
            {
                "province": "KP",
                "district": "Swat",
                "tehsil": "Bahrain",
                "affected_population": 100,
                "latitude": 35.2,
                "longitude": 72.5,
            }
        ],
    }
    response = client.post("/disasters", json=disaster, headers=USER)
    assert response.status_code == 201, response.text
    return response.json()["locations"][0]["location_id"]


# ---------- Households: camp and CNIC rules (FR-B01) ----------


def test_camp_from_another_location_is_rejected(root):
    # Camp 2 exists at location 4, but location 6 has only camp 1.
    assert_rejected(root, errorcode.ER_NO_REFERENCED_ROW_2, ADD_HOUSEHOLD, (new_cnic(), 6, 2))


def test_camp_in_the_households_own_location_is_accepted(root):
    root.execute(ADD_HOUSEHOLD, (new_cnic(), 4, 2))


def test_household_without_a_camp_is_accepted(root):
    root.execute(ADD_HOUSEHOLD, (new_cnic(), 6, None))


def test_two_households_without_cnic_are_accepted(root):
    root.execute(ADD_HOUSEHOLD, (None, 4, None))
    root.execute(ADD_HOUSEHOLD, (None, 4, None))


def test_two_households_with_the_same_cnic_are_rejected(root):
    cnic = new_cnic()
    root.execute(ADD_HOUSEHOLD, (cnic, 4, None))
    assert_rejected(root, errorcode.ER_DUP_ENTRY, ADD_HOUSEHOLD, (cnic, 5, None))


@pytest.mark.parametrize("bad_cnic", ["123", "abcdefghijklm", "42301-1234567"])
def test_cnic_must_be_13_digits(root, bad_cnic):
    assert_rejected(
        root, errorcode.ER_CHECK_CONSTRAINT_VIOLATED, ADD_HOUSEHOLD, (bad_cnic, 4, None)
    )


@pytest.mark.parametrize("family_size, vulnerable", [(0, 0), (-1, 0), (4, -1)])
def test_household_sizes_are_checked(root, family_size, vulnerable):
    assert_rejected(
        root,
        errorcode.ER_CHECK_CONSTRAINT_VIOLATED,
        "UPDATE Beneficiary SET family_size = %s, vulnerable_members = %s WHERE beneficiary_id = 1",
        (family_size, vulnerable),
    )


# ---------- Field teams: T4 (FR-D04) ----------


def test_team_location_must_be_in_the_programs_disaster(root):
    # Program 1 belongs to disaster 2. Location 6 belongs to disaster 3.
    error = assert_rejected(root, errorcode.ER_SIGNAL_EXCEPTION, ADD_TEAM, (1, 6))
    assert "same disaster" in error.msg


def test_team_location_in_the_programs_disaster_is_accepted(root):
    root.execute(ADD_TEAM, (1, 5))


def test_moving_a_team_to_another_disaster_is_rejected(root):
    error = assert_rejected(
        root, errorcode.ER_SIGNAL_EXCEPTION, "UPDATE FieldTeam SET location_id = 6 WHERE team_id = 1"
    )
    assert "same disaster" in error.msg


def test_team_cannot_withdraw_before_it_was_deployed(root):
    assert_rejected(
        root,
        errorcode.ER_CHECK_CONSTRAINT_VIOLATED,
        "UPDATE FieldTeam SET withdrawal_date = '2000-01-01' WHERE team_id = 1",
    )


def test_team_headcount_must_be_positive(root):
    assert_rejected(
        root,
        errorcode.ER_CHECK_CONSTRAINT_VIOLATED,
        "UPDATE FieldTeam SET headcount = 0 WHERE team_id = 1",
    )


def test_aid_cannot_be_written_directly_by_the_app_account(app_user):
    # Aid goes in only through SP3, so its interval rule cannot be skipped.
    assert_rejected(
        app_user,
        errorcode.ER_TABLEACCESS_DENIED_ERROR,
        """INSERT INTO AidDistribution
               (beneficiary_id, program_id, product_id, org_id, quantity_distributed)
           VALUES (1, 1, 1, 3, 1)""",
    )


# ---------- SP3: the redistribution interval (FR-B03, FR-D07) ----------


def test_same_product_inside_the_interval_is_rejected_then_accepted_after_it(client):
    family = register(client)["beneficiary_id"]
    assert give(client, family, FOOD_PACK, on="2026-11-01").status_code == 201

    # Food packs have a 30 day interval.
    for too_soon in ("2026-11-01", "2026-11-20", "2026-11-30"):
        response = give(client, family, FOOD_PACK, on=too_soon)
        assert response.status_code == 400
        assert "redistribution interval" in response.json()["detail"]

    assert give(client, family, FOOD_PACK, on="2026-12-01").status_code == 201
    history = client.get(f"/beneficiaries/{family}/aid").json()
    assert [row["distribution_date"] for row in history] == ["2026-12-01", "2026-11-01"]


def test_the_interval_is_per_product(client):
    family = register(client)["beneficiary_id"]
    assert give(client, family, FOOD_PACK, on="2026-11-01").status_code == 201
    assert give(client, family, ORS, on="2026-11-01").status_code == 201


def test_the_interval_is_per_program(client):
    family = register(client)["beneficiary_id"]
    assert give(client, family, FOOD_PACK, program_id=1, on="2026-11-01").status_code == 201
    assert give(client, family, FOOD_PACK, program_id=2, on="2026-11-01").status_code == 201


def test_the_interval_is_per_household(client):
    first, second = register(client)["beneficiary_id"], register(client)["beneficiary_id"]
    assert give(client, first, FOOD_PACK, on="2026-11-01").status_code == 201
    assert give(client, second, FOOD_PACK, on="2026-11-01").status_code == 201


def test_aid_without_a_date_is_recorded_for_today(client):
    family = register(client)["beneficiary_id"]
    response = give(client, family)
    assert response.status_code == 201, response.text
    # The database and this computer may be in different time zones.
    around_today = {(date.today() + timedelta(days=d)).isoformat() for d in (-1, 0, 1)}
    assert response.json()["distribution_date"] in around_today


def test_aid_can_name_a_field_team_and_notes(client):
    family = register(client)["beneficiary_id"]
    response = give(client, family, team_id=3, notes="Delivered at the camp gate")
    assert response.status_code == 201
    record = response.json()
    assert (record["team_id"], record["team_name"]) == (3, "Edhi Harnai Distribution Team")
    assert record["notes"] == "Delivered at the camp gate"


def test_aid_quantity_must_be_positive(client):
    family = register(client)["beneficiary_id"]
    response = give(client, family, quantity_distributed=0)
    assert response.status_code == 400
    assert "greater than zero" in response.json()["detail"]


def test_aid_for_unknown_records_is_refused(client):
    family = register(client)["beneficiary_id"]
    assert give(client, 99999).status_code == 404
    assert give(client, family, program_id=99999).status_code == 400
    assert give(client, family, product_id=99999).status_code == 400
    assert give(client, family, team_id=99999).status_code == 400


def test_history_covers_every_program_and_organization(client):
    family = register(client)["beneficiary_id"]
    give(client, family, FOOD_PACK, program_id=1, on="2026-11-01")
    give(client, family, FOOD_PACK, program_id=2, on="2026-11-05", org_id=2)
    history = client.get(f"/beneficiaries/{family}/aid").json()
    assert [(row["program_id"], row["org_id"]) for row in history] == [(2, 2), (1, 3)]
    assert history[0]["product_name"] == "Family Food Pack"
    assert client.get("/beneficiaries/99999/aid").status_code == 404


# ---------- Routes: households (FR-B01, FR-B02) ----------


def test_registered_household_can_be_read_back(client):
    created = register(client, camp_no=1, vulnerable_members=2)
    assert created["registration_date"] is not None
    assert (created["district"], created["camp_name"]) == ("Harnai", "Harnai Degree College")
    assert client.get(f"/beneficiaries/{created['beneficiary_id']}").json() == created


def test_households_without_cnic_can_be_registered_twice(client):
    assert register(client, head_cnic=None)["head_cnic"] is None
    assert register(client, head_cnic=None)["head_cnic"] is None


def test_same_cnic_twice_gives_a_clear_error(client):
    cnic = new_cnic()
    register(client, head_cnic=cnic)
    response = client.post("/beneficiaries", json=household(head_cnic=cnic), headers=USER)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


@pytest.mark.parametrize("bad_cnic", ["123", "42301-1234567", "abcdefghijklm"])
def test_bad_cnic_is_refused(client, bad_cnic):
    response = client.post("/beneficiaries", json=household(head_cnic=bad_cnic), headers=USER)
    assert response.status_code == 422


def test_camp_from_another_location_is_refused_by_the_api(client):
    response = client.post("/beneficiaries", json=household(6, camp_no=2), headers=USER)
    assert response.status_code == 400
    assert "camp" in response.json()["detail"]


def test_status_and_camp_can_be_changed(client):
    family = register(client, camp_no=1)["beneficiary_id"]
    path = f"/beneficiaries/{family}"
    moved = client.patch(path, json={"camp_no": 2}, headers=USER).json()
    assert (moved["camp_no"], moved["camp_name"]) == (2, "Harnai Cricket Ground")
    returned = client.patch(path, json={"displacement_status": "Returned", "camp_no": None}).json()
    assert (returned["displacement_status"], returned["camp_no"]) == ("Returned", None)


def test_household_cannot_move_to_a_camp_in_another_location(client):
    family = register(client, 6, camp_no=1)["beneficiary_id"]
    response = client.patch(f"/beneficiaries/{family}", json={"camp_no": 2})
    assert response.status_code == 400
    assert client.get(f"/beneficiaries/{family}").json()["camp_no"] == 1


def test_status_cannot_be_cleared(client):
    family = register(client)["beneficiary_id"]
    response = client.patch(f"/beneficiaries/{family}", json={"displacement_status": None})
    assert response.status_code == 400


def test_households_can_be_filtered_and_searched(client):
    cnic = new_cnic()
    family = register(client, 5, head_cnic=cnic, head_name="Zeba Searchable")
    by_place = client.get("/beneficiaries", params={"location_id": 5}).json()
    assert family["beneficiary_id"] in [row["beneficiary_id"] for row in by_place]
    by_name = client.get("/beneficiaries", params={"search": "Searchable"}).json()
    assert [row["beneficiary_id"] for row in by_name] == [family["beneficiary_id"]]
    by_cnic = client.get("/beneficiaries", params={"search": cnic[:8]}).json()
    assert [row["beneficiary_id"] for row in by_cnic] == [family["beneficiary_id"]]


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("GET", "/beneficiaries/99999", None),
        ("PATCH", "/beneficiaries/99999", {"displacement_status": "Returned"}),
        ("GET", "/locations/99999/coverage", None),
        ("GET", "/field-teams/99999", None),
        ("POST", "/field-teams/99999/withdraw", None),
    ],
)
def test_missing_records_give_404(client, method, path, body):
    assert client.request(method, path, json=body).status_code == 404


# ---------- Routes: field teams (FR-O08) ----------


def team_body(**overrides):
    return {
        "org_id": EDHI,
        "program_id": 1,
        "location_id": 5,
        "team_name": "Test relief team",
        "leader_name": "Test leader",
        "leader_phone": "+92-300-0000009",
        "headcount": 6,
        **overrides,
    }


def test_team_can_be_deployed_and_withdrawn(client):
    deployed = client.post("/field-teams", json=team_body(), headers=USER)
    assert deployed.status_code == 201, deployed.text
    team = deployed.json()
    assert (team["team_status"], team["withdrawal_date"]) == ("Active", None)
    assert team["deployment_date"] is not None
    assert (team["org_name"], team["district"]) == ("Edhi Relief Foundation", "Ziarat")

    withdrawn = client.post(f"/field-teams/{team['team_id']}/withdraw", headers=USER)
    assert withdrawn.status_code == 200
    assert withdrawn.json()["team_status"] == "Withdrawn"
    assert withdrawn.json()["withdrawal_date"] is not None

    again = client.post(f"/field-teams/{team['team_id']}/withdraw", headers=USER)
    assert again.status_code == 400
    assert "already" in again.json()["detail"]


def test_team_in_another_disaster_is_refused_by_the_api(client):
    response = client.post("/field-teams", json=team_body(location_id=6), headers=USER)
    assert response.status_code == 400
    assert "same disaster" in response.json()["detail"]


def test_team_with_unknown_organization_is_refused(client):
    response = client.post("/field-teams", json=team_body(org_id=99999), headers=USER)
    assert response.status_code == 400


def test_teams_can_be_filtered(client):
    active = client.get("/field-teams", params={"status": "Active", "program_id": 1}).json()
    assert {row["team_status"] for row in active} == {"Active"}
    assert {row["program_id"] for row in active} == {1}
    withdrawn = client.get("/field-teams", params={"status": "Withdrawn"}).json()
    assert 5 in [row["team_id"] for row in withdrawn]  # the seeded Gojal team


# ---------- Reports: coverage (FR-R06) and camp occupancy (FR-R08) ----------


def test_coverage_counts_households_once_per_product_category(client, new_location):
    families = [register(client, new_location)["beneficiary_id"] for _ in range(4)]
    give(client, families[0], FOOD_PACK, on="2026-11-01")
    give(client, families[0], FOOD_PACK, on="2026-12-15")  # twice, still one household
    give(client, families[1], FOOD_PACK, on="2026-11-01")
    give(client, families[1], ORS, on="2026-11-01")

    coverage = client.get(f"/locations/{new_location}/coverage").json()
    assert coverage["registered_households"] == 4
    assert coverage["households_reached"] == 2
    assert coverage["percent_reached"] == 50.0
    by_category = {row["category"]: row for row in coverage["by_category"]}
    assert (by_category["Food"]["households_reached"], by_category["Food"]["percent_reached"]) == (2, 50.0)
    assert (by_category["Medicine"]["households_reached"], by_category["Medicine"]["percent_reached"]) == (1, 25.0)
    assert by_category["WASH"]["households_reached"] == 0
    assert len(coverage["by_category"]) == 6


def test_coverage_of_a_place_without_households_is_zero(client, new_location):
    coverage = client.get(f"/locations/{new_location}/coverage").json()
    assert (coverage["registered_households"], coverage["percent_reached"]) == (0, 0.0)


def test_camp_occupancy_counts_people_as_well_as_households(client, new_location):
    camps = f"/locations/{new_location}/camps"
    for number in (1, 2):
        camp = {"camp_no": number, "camp_name": f"Test camp {number}", "capacity": 100}
        assert client.post(camps, json=camp, headers=USER).status_code == 201
    register(client, new_location, camp_no=1, family_size=3)
    register(client, new_location, camp_no=1, family_size=4)
    register(client, new_location)  # no camp, so it is in neither

    rows = client.get("/camps/occupancy", params={"location_id": new_location}).json()
    first, empty = rows
    assert (first["camp_no"], first["households"], first["people"]) == (1, 2, 7)
    assert (first["capacity"], first["occupancy_pct"]) == (100, 7.0)
    # A camp nobody lives in still appears, with zeros.
    assert (empty["camp_no"], empty["households"], empty["people"], empty["occupancy_pct"]) == (2, 0, 0, 0.0)


def test_seeded_camps_appear_in_the_occupancy_report(client):
    rows = {(row["location_id"], row["camp_no"]): row for row in client.get("/camps/occupancy").json()}
    harnai_college = rows[(4, 1)]
    assert harnai_college["capacity"] == 1800
    assert harnai_college["households"] >= 2
    assert harnai_college["people"] >= 12  # two seeded households with 7 and 5 people
    assert harnai_college["people"] > harnai_college["households"]
