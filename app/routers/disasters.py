"""Disaster types, disasters, affected locations and relief camps."""

from fastapi import APIRouter, HTTPException

from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row
from app.schemas.disasters import (
    Camp,
    CampChanges,
    CampInput,
    Disaster,
    DisasterChanges,
    DisasterDetail,
    DisasterImpact,
    DisasterInput,
    DisasterStatus,
    DisasterType,
    DisasterTypeInput,
    Location,
    LocationChanges,
    LocationInput,
    LocationOnMap,
    Severity,
)

router = APIRouter(tags=["Disasters"])

SELECT_DISASTERS = """
    SELECT d.*, dt.type_name AS disaster_type
      FROM Disaster d
      JOIN DisasterType dt ON dt.disaster_type_id = d.disaster_type_id
"""


def fetch_or_404(cursor, sql, values, record_name):
    cursor.execute(sql, values)
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(404, f"{record_name} not found.")
    return row


def fetch_disaster(cursor, disaster_id):
    sql = f"{SELECT_DISASTERS} WHERE d.disaster_id = %s"
    return fetch_or_404(cursor, sql, (disaster_id,), "Disaster")


def fetch_location(cursor, location_id):
    sql = "SELECT * FROM DisasterLocation WHERE location_id = %s"
    return fetch_or_404(cursor, sql, (location_id,), "Location")


def fetch_camp(cursor, location_id, camp_no):
    sql = "SELECT * FROM ReliefCamp WHERE location_id = %s AND camp_no = %s"
    return fetch_or_404(cursor, sql, (location_id, camp_no), "Camp")


def fetch_locations_with_camps(cursor, disaster_id):
    cursor.execute(
        "SELECT * FROM DisasterLocation WHERE disaster_id = %s ORDER BY province, district, tehsil",
        (disaster_id,),
    )
    locations = {row["location_id"]: {**row, "camps": []} for row in cursor.fetchall()}
    cursor.execute(
        """SELECT rc.*
             FROM ReliefCamp rc
             JOIN DisasterLocation dl ON dl.location_id = rc.location_id
            WHERE dl.disaster_id = %s
            ORDER BY rc.camp_no""",
        (disaster_id,),
    )
    for camp in cursor.fetchall():
        locations[camp["location_id"]]["camps"].append(camp)
    return list(locations.values())


@router.get("/disaster-types", response_model=list[DisasterType])
def list_disaster_types():
    with get_cursor() as cursor:
        cursor.execute("SELECT * FROM DisasterType ORDER BY type_name")
        return cursor.fetchall()


@router.post("/disaster-types", response_model=DisasterType, status_code=201)
def add_disaster_type(data: DisasterTypeInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        values = data.model_dump()
        return {"disaster_type_id": insert_row(cursor, "DisasterType", values), **values}


@router.get("/disasters", response_model=list[Disaster])
def list_disasters(status: DisasterStatus | None = None, severity: Severity | None = None):
    with get_cursor() as cursor:
        cursor.execute(
            f"""{SELECT_DISASTERS}
                WHERE (%(status)s IS NULL OR d.status = %(status)s)
                  AND (%(severity)s IS NULL OR d.severity_level = %(severity)s)
                ORDER BY d.declaration_date DESC, d.disaster_id DESC""",
            {"status": status, "severity": severity},
        )
        return cursor.fetchall()


@router.post("/disasters", response_model=DisasterDetail, status_code=201)
def declare_disaster(data: DisasterInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        disaster_id = insert_row(cursor, "Disaster", data.model_dump(exclude={"locations"}))
        for location in data.locations:
            values = {"disaster_id": disaster_id, **location.model_dump()}
            insert_row(cursor, "DisasterLocation", values)
        disaster = fetch_disaster(cursor, disaster_id)
        return {**disaster, "locations": fetch_locations_with_camps(cursor, disaster_id)}


@router.get("/disasters/{disaster_id}", response_model=DisasterDetail)
def get_disaster(disaster_id: int):
    with get_cursor() as cursor:
        disaster = fetch_disaster(cursor, disaster_id)
        return {**disaster, "locations": fetch_locations_with_camps(cursor, disaster_id)}


@router.patch("/disasters/{disaster_id}", response_model=Disaster)
def update_disaster(disaster_id: int, data: DisasterChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        changes = data.model_dump(exclude_unset=True)
        update_row(cursor, "Disaster", {"disaster_id": disaster_id}, changes)
        return fetch_disaster(cursor, disaster_id)


@router.get("/disasters/{disaster_id}/impact", response_model=DisasterImpact)
def get_disaster_impact(disaster_id: int):
    with get_cursor() as cursor:
        sql = "SELECT * FROM DisasterImpactSummary WHERE disaster_id = %s"
        return fetch_or_404(cursor, sql, (disaster_id,), "Disaster")


@router.post("/disasters/{disaster_id}/locations", response_model=Location, status_code=201)
def add_location(disaster_id: int, data: LocationInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        fetch_disaster(cursor, disaster_id)
        values = {"disaster_id": disaster_id, **data.model_dump()}
        return fetch_location(cursor, insert_row(cursor, "DisasterLocation", values))


@router.get("/locations", response_model=list[LocationOnMap])
def list_locations(status: DisasterStatus | None = None):
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT dl.*, d.disaster_name, dt.type_name AS disaster_type,
                      d.severity_level, d.status
                 FROM DisasterLocation dl
                 JOIN Disaster d ON d.disaster_id = dl.disaster_id
                 JOIN DisasterType dt ON dt.disaster_type_id = d.disaster_type_id
                WHERE %(status)s IS NULL OR d.status = %(status)s
                ORDER BY dl.affected_population DESC, dl.location_id""",
            {"status": status},
        )
        return cursor.fetchall()


@router.patch("/locations/{location_id}", response_model=Location)
def update_location(location_id: int, data: LocationChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        changes = data.model_dump(exclude_unset=True)
        update_row(cursor, "DisasterLocation", {"location_id": location_id}, changes)
        return fetch_location(cursor, location_id)


@router.post("/locations/{location_id}/camps", response_model=Camp, status_code=201)
def add_camp(location_id: int, data: CampInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        fetch_location(cursor, location_id)
        insert_row(cursor, "ReliefCamp", {"location_id": location_id, **data.model_dump()})
        return fetch_camp(cursor, location_id, data.camp_no)


@router.patch("/locations/{location_id}/camps/{camp_no}", response_model=Camp)
def update_camp(location_id: int, camp_no: int, data: CampChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        key = {"location_id": location_id, "camp_no": camp_no}
        update_row(cursor, "ReliefCamp", key, data.model_dump(exclude_unset=True))
        return fetch_camp(cursor, location_id, camp_no)
