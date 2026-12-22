from datetime import date, datetime, time
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

PHONE_REGEX = re.compile(r"^\+?[0-9]{10,15}$")


class DiningTableOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    table_id: str
    table_number: int
    seating_capacity: int


class TableFloorPlanItem(BaseModel):
    table_id: str
    table_number: int
    seating_capacity: int
    is_active: bool
    status: str


class TableFloorPlanOut(BaseModel):
    reservation_date: date
    reservation_time: time
    party_size: int
    is_restaurant_open: bool
    message: str
    tables: list[TableFloorPlanItem]


class AvailabilityOut(BaseModel):
    reservation_date: date
    reservation_time: time
    party_size: int
    available: bool
    available_tables: list[DiningTableOut]


class ReservationCreateRequest(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=120)
    customer_phone: str = Field(..., min_length=10, max_length=20)
    reservation_date: date
    reservation_time: time
    party_size: int = Field(..., ge=1, le=20)
    special_requests: str = Field(default="none", max_length=500)
    table_id: str | None = Field(default=None, max_length=20)

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = value.strip().replace(" ", "").replace("-", "")
        if not PHONE_REGEX.match(cleaned):
            raise ValueError("Phone number must be 10 to 15 digits, optionally starting with '+'")
        return cleaned


class ReservationCancelRequest(BaseModel):
    customer_phone: str | None = Field(default=None, min_length=10, max_length=20)

    @field_validator("customer_phone")
    @classmethod
    def validate_optional_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().replace(" ", "").replace("-", "")
        if not PHONE_REGEX.match(cleaned):
            raise ValueError("Phone number must be 10 to 15 digits, optionally starting with '+'")
        return cleaned


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reservation_id: str
    restaurant_id: str
    customer_name: str
    customer_phone: str
    reservation_date: date
    reservation_time: time
    party_size: int
    table_id: str
    status: str
    special_requests: str
    created_at: datetime
