"""The whole story from the work plan, through the API, with real sign-ins:
declare a disaster, add a need, pledge, deliver, give aid, file a report.
Search is checked separately in test_pack5_search.py."""

from datetime import date, timedelta
from uuid import uuid4

PASSWORD = "seismowatch-demo"
TODAY = date.today()


def sign_in(client, email):
    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def ok(response, status=200):
    assert response.status_code == status, response.text
    return response.json()


def test_declare_to_report(client):
    tag = uuid4().hex[:8]
    admin = sign_in(client, "admin@example.test")
    edhi = sign_in(client, "edhi.coordinator@example.test")  # organization 3
    officer = sign_in(client, "edhi.officer@example.test")

    # 1. An administrator declares a disaster with one place, and adds a camp.
    disaster = ok(client.post("/disasters", headers=admin, json={
        "disaster_type_id": 1,
        "disaster_name": f"Story flood {tag}",
        "severity_level": "High",
        "declaration_date": TODAY.isoformat(),
        "projected_end_date": (TODAY + timedelta(days=60)).isoformat(),
        "locations": [{
            "province": "Sindh", "district": "Story District", "tehsil": f"Story {tag}",
            "affected_population": 5000, "latitude": 26.5, "longitude": 68.0,
        }],
    }), 201)
    location_id = disaster["locations"][0]["location_id"]
    ok(client.post(f"/locations/{location_id}/camps", headers=admin,
                   json={"camp_no": 1, "camp_name": "Story camp", "capacity": 300}), 201)

    # 2. A relief program, made active, which Edhi joins (SP1).
    program = ok(client.post("/programs", headers=admin, json={
        "disaster_id": disaster["disaster_id"], "program_name": f"Story relief {tag}",
        "start_date": TODAY.isoformat(), "end_date": (TODAY + timedelta(days=30)).isoformat(),
    }), 201)
    program_id = program["program_id"]
    ok(client.patch(f"/programs/{program_id}", headers=admin, json={"status": "Active"}))
    ok(client.post(f"/programs/{program_id}/enroll", headers=edhi), 201)

    # 3. A product, Edhi's stock of it, and a need at the place.
    product = ok(client.post("/products", headers=admin, json={
        "product_name": f"Story ration {tag}", "category": "Food",
        "unit_of_measure": "packs", "redistribution_interval_days": 30,
    }), 201)
    product_id = product["product_id"]
    ok(client.post("/organizations/3/inventory", headers=edhi,
                   json={"product_id": product_id, "quantity_available": 100}))
    requirement = ok(client.post("/requirements", headers=admin, json={
        "program_id": program_id, "location_id": location_id, "product_id": product_id,
        "quantity_required": 50, "priority": "High",
        "needed_by_date": (TODAY + timedelta(days=10)).isoformat(),
    }), 201)
    requirement_id = requirement["requirement_id"]

    # 4. Edhi pledges 40 (SP2), delivers 25 then 15 (T1, T3), an admin verifies one.
    commitment = ok(client.post("/commitments", headers=edhi, json={
        "requirement_id": requirement_id, "quantity_committed": 40,
    }), 201)
    commitment_id = commitment["commitment_id"]
    path = f"/commitments/{commitment_id}/fulfillments"
    first = ok(client.post(path, headers=edhi,
                           json={"quantity_delivered": 25, "delivery_method": "Direct"}), 201)
    ok(client.post(path, headers=edhi, json={"quantity_delivered": 15, "delivery_method": "At Camp"}), 201)
    too_much = client.post(path, headers=edhi, json={"quantity_delivered": 1, "delivery_method": "Direct"})
    assert too_much.status_code == 400
    ok(client.post(f"/fulfillments/{first['fulfillment_id']}/verify", headers=admin))
    need = ok(client.get(f"/requirements/{requirement_id}"))
    assert (need["quantity_committed"], need["quantity_fulfilled"]) == (40, 40)

    # 5. A field team goes out, a household is registered and given aid (SP3).
    team = ok(client.post("/field-teams", headers=edhi, json={
        "org_id": 3, "program_id": program_id, "location_id": location_id,
        "team_name": f"Story team {tag}", "leader_name": "Story Leader",
        "leader_phone": "+92-300-0000999", "headcount": 4,
    }), 201)
    household = ok(client.post("/beneficiaries", headers=officer, json={
        "location_id": location_id, "camp_no": 1, "head_name": f"Story Family {tag}",
        "contact_number": "+92-300-0000998", "family_size": 6, "vulnerable_members": 2,
        "origin_village": "Story Village", "origin_tehsil": "Story", "origin_district": "Story",
        "displacement_status": "Displaced",
    }), 201)
    aid_path = f"/beneficiaries/{household['beneficiary_id']}/aid"
    aid = {"program_id": program_id, "product_id": product_id, "org_id": 3,
           "team_id": team["team_id"], "quantity_distributed": 2}
    ok(client.post(aid_path, headers=officer, json=aid), 201)
    assert client.post(aid_path, headers=officer, json=aid).status_code == 400  # within 30 days

    # 6. The field officer files a report, and the team summary shows it.
    report = ok(client.post("/incidents", headers=officer, json={
        "team_id": team["team_id"], "location_id": location_id,
        "report_title": "Water running low", "report_body": "The camp needs drinking water.",
        "severity_flag": "Warning", "team_status_reported": "Needs Support",
    }), 201)
    assert report["submitted_by"] == 8
    teams = ok(client.get("/incidents/teams"))
    story_team = [row for row in teams if row["team_id"] == team["team_id"]]
    assert len(story_team) == 1

    # 7. The disaster's totals add up.
    impact = ok(client.get(f"/disasters/{disaster['disaster_id']}/impact"))
    assert impact["registered_households"] == 1
    assert impact["registered_people"] == 6
    assert impact["units_distributed"] == 2
    assert impact["active_field_teams"] == 1
    occupancy = ok(client.get("/camps/occupancy", params={"location_id": location_id}))
    assert (occupancy[0]["households"], occupancy[0]["people"]) == (1, 6)
