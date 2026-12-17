from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Json


class AuditEntry(BaseModel):
    log_id: int
    table_name: str
    record_id: int
    action_type: Literal["INSERT", "UPDATE", "DELETE"]
    old_value: Json | None
    new_value: Json | None
    changed_by: int | None
    changed_at: datetime
