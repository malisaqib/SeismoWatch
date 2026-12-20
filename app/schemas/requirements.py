from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.products import ProductCategory

Priority = Literal["Low", "Medium", "High", "Critical"]
FulfillmentStatus = Literal["Unfulfilled", "Partially Fulfilled", "Fulfilled"]
ProgramStatus = Literal["Planning", "Active", "Closed"]


class RequirementInput(BaseModel):
    program_id: int = Field(ge=1)
    location_id: int = Field(ge=1)
    product_id: int = Field(ge=1)
    quantity_required: int = Field(gt=0)
    priority: Priority = "Medium"
    needed_by_date: date


class RequirementChanges(BaseModel):
    quantity_required: int | None = Field(default=None, gt=0)
    priority: Priority | None = None
    needed_by_date: date | None = None


class Requirement(BaseModel):
    requirement_id: int
    program_id: int
    program_name: str
    program_status: ProgramStatus
    disaster_id: int
    disaster_name: str
    location_id: int
    province: str
    district: str
    tehsil: str
    product_id: int
    product_name: str
    category: ProductCategory
    unit_of_measure: str
    priority: Priority
    fulfillment_status: FulfillmentStatus
    needed_by_date: date
    quantity_required: int
    quantity_committed: int
    quantity_fulfilled: int
    unmet_quantity: int
    uncommitted_quantity: int
    fulfillment_pct: float
