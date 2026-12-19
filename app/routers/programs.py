"""Relief program management and organization enrollment."""

from fastapi import APIRouter, HTTPException

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row
from app.schemas.programs import (
    Program,
    ProgramChanges,
    ProgramEnrollment,
    ProgramInput,
    ProgramStatus,
)

router = APIRouter(tags=["Programs"])


def fetch_program(cursor, program_id):
    cursor.execute("SELECT * FROM ReliefProgram WHERE program_id = %s", (program_id,))
    program = cursor.fetchone()
    if program is None:
        raise HTTPException(404, "Program not found.")
    return program


@router.get("/programs", response_model=list[Program])
def list_programs(status: ProgramStatus | None = None, disaster_id: int | None = None):
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT *
                 FROM ReliefProgram
                WHERE (%(status)s IS NULL OR status = %(status)s)
                  AND (%(disaster_id)s IS NULL OR disaster_id = %(disaster_id)s)
                ORDER BY start_date DESC, program_id DESC""",
            {"status": status, "disaster_id": disaster_id},
        )
        return cursor.fetchall()


@router.post("/programs", response_model=Program, status_code=201)
def create_program(data: ProgramInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"Admin"})
        values = {"created_by": actor["user_id"], **data.model_dump()}
        program_id = insert_row(cursor, "ReliefProgram", values)
        return fetch_program(cursor, program_id)


@router.get("/programs/{program_id}", response_model=Program)
def get_program(program_id: int):
    with get_cursor() as cursor:
        return fetch_program(cursor, program_id)


@router.patch("/programs/{program_id}", response_model=Program)
def update_program(program_id: int, data: ProgramChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        fetch_program(cursor, program_id)
        update_row(
            cursor,
            "ReliefProgram",
            {"program_id": program_id},
            data.model_dump(exclude_unset=True),
        )
        return fetch_program(cursor, program_id)


@router.post(
    "/programs/{program_id}/enroll",
    response_model=ProgramEnrollment,
    status_code=201,
)
def enroll_in_program(program_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"OrgCoordinator"})
        if actor["org_id"] is None:
            raise HTTPException(403, "An organization is required to enroll.")

        cursor.callproc(
            "RegisterOrganizationForProgram",
            (actor["org_id"], program_id),
        )
        for result in cursor.stored_results():
            result.fetchall()

        cursor.execute(
            """SELECT enrollment_id, program_id, org_id, enrolled_date, enrollment_status
                 FROM ProgramEnrollment
                WHERE program_id = %s AND org_id = %s""",
            (program_id, actor["org_id"]),
        )
        enrollment = cursor.fetchone()
        if enrollment is None:
            raise HTTPException(500, "Enrollment procedure completed without an enrollment.")
        return enrollment


@router.post("/programs/{program_id}/withdraw", response_model=ProgramEnrollment)
def withdraw_from_program(program_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        actor = require_actor(cursor, user_id, {"OrgCoordinator"})
        if actor["org_id"] is None:
            raise HTTPException(403, "An organization is required to withdraw.")

        cursor.execute(
            """UPDATE ProgramEnrollment
                  SET enrollment_status = 'Withdrawn'
                WHERE program_id = %s
                  AND org_id = %s
                  AND enrollment_status = 'Active'""",
            (program_id, actor["org_id"]),
        )
        if cursor.rowcount == 0:
            cursor.execute(
                """SELECT enrollment_id, program_id, org_id, enrolled_date, enrollment_status
                     FROM ProgramEnrollment
                    WHERE program_id = %s AND org_id = %s""",
                (program_id, actor["org_id"]),
            )
            if cursor.fetchone() is None:
                raise HTTPException(404, "Enrollment not found.")
            raise HTTPException(409, "Enrollment has already been withdrawn.")

        cursor.execute(
            """SELECT enrollment_id, program_id, org_id, enrolled_date, enrollment_status
                 FROM ProgramEnrollment
                WHERE program_id = %s AND org_id = %s""",
            (program_id, actor["org_id"]),
        )
        return cursor.fetchone()
