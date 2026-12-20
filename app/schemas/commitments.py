from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

CommitmentStatus = Literal["Active", "Fulfilled", "Cancelled"]
DeliveryMethod = Literal["Direct", "Via Warehouse", "At Camp"]


class CommitmentInput(BaseModel):
    requirement_id: int = Field(ge=1)
    quantity_committed: int = Field(gt=0)
    expected_delivery_date: date | None = None


class FulfillmentInput(BaseModel):
    quantity_delivered: int = Field(gt=0)
    delivery_date: date | None = None
    delivery_method: DeliveryMethod


class Fulfillment(BaseModel):
    fulfillment_id: int
    commitment_id: int
    verified_by: int | None
    quantity_delivered: int
    delivery_date: date
    delivery_method: DeliveryMethod
    verified_at: datetime | None


class FulfillmentSummary(Fulfillment):
    org_id: int
    org_name: str
    requirement_id: int
    program_id: int
    product_name: str


class Commitment(BaseModel):
    commitment_id: int
    requirement_id: int
    org_id: int
    org_name: str
    program_id: int
    program_name: str
    location_id: int
    district: str
    tehsil: str
    product_id: int
    product_name: str
    unit_of_measure: str
    quantity_committed: int
    quantity_delivered: int
    quantity_remaining: int
    commitment_date: date
    expected_delivery_date: date
    commitment_status: CommitmentStatus


class CommitmentDetail(Commitment):
    fulfillments: list[Fulfillment]


class CancelCommitmentResult(BaseModel):
    commitment_id: int
    quantity_delivered: int
    quantity_returned: int
    commitment_status: CommitmentStatus
