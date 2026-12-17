"""Search the audit log (FR-R09). Only database triggers write to it."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query

from app.database import get_cursor
from app.schemas.audit import AuditEntry

router = APIRouter(tags=["Audit log"])


@router.get("/audit", response_model=list[AuditEntry])
def search_audit_log(
    table_name: str | None = None,
    record_id: int | None = None,
    changed_by: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
):
    # Compare with the start of the next day, so the whole last day is included.
    day_after = date_to + timedelta(days=1) if date_to else None
    filters = {
        "table_name = %s": table_name,
        "record_id = %s": record_id,
        "changed_by = %s": changed_by,
        "changed_at >= %s": date_from,
        "changed_at < %s": day_after,
    }
    used = {condition: value for condition, value in filters.items() if value is not None}
    where = f"WHERE {' AND '.join(used)}" if used else ""
    with get_cursor() as cursor:
        cursor.execute(
            f"SELECT * FROM AuditLog {where} ORDER BY changed_at DESC, log_id DESC LIMIT %s",
            (*used.values(), limit),
        )
        return cursor.fetchall()
