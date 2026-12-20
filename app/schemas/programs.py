from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

ProgramStatus = Literal["Planning", "Active", "Closed"]
ProgramName = Annotated[str, Field(min_length=1, max_length=200)]


class ProgramInput(BaseModel):
    disaster_id: int = Field(ge=1)
    program_name: ProgramName
    objectives: str | None = None
    summary: str | None = None
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def end_date_is_not_before_start_date(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class ProgramChanges(BaseModel):
    program_name: ProgramName | None = None
    objectives: str | None = None
    summary: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: ProgramStatus | None = None

    @model_validator(mode="after")
    def supplied_dates_are_in_order(self):
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must be on or after start_date.")
        return self


class Program(BaseModel):
    program_id: int
    disaster_id: int
    created_by: int
    program_name: str
    objectives: str | None
    summary: str | None
    start_date: date
    end_date: date
    closeout_date: date | None
    status: ProgramStatus
    embedded_at: datetime | None


class ProgramEnrollment(BaseModel):
    enrollment_id: int
    program_id: int
    org_id: int
    enrolled_date: date
    enrollment_status: Literal["Active", "Withdrawn"]