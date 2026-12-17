from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

Severity = Literal["Low", "Medium", "High", "Critical"]
DisasterStatus = Literal["Active", "Recovery", "Closed"]
LocationStatus = Literal["Active", "Cleared"]
CampStatus = Literal["Open", "Full", "Closed"]
Province = Literal["Punjab", "Sindh", "KP", "Balochistan", "GB", "AJK", "ICT"]
ShortName = Annotated[str, Field(min_length=1, max_length=100)]
LongName = Annotated[str, Field(min_length=1, max_length=200)]


class DisasterTypeInput(BaseModel):
    type_name: ShortName
    description: str | None = None


class DisasterType(DisasterTypeInput):
    disaster_type_id: int


class LocationInput(BaseModel):
    province: Province
    district: ShortName
    tehsil: ShortName
    affected_population: int = 0
    latitude: float
    longitude: float


class LocationChanges(BaseModel):
    affected_population: int | None = None
    location_status: LocationStatus | None = None


class CampInput(BaseModel):
    camp_no: int
    camp_name: LongName
    capacity: int


class CampChanges(BaseModel):
    camp_name: LongName | None = None
    capacity: int | None = None
    camp_status: CampStatus | None = None


class Camp(CampInput):
    location_id: int
    camp_status: CampStatus


class Location(LocationInput):
    location_id: int
    disaster_id: int
    location_status: LocationStatus


class LocationWithCamps(Location):
    camps: list[Camp]


class LocationOnMap(Location):
    disaster_name: str
    disaster_type: str
    severity_level: Severity
    status: DisasterStatus


class DisasterInput(BaseModel):
    disaster_type_id: int
    disaster_name: LongName
    severity_level: Severity
    declaration_date: date
    projected_end_date: date
    description: str | None = None
    # A disaster must affect at least one place (relationship R2).
    locations: Annotated[list[LocationInput], Field(min_length=1)]


class DisasterChanges(BaseModel):
    disaster_name: LongName | None = None
    severity_level: Severity | None = None
    status: DisasterStatus | None = None
    projected_end_date: date | None = None
    actual_end_date: date | None = None
    description: str | None = None


class Disaster(BaseModel):
    disaster_id: int
    disaster_type_id: int
    disaster_type: str
    disaster_name: str
    severity_level: Severity
    declaration_date: date
    projected_end_date: date
    actual_end_date: date | None
    status: DisasterStatus
    description: str | None


class DisasterDetail(Disaster):
    locations: list[LocationWithCamps]


class DisasterImpact(BaseModel):
    disaster_id: int
    disaster_name: str
    disaster_type: str
    severity_level: Severity
    status: DisasterStatus
    declaration_date: date
    affected_population: int
    location_count: int
    camp_count: int
    registered_households: int
    registered_people: int
    units_distributed: int
    active_organizations: int
    active_field_teams: int
