"""Organization registration, inventory and performance reports."""

from fastapi import APIRouter, HTTPException, Query

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row
from app.schemas.organizations import (
    ApprovalStatus,
    InventoryItem,
    InventoryUpdate,
    LeaderboardEntry,
    Organization,
    OrganizationApproval,
    OrganizationDashboardProgram,
    OrganizationInput,
    ReliabilityReport,
    OrganizationType,
)

router = APIRouter(tags=["Organizations"])

ORGANIZATION_SELECT = """
    SELECT o.*,
           gu.government_tier,
           gu.parent_authority,
           ngo.registration_number,
           ngo.registration_authority,
           ngo.is_international,
           ngo.focus_area
      FROM Organization o
      LEFT JOIN GovernmentUnit gu ON gu.org_id = o.org_id
      LEFT JOIN NonGovernmentOrg ngo ON ngo.org_id = o.org_id
"""


def fetch_organization(cursor, org_id):
    cursor.execute(f"{ORGANIZATION_SELECT} WHERE o.org_id = %s", (org_id,))
    organization = cursor.fetchone()
    if organization is None:
        raise HTTPException(404, "Organization not found.")
    return organization


def require_organization_manager(cursor, user_id, org_id):
    actor = require_actor(cursor, user_id, {"Admin", "OrgCoordinator"})
    if actor["role"] == "OrgCoordinator" and actor["org_id"] != org_id:
        raise HTTPException(403, "You can only manage your own organization.")
    return actor


@router.get("/organizations", response_model=list[Organization])
def list_organizations(
    approval_status: ApprovalStatus | None = None,
    org_type: OrganizationType | None = None,
):
    with get_cursor() as cursor:
        cursor.execute(
            f"""{ORGANIZATION_SELECT}
                WHERE (%(approval_status)s IS NULL
                       OR o.approval_status = %(approval_status)s)
                  AND (%(org_type)s IS NULL OR o.org_type = %(org_type)s)
                ORDER BY o.org_name, o.org_id""",
            {"approval_status": approval_status, "org_type": org_type},
        )
        return cursor.fetchall()


@router.post("/organizations", response_model=Organization, status_code=201)
def register_organization(data: OrganizationInput):
    common_fields = {
        "org_name": data.org_name,
        "org_type": data.org_type,
        "contact_email": data.contact_email,
        "contact_phone": data.contact_phone,
        "head_office_city": data.head_office_city,
        "approval_status": "Pending",
        "approved_by": None,
        "approval_date": None,
    }

    with get_cursor() as cursor:
        org_id = insert_row(cursor, "Organization", common_fields)
        if data.org_type == "Government":
            insert_row(
                cursor,
                "GovernmentUnit",
                {
                    "org_id": org_id,
                    "government_tier": data.government_tier,
                    "parent_authority": data.parent_authority,
                },
            )
        else:
            insert_row(
                cursor,
                "NonGovernmentOrg",
                {
                    "org_id": org_id,
                    "registration_number": data.registration_number,
                    "registration_authority": data.registration_authority,
                    "is_international": data.is_international,
                    "focus_area": data.focus_area,
                },
            )
        return fetch_organization(cursor, org_id)


@router.get("/organizations/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard(program_id: int = Query(ge=1)):
    with get_cursor() as cursor:
        cursor.execute(
            "SELECT program_id FROM ReliefProgram WHERE program_id = %s",
            (program_id,),
        )
        if cursor.fetchone() is None:
            raise HTTPException(404, "Program not found.")
        cursor.execute(
            """SELECT program_id, program_name, org_id, org_name,
                      total_units_delivered, rank_within_program
                 FROM OrgFulfillmentLeaderboard
                WHERE program_id = %s
                ORDER BY rank_within_program, org_id""",
            (program_id,),
        )
        return cursor.fetchall()


@router.get(
    "/organizations/me/dashboard",
    response_model=list[OrganizationDashboardProgram],
)
def get_own_dashboard(user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"OrgCoordinator"})
        if actor["org_id"] is None:
            raise HTTPException(403, "An organization is required to view this dashboard.")
        cursor.execute(
            """SELECT rp.program_id,
                      rp.program_name,
                      SUM(c.quantity_committed) AS quantity_committed,
                      SUM(COALESCE(deliveries.quantity_delivered, 0))
                          AS quantity_delivered
                 FROM Commitment c
                 JOIN ResourceRequirement rr ON rr.requirement_id = c.requirement_id
                 JOIN ReliefProgram rp ON rp.program_id = rr.program_id
                 LEFT JOIN (
                     SELECT commitment_id, SUM(quantity_delivered) AS quantity_delivered
                       FROM Fulfillment
                      GROUP BY commitment_id
                 ) AS deliveries ON deliveries.commitment_id = c.commitment_id
                WHERE c.org_id = %s
                GROUP BY rp.program_id, rp.program_name
                ORDER BY rp.start_date DESC, rp.program_id DESC""",
            (actor["org_id"],),
        )
        return cursor.fetchall()


@router.get(
    "/organizations/{org_id}/reliability",
    response_model=ReliabilityReport,
)
def get_reliability_report(org_id: int):
    with get_cursor() as cursor:
        fetch_organization(cursor, org_id)
        cursor.execute(
            """SELECT o.org_id,
                      o.org_name,
                      COALESCE(SUM(c.quantity_committed), 0) AS quantity_committed,
                      COALESCE(
                          SUM(COALESCE(deliveries.quantity_delivered, 0)), 0
                      ) AS quantity_delivered,
                      CASE
                          WHEN COALESCE(SUM(c.quantity_committed), 0) = 0 THEN 0
                          ELSE ROUND(
                              SUM(COALESCE(deliveries.quantity_delivered, 0))
                                  / SUM(c.quantity_committed),
                              4
                          )
                      END AS reliability_ratio,
                      COALESCE(
                          SUM(c.commitment_status = 'Cancelled'), 0
                      ) AS cancelled_commitments
                 FROM Organization o
                 LEFT JOIN Commitment c ON c.org_id = o.org_id
                 LEFT JOIN (
                     SELECT commitment_id, SUM(quantity_delivered) AS quantity_delivered
                       FROM Fulfillment
                      GROUP BY commitment_id
                 ) AS deliveries ON deliveries.commitment_id = c.commitment_id
                WHERE o.org_id = %s
                GROUP BY o.org_id, o.org_name""",
            (org_id,),
        )
        return cursor.fetchone()


@router.get(
    "/organizations/{org_id}/inventory",
    response_model=list[InventoryItem],
)
def list_inventory(org_id: int):
    with get_cursor() as cursor:
        fetch_organization(cursor, org_id)
        cursor.execute(
            """SELECT org_id, product_id, quantity_available, last_updated
                 FROM OrgInventory
                WHERE org_id = %s
                ORDER BY product_id""",
            (org_id,),
        )
        return cursor.fetchall()


@router.post(
    "/organizations/{org_id}/inventory",
    response_model=InventoryItem,
)
def set_inventory(
    org_id: int,
    data: InventoryUpdate,
    user_id: CurrentUserId,
):
    with get_cursor(user_id) as cursor:
        require_organization_manager(cursor, user_id, org_id)
        fetch_organization(cursor, org_id)
        cursor.execute(
            """INSERT INTO OrgInventory
                   (org_id, product_id, quantity_available, last_updated)
               VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
               ON DUPLICATE KEY UPDATE
                   quantity_available = %s,
                   last_updated = CURRENT_TIMESTAMP""",
            (
                org_id,
                data.product_id,
                data.quantity_available,
                data.quantity_available,
            ),
        )
        cursor.execute(
            """SELECT org_id, product_id, quantity_available, last_updated
                 FROM OrgInventory
                WHERE org_id = %s AND product_id = %s""",
            (org_id, data.product_id),
        )
        return cursor.fetchone()


@router.patch(
    "/organizations/{org_id}/approval",
    response_model=Organization,
)
def set_organization_approval(
    org_id: int,
    data: OrganizationApproval,
    user_id: CurrentUserId,
):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        fetch_organization(cursor, org_id)
        if data.approval_status == "Approved":
            cursor.execute(
                """UPDATE Organization
                      SET approval_status = %s,
                          approved_by = %s,
                          approval_date = CURRENT_TIMESTAMP
                    WHERE org_id = %s""",
                (data.approval_status, user_id, org_id),
            )
        else:
            cursor.execute(
                "UPDATE Organization SET approval_status = %s WHERE org_id = %s",
                (data.approval_status, org_id),
            )
        return fetch_organization(cursor, org_id)


@router.get("/organizations/{org_id}", response_model=Organization)
def get_organization(org_id: int):
    with get_cursor() as cursor:
        return fetch_organization(cursor, org_id)
