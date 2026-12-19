from datetime import datetime
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

OrganizationType = Literal["Government", "NGO"]
ApprovalStatus = Literal["Pending", "Approved", "Rejected", "Suspended"]
GovernmentTier = Literal["Federal", "Provincial", "District"]
FocusArea = Literal["Medical", "Food", "Shelter", "WASH", "Logistics", "Multi-sector"]
OrganizationName = Annotated[str, Field(min_length=1, max_length=200)]
EmailAddress = Annotated[
    str,
    Field(
        min_length=3,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]


class OrganizationBaseInput(BaseModel):
    org_name: OrganizationName
    contact_email: EmailAddress
    contact_phone: str | None = Field(default=None, max_length=30)
    head_office_city: str | None = Field(default=None, max_length=100)


class GovernmentOrganizationInput(OrganizationBaseInput):
    org_type: Literal["Government"]
    government_tier: GovernmentTier
    parent_authority: str | None = Field(default=None, max_length=200)


class NonGovernmentOrganizationInput(OrganizationBaseInput):
    org_type: Literal["NGO"]
    registration_number: str = Field(min_length=1, max_length=100)
    registration_authority: str = Field(min_length=1, max_length=200)
    is_international: bool = False
    focus_area: FocusArea


OrganizationInput = Annotated[
    Union[GovernmentOrganizationInput, NonGovernmentOrganizationInput],
    Field(discriminator="org_type"),
]


class OrganizationChanges(BaseModel):
    org_name: OrganizationName | None = None
    contact_email: EmailAddress | None = None
    contact_phone: str | None = Field(default=None, max_length=30)
    head_office_city: str | None = Field(default=None, max_length=100)


class OrganizationApproval(BaseModel):
    approval_status: Literal["Approved", "Rejected", "Suspended"]


class Organization(BaseModel):
    org_id: int
    org_name: str
    org_type: OrganizationType
    contact_email: str
    contact_phone: str | None
    head_office_city: str | None
    approval_status: ApprovalStatus
    approved_by: int | None
    approval_date: datetime | None
    government_tier: GovernmentTier | None = None
    parent_authority: str | None = None
    registration_number: str | None = None
    registration_authority: str | None = None
    is_international: bool | None = None
    focus_area: FocusArea | None = None


class InventoryUpdate(BaseModel):
    product_id: int = Field(ge=1)
    quantity_available: int = Field(ge=0)


class InventoryItem(BaseModel):
    org_id: int
    product_id: int
    quantity_available: int
    last_updated: datetime


class LeaderboardEntry(BaseModel):
    program_id: int
    program_name: str
    org_id: int
    org_name: str
    total_units_delivered: int
    rank_within_program: int


class ReliabilityReport(BaseModel):
    org_id: int
    org_name: str
    quantity_committed: int
    quantity_delivered: int
    reliability_ratio: float
    cancelled_commitments: int


class OrganizationDashboardProgram(BaseModel):
    program_id: int
    program_name: str
    quantity_committed: int
    quantity_delivered: int