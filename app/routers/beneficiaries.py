"""Households and their aid.

FR-B01 register a household, FR-B02 change its status or camp, FR-B03 record aid,
FR-B04 aid history, FR-R06 coverage of a location, FR-R08 camp occupancy.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row

router = APIRouter(tags=["Beneficiaries"])

DisplacementStatus = Literal["Displaced", "Sheltering in place", "Returned"]
CATEGORIES = ["Food", "Medicine", "Shelter", "WASH", "Non-Food Item", "Equipment"]
Name = Annotated[str, Field(min_length=1, max_length=200)]
Place = Annotated[str, Field(min_length=1, max_length=100)]
Phone = Annotated[str, Field(min_length=1, max_length=20)]
Cnic = Annotated[str, Field(pattern=r"^[0-9]{13}$")]  # 13 digits, no dashes


class BeneficiaryInput(BaseModel):
    head_cnic: Cnic | None = None
    location_id: int
    camp_no: int | None = None
    head_name: Name
    contact_number: Phone
    family_size: int
    vulnerable_members: int = 0
    origin_village: Place
    origin_tehsil: Place
    origin_district: Place
    displacement_status: DisplacementStatus
    registration_date: date | None = None  # today when left out


class BeneficiaryChanges(BaseModel):
    displacement_status: DisplacementStatus | None = None
    camp_no: int | None = None  # send null to take the household out of its camp


class Beneficiary(BaseModel):
    beneficiary_id: int
    head_cnic: str | None
    location_id: int
    district: str
    tehsil: str
    camp_no: int | None
    camp_name: str | None
    head_name: str
    contact_number: str
    family_size: int
    vulnerable_members: int
    origin_village: str
    origin_tehsil: str
    origin_district: str
    displacement_status: DisplacementStatus
    registration_date: date


class AidInput(BaseModel):
    program_id: int
    product_id: int
    org_id: int
    team_id: int | None = None
    quantity_distributed: int
    distribution_date: date | None = None  # today when left out
    notes: str | None = None


class AidRecord(BaseModel):
    distribution_id: int
    beneficiary_id: int
    head_name: str
    head_cnic: str | None
    program_id: int
    program_name: str
    product_id: int
    product_name: str
    unit_of_measure: str
    quantity_distributed: int
    distribution_date: date
    org_id: int
    org_name: str
    team_id: int | None
    team_name: str | None
    notes: str | None


class CategoryCoverage(BaseModel):
    category: str
    households_reached: int
    percent_reached: float


class Coverage(BaseModel):
    location_id: int
    registered_households: int
    households_reached: int
    percent_reached: float
    by_category: list[CategoryCoverage]


class CampOccupancy(BaseModel):
    location_id: int
    camp_no: int
    camp_name: str
    camp_status: str
    capacity: int
    district: str
    tehsil: str
    households: int
    people: int
    occupancy_pct: float


SELECT_BENEFICIARIES = """
    SELECT b.*, dl.district, dl.tehsil, rc.camp_name
      FROM Beneficiary b
      JOIN DisasterLocation dl ON dl.location_id = b.location_id
      LEFT JOIN ReliefCamp rc  ON rc.location_id = b.location_id AND rc.camp_no = b.camp_no
"""


def fetch_beneficiary(cursor, beneficiary_id):
    cursor.execute(f"{SELECT_BENEFICIARIES} WHERE b.beneficiary_id = %s", (beneficiary_id,))
    household = cursor.fetchone()
    if household is None:
        raise HTTPException(404, "Household not found.")
    return household


def require_camp_in_location(cursor, location_id, camp_no):
    """Friendly message. The composite foreign key enforces the same rule."""
    if camp_no is None:
        return
    cursor.execute(
        "SELECT 1 FROM ReliefCamp WHERE location_id = %s AND camp_no = %s",
        (location_id, camp_no),
    )
    if cursor.fetchone() is None:
        raise HTTPException(400, "That camp does not exist in the household's location.")


def percent(part, whole):
    return round(100 * part / whole, 1) if whole else 0.0


@router.get("/beneficiaries", response_model=list[Beneficiary])
def list_beneficiaries(
    location_id: int | None = None,
    camp_no: int | None = None,
    status: DisplacementStatus | None = None,
    search: str | None = None,
):
    """`search` matches part of the head's name or CNIC."""
    with get_cursor() as cursor:
        cursor.execute(
            f"""{SELECT_BENEFICIARIES}
                WHERE (%(location)s IS NULL OR b.location_id = %(location)s)
                  AND (%(camp)s IS NULL OR b.camp_no = %(camp)s)
                  AND (%(status)s IS NULL OR b.displacement_status = %(status)s)
                  AND (%(search)s IS NULL
                       OR b.head_name LIKE CONCAT('%%', %(search)s, '%%')
                       OR b.head_cnic LIKE CONCAT('%%', %(search)s, '%%'))
                ORDER BY b.registration_date DESC, b.beneficiary_id DESC""",
            {"location": location_id, "camp": camp_no, "status": status, "search": search},
        )
        return cursor.fetchall()


@router.post("/beneficiaries", response_model=Beneficiary, status_code=201)
def register_beneficiary(data: BeneficiaryInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_camp_in_location(cursor, data.location_id, data.camp_no)
        values = data.model_dump()
        if values["registration_date"] is None:
            del values["registration_date"]  # the column's default is today
        return fetch_beneficiary(cursor, insert_row(cursor, "Beneficiary", values))


@router.get("/beneficiaries/{beneficiary_id}", response_model=Beneficiary)
def get_beneficiary(beneficiary_id: int):
    with get_cursor() as cursor:
        return fetch_beneficiary(cursor, beneficiary_id)


@router.patch("/beneficiaries/{beneficiary_id}", response_model=Beneficiary)
def update_beneficiary(beneficiary_id: int, data: BeneficiaryChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        household = fetch_beneficiary(cursor, beneficiary_id)
        changes = data.model_dump(exclude_unset=True)
        if changes.get("displacement_status", "") is None:
            raise HTTPException(400, "The displacement status cannot be cleared.")
        if "camp_no" in changes:
            require_camp_in_location(cursor, household["location_id"], changes["camp_no"])
        update_row(cursor, "Beneficiary", {"beneficiary_id": beneficiary_id}, changes)
        return fetch_beneficiary(cursor, beneficiary_id)


@router.post("/beneficiaries/{beneficiary_id}/aid", response_model=AidRecord, status_code=201)
def record_aid(beneficiary_id: int, data: AidInput, user_id: CurrentUserId):
    """Procedure SP3 rejects the same product in the same program within its interval."""
    with get_cursor(user_id) as cursor:
        fetch_beneficiary(cursor, beneficiary_id)
        cursor.callproc(
            "RecordAidDistribution",
            (
                beneficiary_id,
                data.program_id,
                data.product_id,
                data.org_id,
                data.team_id,
                data.quantity_distributed,
                data.distribution_date,
                data.notes,
            ),
        )
        distribution_id = None
        for result in cursor.stored_results():
            row = result.fetchone()
            if row is not None:
                mapped = row if isinstance(row, dict) else dict(zip(result.column_names, row))
                distribution_id = mapped.get("distribution_id")
        if distribution_id is None:
            raise HTTPException(500, "The aid procedure finished without returning an ID.")
        cursor.execute(
            "SELECT * FROM BeneficiaryAidHistory WHERE distribution_id = %s", (distribution_id,)
        )
        return cursor.fetchone()


@router.get("/beneficiaries/{beneficiary_id}/aid", response_model=list[AidRecord])
def aid_history(beneficiary_id: int):
    """Everything this household received, across all programs and organizations."""
    with get_cursor() as cursor:
        fetch_beneficiary(cursor, beneficiary_id)
        cursor.execute(
            """SELECT * FROM BeneficiaryAidHistory
                WHERE beneficiary_id = %s
                ORDER BY distribution_date DESC, distribution_id DESC""",
            (beneficiary_id,),
        )
        return cursor.fetchall()


@router.get("/locations/{location_id}/coverage", response_model=Coverage)
def location_coverage(location_id: int):
    """FR-R06. Each count has its own query, so no row is counted twice."""
    with get_cursor() as cursor:
        cursor.execute("SELECT 1 FROM DisasterLocation WHERE location_id = %s", (location_id,))
        if cursor.fetchone() is None:
            raise HTTPException(404, "Location not found.")

        cursor.execute(
            "SELECT COUNT(*) AS total FROM Beneficiary WHERE location_id = %s", (location_id,)
        )
        registered = cursor.fetchone()["total"]

        cursor.execute(
            """SELECT COUNT(DISTINCT ad.beneficiary_id) AS reached
                 FROM AidDistribution ad
                 JOIN Beneficiary b ON b.beneficiary_id = ad.beneficiary_id
                WHERE b.location_id = %s""",
            (location_id,),
        )
        reached = cursor.fetchone()["reached"]

        cursor.execute(
            """SELECT p.category, COUNT(DISTINCT ad.beneficiary_id) AS reached
                 FROM AidDistribution ad
                 JOIN Beneficiary b ON b.beneficiary_id = ad.beneficiary_id
                 JOIN Product p ON p.product_id = ad.product_id
                WHERE b.location_id = %s
                GROUP BY p.category""",
            (location_id,),
        )
        reached_by_category = {row["category"]: row["reached"] for row in cursor.fetchall()}

    return {
        "location_id": location_id,
        "registered_households": registered,
        "households_reached": reached,
        "percent_reached": percent(reached, registered),
        "by_category": [
            {
                "category": category,
                "households_reached": reached_by_category.get(category, 0),
                "percent_reached": percent(reached_by_category.get(category, 0), registered),
            }
            for category in CATEGORIES
        ],
    }


@router.get("/camps/occupancy", response_model=list[CampOccupancy])
def camp_occupancy(location_id: int | None = None):
    """FR-R08: households and people in each camp, compared with its capacity."""
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT * FROM CampOccupancyView
                WHERE %(location)s IS NULL OR location_id = %(location)s
                ORDER BY location_id, camp_no""",
            {"location": location_id},
        )
        return cursor.fetchall()
