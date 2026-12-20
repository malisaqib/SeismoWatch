"""FR-O08: deploy field teams to a location under a program, and withdraw them."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row

router = APIRouter(tags=["Field teams"])

TeamStatus = Literal["Active", "Withdrawn"]
Name = Annotated[str, Field(min_length=1, max_length=200)]
Phone = Annotated[str, Field(min_length=1, max_length=20)]


class FieldTeamInput(BaseModel):
    org_id: int
    program_id: int
    location_id: int
    team_name: Name
    leader_name: Name
    leader_phone: Phone
    headcount: int
    deployment_date: date | None = None  # today when left out


class FieldTeam(BaseModel):
    team_id: int
    org_id: int
    org_name: str
    program_id: int
    program_name: str
    location_id: int
    district: str
    tehsil: str
    team_name: str
    leader_name: str
    leader_phone: str
    headcount: int
    deployment_date: date
    withdrawal_date: date | None
    team_status: TeamStatus


SELECT_TEAMS = """
    SELECT ft.*, o.org_name, rp.program_name, dl.district, dl.tehsil
      FROM FieldTeam ft
      JOIN Organization o      ON o.org_id = ft.org_id
      JOIN ReliefProgram rp    ON rp.program_id = ft.program_id
      JOIN DisasterLocation dl ON dl.location_id = ft.location_id
"""


def fetch_team(cursor, team_id):
    cursor.execute(f"{SELECT_TEAMS} WHERE ft.team_id = %s", (team_id,))
    team = cursor.fetchone()
    if team is None:
        raise HTTPException(404, "Field team not found.")
    return team


@router.get("/field-teams", response_model=list[FieldTeam])
def list_field_teams(
    program_id: int | None = None,
    location_id: int | None = None,
    org_id: int | None = None,
    status: TeamStatus | None = None,
):
    with get_cursor() as cursor:
        cursor.execute(
            f"""{SELECT_TEAMS}
                WHERE (%(program)s IS NULL OR ft.program_id = %(program)s)
                  AND (%(location)s IS NULL OR ft.location_id = %(location)s)
                  AND (%(org)s IS NULL OR ft.org_id = %(org)s)
                  AND (%(status)s IS NULL OR ft.team_status = %(status)s)
                ORDER BY ft.team_status, dl.district, ft.team_id""",
            {"program": program_id, "location": location_id, "org": org_id, "status": status},
        )
        return cursor.fetchall()


@router.get("/field-teams/{team_id}", response_model=FieldTeam)
def get_field_team(team_id: int):
    with get_cursor() as cursor:
        return fetch_team(cursor, team_id)


@router.post("/field-teams", response_model=FieldTeam, status_code=201)
def deploy_field_team(data: FieldTeamInput, user_id: CurrentUserId):
    """Trigger T4 rejects a location that is not in the program's disaster."""
    with get_cursor(user_id) as cursor:
        values = data.model_dump()
        if values["deployment_date"] is None:
            del values["deployment_date"]  # the column's default is today
        return fetch_team(cursor, insert_row(cursor, "FieldTeam", values))


@router.post("/field-teams/{team_id}/withdraw", response_model=FieldTeam)
def withdraw_field_team(team_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        team = fetch_team(cursor, team_id)
        if team["team_status"] == "Withdrawn":
            raise HTTPException(400, "This team has already been withdrawn.")
        changes = {"team_status": "Withdrawn", "withdrawal_date": date.today()}
        update_row(cursor, "FieldTeam", {"team_id": team_id}, changes)
        return fetch_team(cursor, team_id)
