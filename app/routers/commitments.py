"""Organization commitments (pledges), cancellations, deliveries and verification.

Covers FR-O05, FR-O06, FR-O07 and FR-A10.
"""

from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row
from app.schemas.commitments import (
    CancelCommitmentResult,
    Commitment,
    CommitmentDetail,
    CommitmentInput,
    CommitmentStatus,
    Fulfillment,
    FulfillmentInput,
    FulfillmentSummary,
)

router = APIRouter(tags=["Commitments"])

SELECT_COMMITMENTS = """
    SELECT
        c.commitment_id,
        c.requirement_id,
        c.org_id,
        o.org_name,
        rr.program_id,
        rp.program_name,
        rr.location_id,
        dl.district,
        dl.tehsil,
        rr.product_id,
        p.product_name,
        p.unit_of_measure,
        c.quantity_committed,
        COALESCE(deliveries.quantity_delivered, 0) AS quantity_delivered,
        GREATEST(c.quantity_committed - COALESCE(deliveries.quantity_delivered, 0), 0)
            AS quantity_remaining,
        c.commitment_date,
        c.expected_delivery_date,
        c.commitment_status
    FROM Commitment c
    JOIN Organization o ON o.org_id = c.org_id
    JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
    JOIN ReliefProgram rp ON rp.program_id = rr.program_id
    JOIN DisasterLocation dl ON dl.location_id = rr.location_id
    JOIN Product p ON p.product_id = rr.product_id
    LEFT JOIN (
        SELECT commitment_id, SUM(quantity_delivered) AS quantity_delivered
          FROM Fulfillment
         GROUP BY commitment_id
    ) AS deliveries ON deliveries.commitment_id = c.commitment_id
"""


def fetch_commitment(cursor, commitment_id):
    cursor.execute(f"{SELECT_COMMITMENTS} WHERE c.commitment_id = %s", (commitment_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(404, "Commitment not found.")
    return row


def fetch_commitment_fulfillments(cursor, commitment_id):
    cursor.execute(
        """SELECT fulfillment_id, commitment_id, verified_by,
                  quantity_delivered, delivery_date, delivery_method, verified_at
             FROM Fulfillment
            WHERE commitment_id = %s
            ORDER BY delivery_date DESC, fulfillment_id DESC""",
        (commitment_id,),
    )
    return cursor.fetchall()


@router.get("/commitments", response_model=list[Commitment])
def list_commitments(
    org_id: int | None = Query(default=None, ge=1),
    program_id: int | None = Query(default=None, ge=1),
    requirement_id: int | None = Query(default=None, ge=1),
    status: CommitmentStatus | None = None,
):
    with get_cursor() as cursor:
        cursor.execute(
            f"""{SELECT_COMMITMENTS}
                WHERE (%(org_id)s IS NULL OR c.org_id = %(org_id)s)
                  AND (%(program_id)s IS NULL OR rr.program_id = %(program_id)s)
                  AND (%(requirement_id)s IS NULL OR c.requirement_id = %(requirement_id)s)
                  AND (%(status)s IS NULL OR c.commitment_status = %(status)s)
                ORDER BY c.commitment_date DESC, c.commitment_id DESC""",
            {
                "org_id": org_id,
                "program_id": program_id,
                "requirement_id": requirement_id,
                "status": status,
            },
        )
        return cursor.fetchall()


@router.post("/commitments", response_model=Commitment, status_code=201)
def create_commitment(data: CommitmentInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"OrgCoordinator"})
        if actor["org_id"] is None:
            raise HTTPException(403, "An organization is required to make a commitment.")

        cursor.callproc(
            "CommitToRequirement",
            (
                actor["org_id"],
                data.requirement_id,
                data.quantity_committed,
                data.expected_delivery_date,
            ),
        )
        commitment_id = None
        for result in cursor.stored_results():
            row = result.fetchone()
            if row is not None:
                mapped = row if isinstance(row, dict) else dict(zip(result.column_names, row))
                commitment_id = mapped.get("commitment_id")
        if commitment_id is None:
            raise HTTPException(500, "Commitment procedure completed without returning an ID.")
        return fetch_commitment(cursor, commitment_id)


@router.get("/fulfillments", response_model=list[FulfillmentSummary])
def list_fulfillments(
    commitment_id: int | None = Query(default=None, ge=1),
    org_id: int | None = Query(default=None, ge=1),
    verified: bool | None = None,
):
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT
                   f.fulfillment_id,
                   f.commitment_id,
                   f.verified_by,
                   f.quantity_delivered,
                   f.delivery_date,
                   f.delivery_method,
                   f.verified_at,
                   c.org_id,
                   o.org_name,
                   c.requirement_id,
                   rr.program_id,
                   p.product_name
                 FROM Fulfillment f
                 JOIN Commitment c ON c.commitment_id = f.commitment_id
                 JOIN Organization o ON o.org_id = c.org_id
                 JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
                 JOIN Product p ON p.product_id = rr.product_id
                WHERE (%(commitment_id)s IS NULL OR f.commitment_id = %(commitment_id)s)
                  AND (%(org_id)s IS NULL OR c.org_id = %(org_id)s)
                  AND (%(verified)s IS NULL
                       OR (%(verified)s = TRUE AND f.verified_at IS NOT NULL)
                       OR (%(verified)s = FALSE AND f.verified_at IS NULL))
                ORDER BY f.delivery_date DESC, f.fulfillment_id DESC""",
            {"commitment_id": commitment_id, "org_id": org_id, "verified": verified},
        )
        return cursor.fetchall()


@router.post("/fulfillments/{fulfillment_id}/verify", response_model=Fulfillment)
def verify_fulfillment(fulfillment_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"Admin"})
        cursor.execute(
            """SELECT fulfillment_id, commitment_id, verified_by,
                      quantity_delivered, delivery_date, delivery_method, verified_at
                 FROM Fulfillment
                WHERE fulfillment_id = %s""",
            (fulfillment_id,),
        )
        existing = cursor.fetchone()
        if existing is None:
            raise HTTPException(404, "Fulfillment not found.")
        if existing["verified_at"] is not None:
            raise HTTPException(409, "Fulfillment has already been verified.")

        cursor.execute(
            """UPDATE Fulfillment
                  SET verified_by = %s,
                      verified_at = CURRENT_TIMESTAMP
                WHERE fulfillment_id = %s""",
            (actor["user_id"], fulfillment_id),
        )
        cursor.execute(
            """SELECT fulfillment_id, commitment_id, verified_by,
                      quantity_delivered, delivery_date, delivery_method, verified_at
                 FROM Fulfillment
                WHERE fulfillment_id = %s""",
            (fulfillment_id,),
        )
        return cursor.fetchone()


@router.get("/commitments/{commitment_id}", response_model=CommitmentDetail)
def get_commitment(commitment_id: int):
    with get_cursor() as cursor:
        commitment = fetch_commitment(cursor, commitment_id)
        return {**commitment, "fulfillments": fetch_commitment_fulfillments(cursor, commitment_id)}


@router.post("/commitments/{commitment_id}/cancel", response_model=CancelCommitmentResult)
def cancel_commitment(commitment_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"Admin", "OrgCoordinator"})
        commitment = fetch_commitment(cursor, commitment_id)
        if actor["role"] == "OrgCoordinator" and actor["org_id"] != commitment["org_id"]:
            raise HTTPException(403, "You can only cancel your own organization's commitments.")

        cursor.callproc("CancelCommitment", (commitment_id,))
        outcome = None
        for result in cursor.stored_results():
            row = result.fetchone()
            if row is not None:
                outcome = row if isinstance(row, dict) else dict(zip(result.column_names, row))
        if outcome is None:
            raise HTTPException(500, "Cancel procedure completed without returning a result.")
        return {
            "commitment_id": outcome["commitment_id"],
            "quantity_delivered": outcome["quantity_delivered"],
            "quantity_returned": outcome["quantity_returned"],
            "commitment_status": "Cancelled",
        }


@router.get("/commitments/{commitment_id}/fulfillments", response_model=list[Fulfillment])
def list_commitment_fulfillments(commitment_id: int):
    with get_cursor() as cursor:
        fetch_commitment(cursor, commitment_id)
        return fetch_commitment_fulfillments(cursor, commitment_id)


@router.post(
    "/commitments/{commitment_id}/fulfillments",
    response_model=Fulfillment,
    status_code=201,
)
def log_fulfillment(
    commitment_id: int,
    data: FulfillmentInput,
    user_id: CurrentUserId,
):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"OrgCoordinator"})
        commitment = fetch_commitment(cursor, commitment_id)
        if actor["org_id"] != commitment["org_id"]:
            raise HTTPException(
                403,
                "You can only log deliveries for your own organization's commitments.",
            )

        values = {
            "commitment_id": commitment_id,
            "quantity_delivered": data.quantity_delivered,
            "delivery_date": data.delivery_date or date.today(),
            "delivery_method": data.delivery_method,
        }
        fulfillment_id = insert_row(cursor, "Fulfillment", values)
        cursor.execute(
            """SELECT fulfillment_id, commitment_id, verified_by,
                      quantity_delivered, delivery_date, delivery_method, verified_at
                 FROM Fulfillment
                WHERE fulfillment_id = %s""",
            (fulfillment_id,),
        )
        return cursor.fetchone()
