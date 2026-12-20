from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, SecretStr, model_validator

UserRole = Literal["Admin", "OrgCoordinator", "FieldOfficer"]
UserName = Annotated[str, Field(min_length=1, max_length=200)]
EmailAddress = Annotated[
    str,
    Field(
        min_length=3,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]


class UserInput(BaseModel):
    org_id: int | None = Field(default=None, ge=1)
    full_name: UserName
    email: EmailAddress
    password: SecretStr = Field(min_length=8, max_length=128)
    role: UserRole

    @model_validator(mode="after")
    def require_organization_for_non_admin(self):
        if self.role != "Admin" and self.org_id is None:
            raise ValueError("Organization Coordinators and Field Officers need an organization.")
        return self


class UserChanges(BaseModel):
    org_id: int | None = Field(default=None, ge=1)
    full_name: UserName | None = None
    email: EmailAddress | None = None
    password: SecretStr | None = Field(default=None, min_length=8, max_length=128)
    role: UserRole | None = None
    is_active: bool | None = None


class User(BaseModel):
    user_id: int
    org_id: int | None
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime