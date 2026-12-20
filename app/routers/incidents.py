"""FR-B05 and FR-R07: field reports and the latest status of active teams."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row

router = APIRouter(prefix="/incidents", tags=["Incidents"])


class ReportInput(BaseModel):
    team_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    report_title: str = Field(min_length=1, max_length=200)
    report_body: str = Field(min_length=1, max_length=16000)
    report_date: datetime | None = None
    severity_flag: Literal["Info", "Warning", "Critical"]
    team_status_reported: Literal["Operational", "Needs Support", "Suspended"]

    @field_validator("report_title", "report_body")
    @classmethod
    def trim_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Report text cannot be blank.")
        return value


@router.get("/teams")
def team_summary():
    # Rank by date, then ID to handle reports submitted at the same time.
    with get_cursor() as cursor:
        cursor.execute("""
            WITH latest AS (
                SELECT report_id, team_id, team_status_reported, report_date,
                       ROW_NUMBER() OVER (
                           PARTITION BY team_id ORDER BY report_date DESC, report_id DESC
                       ) AS position
                FROM IncidentReport
            )
            SELECT t.team_id, t.team_name, t.location_id, t.program_id,
                   l.district, l.tehsil, o.org_name,
                   r.report_id, r.team_status_reported, r.report_date
            FROM FieldTeam t
            JOIN DisasterLocation l ON l.location_id = t.location_id
            JOIN Organization o ON o.org_id = t.org_id
            LEFT JOIN latest r ON r.team_id = t.team_id AND r.position = 1
            WHERE t.team_status = 'Active'
            ORDER BY l.district, t.team_id
        """)
        return cursor.fetchall()


@router.get("")
def list_reports(team_id: int | None = None, disaster_id: int | None = None):
    with get_cursor() as cursor:
        cursor.execute("""
            SELECT r.*, t.team_name, l.district, l.tehsil,
                   l.disaster_id, t.program_id
            FROM IncidentReport r
            JOIN FieldTeam t ON t.team_id = r.team_id
            JOIN DisasterLocation l ON l.location_id = r.location_id
            WHERE (%(team)s IS NULL OR r.team_id = %(team)s)
              AND (%(disaster)s IS NULL OR l.disaster_id = %(disaster)s)
            ORDER BY r.report_date DESC, r.report_id DESC
        """, {"team": team_id, "disaster": disaster_id})
        return cursor.fetchall()


@router.get("/{report_id}")
def get_report(report_id: int):
    with get_cursor() as cursor:
        cursor.execute("SELECT * FROM IncidentReport WHERE report_id = %s", (report_id,))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(404, "Incident report not found.")
        return row


@router.post("", status_code=201)
def submit_report(data: ReportInput, user_id: CurrentUserId):
    if user_id is None:
        raise HTTPException(400, "Set your user ID before submitting a report.")
    with get_cursor(user_id) as cursor:
        cursor.execute("""
            SELECT t.org_id, t.location_id, t.team_status FROM FieldTeam t
            WHERE t.team_id = %s
        """, (data.team_id,))
        team = cursor.fetchone()
        if team is None:
            raise HTTPException(404, "Field team not found.")
        if team["team_status"] != "Active":
            raise HTTPException(400, "Only active teams can submit reports.")
        if team["location_id"] != data.location_id:
            raise HTTPException(400, "Report location must match the field team.")
        cursor.execute(
            "SELECT org_id, role, is_active FROM SystemUser WHERE user_id = %s",
            (user_id,),
        )
        officer = cursor.fetchone()
        if (not officer or not officer["is_active"] or officer["role"] != "FieldOfficer"
                or officer["org_id"] != team["org_id"]):
            raise HTTPException(403, "Use an active field officer from the team's organization.")
        values = data.model_dump()
        values["submitted_by"] = user_id
        values["report_date"] = values["report_date"] or datetime.now()
        report_id = insert_row(cursor, "IncidentReport", values)
        cursor.execute("SELECT * FROM IncidentReport WHERE report_id = %s", (report_id,))
        return cursor.fetchone()
