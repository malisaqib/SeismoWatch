"""Resource requirements, fulfillment summaries and gap reporting.

Covers FR-A09, FR-O04, FR-R01 and FR-R02.
"""

from fastapi import APIRouter, HTTPException, Query

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row
from app.schemas.products import ProductCategory
from app.schemas.requirements import (
    FulfillmentStatus,
    Priority,
    Requirement,
    RequirementChanges,
    RequirementInput,
)

router = APIRouter(tags=["Requirements"])


def fetch_requirement(cursor, requirement_id):
    cursor.execute(
        "SELECT * FROM RequirementGapView WHERE requirement_id = %s",
        (requirement_id,),
    )
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(404, "Requirement not found.")
    return row


@router.get("/requirements/summary", response_model=list[Requirement])
def requirement_summary(program_id: int | None = Query(default=None, ge=1)):
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT *
                 FROM RequirementGapView
                WHERE (%(program_id)s IS NULL OR program_id = %(program_id)s)
                ORDER BY program_id, district, tehsil, product_name""",
            {"program_id": program_id},
        )
        return cursor.fetchall()


@router.get("/requirements/gap-report", response_model=list[Requirement])
def requirement_gap_report(
    program_id: int | None = Query(default=None, ge=1),
    threshold_pct: float = Query(default=70.0, ge=0, le=100),
):
    with get_cursor() as cursor:
        cursor.callproc("GenerateRequirementGapReport", (program_id, threshold_pct))
        rows = []
        for result in cursor.stored_results():
            columns = result.column_names
            rows.extend(
                row if isinstance(row, dict) else dict(zip(columns, row))
                for row in result.fetchall()
            )
        return rows


@router.get("/requirements", response_model=list[Requirement])
def list_requirements(
    open_only: bool = False,
    program_id: int | None = Query(default=None, ge=1),
    disaster_id: int | None = Query(default=None, ge=1),
    province: str | None = None,
    district: str | None = None,
    category: ProductCategory | None = None,
    priority: Priority | None = None,
    fulfillment_status: FulfillmentStatus | None = None,
):
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT *
                 FROM RequirementGapView
                WHERE (%(open_only)s = FALSE
                       OR (program_status = 'Active'
                           AND fulfillment_status IN ('Unfulfilled', 'Partially Fulfilled')))
                  AND (%(program_id)s IS NULL OR program_id = %(program_id)s)
                  AND (%(disaster_id)s IS NULL OR disaster_id = %(disaster_id)s)
                  AND (%(province)s IS NULL OR province = %(province)s)
                  AND (%(district)s IS NULL OR district = %(district)s)
                  AND (%(category)s IS NULL OR category = %(category)s)
                  AND (%(priority)s IS NULL OR priority = %(priority)s)
                  AND (%(fulfillment_status)s IS NULL
                       OR fulfillment_status = %(fulfillment_status)s)
                ORDER BY
                    FIELD(priority, 'Critical', 'High', 'Medium', 'Low'),
                    needed_by_date ASC,
                    requirement_id ASC""",
            {
                "open_only": open_only,
                "program_id": program_id,
                "disaster_id": disaster_id,
                "province": province,
                "district": district,
                "category": category,
                "priority": priority,
                "fulfillment_status": fulfillment_status,
            },
        )
        return cursor.fetchall()


@router.post("/requirements", response_model=Requirement, status_code=201)
def create_requirement(data: RequirementInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        # Omit running-total columns so the restricted app account can insert.
        requirement_id = insert_row(cursor, "ResourceRequirement", data.model_dump())
        return fetch_requirement(cursor, requirement_id)


@router.get("/requirements/{requirement_id}", response_model=Requirement)
def get_requirement(requirement_id: int):
    with get_cursor() as cursor:
        return fetch_requirement(cursor, requirement_id)


@router.patch("/requirements/{requirement_id}", response_model=Requirement)
def update_requirement(
    requirement_id: int,
    data: RequirementChanges,
    user_id: CurrentUserId,
):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        existing = fetch_requirement(cursor, requirement_id)
        changes = data.model_dump(exclude_unset=True)
        new_required = changes.get("quantity_required")
        if new_required is not None:
            floor = max(existing["quantity_committed"], existing["quantity_fulfilled"])
            if new_required < floor:
                raise HTTPException(
                    400,
                    f"quantity_required cannot be lower than committed or fulfilled units ({floor}).",
                )
        update_row(cursor, "ResourceRequirement", {"requirement_id": requirement_id}, changes)
        return fetch_requirement(cursor, requirement_id)
