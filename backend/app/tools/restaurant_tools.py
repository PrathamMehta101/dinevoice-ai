from datetime import date, time
import re

from langchain_core.tools import tool
from pydantic import BaseModel, Field, field_validator

from app.db.session import SessionLocal
from app.services.menu_service import (
    check_menu_item_allergens as svc_check_allergens,
    get_menu_item_details as svc_get_menu_item_details,
    search_menu_items as svc_search_menu_items,
)
from app.services.reservation_service import (
    cancel_reservation as svc_cancel_reservation,
    create_reservation as svc_create_reservation,
    find_available_tables as svc_find_available_tables,
)
from app.services.restaurant_service import (
    get_opening_hours as svc_get_opening_hours,
    get_restaurant_info as svc_get_restaurant_info,
)

PHONE_REGEX = re.compile(r"^\+?[0-9]{10,15}$")


def _clean_phone(value: str) -> str:
    cleaned = value.strip().replace(" ", "").replace("-", "")
    if not PHONE_REGEX.match(cleaned):
        raise ValueError("Phone number must be 10 to 15 digits, optionally starting with '+'")
    return cleaned


class EmptyInput(BaseModel):
    pass


class OpeningHoursInput(BaseModel):
    day_of_week: str | None = Field(
        default=None,
        description="Optional day name such as Monday, Tuesday, etc. Omit to get all 7 days.",
    )


class SearchMenuInput(BaseModel):
    query: str | None = Field(default=None, description="Dish name or keyword to search for.")
    category: str | None = Field(default=None, description="Optional menu category filter.")
    available_only: bool = Field(default=True, description="Only return currently available items.")


class MenuItemIdInput(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=20, description="Menu item ID, e.g. M001.")


class CheckAvailabilityInput(BaseModel):
    reservation_date: str = Field(..., description="Reservation date in YYYY-MM-DD format.")
    reservation_time: str = Field(..., description="Reservation time in HH:MM format (24-hour).")
    party_size: int = Field(..., ge=1, le=20, description="Number of guests (1 to 20).")


class CreateReservationInput(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=120, description="Guest full name.")
    customer_phone: str = Field(..., min_length=10, max_length=20, description="Guest phone number.")
    reservation_date: str = Field(..., description="Reservation date in YYYY-MM-DD format.")
    reservation_time: str = Field(..., description="Reservation time in HH:MM format (24-hour).")
    party_size: int = Field(..., ge=1, le=20, description="Number of guests (1 to 20).")
    special_requests: str = Field(default="none", max_length=500, description="Optional special requests.")
    table_id: str | None = Field(
        default=None,
        max_length=20,
        description="Optional specific table_id selected by the customer on the floor plan, e.g. T005.",
    )

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _clean_phone(value)


class CancelReservationInput(BaseModel):
    reservation_id: str = Field(..., min_length=1, max_length=20, description="Reservation ID, e.g. RES001.")
    customer_phone: str = Field(..., min_length=10, max_length=20, description="Guest phone number for verification.")

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _clean_phone(value)


@tool(args_schema=EmptyInput)
def get_restaurant_info() -> dict[str, object]:
    """Get general information about The Kitchen restaurant in Mumbai (location, cuisine, capacity, phone, description)."""
    db = SessionLocal()
    try:
        r = svc_get_restaurant_info(db)
        if r is None:
            return {"error": "Restaurant information not found."}
        return {
            "restaurant_name": r.restaurant_name,
            "location": r.location,
            "cuisine": r.cuisine,
            "price_range": r.price_range,
            "rating": float(r.rating),
            "seating_capacity": r.seating_capacity,
            "phone_number": r.phone_number,
            "timezone": r.timezone,
            "description": r.description,
        }
    finally:
        db.close()


@tool(args_schema=OpeningHoursInput)
def get_opening_hours(day_of_week: str | None = None) -> dict[str, object]:
    """Get opening and closing hours for The Kitchen, optionally filtered by day_of_week."""
    db = SessionLocal()
    try:
        hours = svc_get_opening_hours(db, day_of_week=day_of_week)
        return {
            "hours": [
                {
                    "day_of_week": h.day_of_week,
                    "opening_time": h.opening_time.strftime("%H:%M"),
                    "closing_time": h.closing_time.strftime("%H:%M"),
                    "is_closed": h.is_closed,
                }
                for h in hours
            ]
        }
    finally:
        db.close()


@tool(args_schema=SearchMenuInput)
def search_menu(
    query: str | None = None,
    category: str | None = None,
    available_only: bool = True,
) -> dict[str, object]:
    """Search The Kitchen's Indian vegetarian menu by dish name, keyword, or category."""
    db = SessionLocal()
    try:
        items = svc_search_menu_items(db, query=query, category=category, available_only=available_only)
        return {
            "count": len(items),
            "items": [
                {
                    "menu_item_id": item.menu_item_id,
                    "item_name": item.item_name,
                    "category": item.category,
                    "price_inr": float(item.price_inr),
                    "dietary_classification": item.dietary_classification,
                    "availability_status": item.availability_status,
                }
                for item in items[:15]
            ],
        }
    finally:
        db.close()


@tool(args_schema=MenuItemIdInput)
def get_menu_item_details(item_id: str) -> dict[str, object]:
    """Get full details, INR price, availability, and ingredients for a specific menu item ID."""
    db = SessionLocal()
    try:
        details = svc_get_menu_item_details(db, item_id)
        if details is None:
            return {"error": f"Menu item '{item_id}' not found."}
        return details
    finally:
        db.close()


@tool(args_schema=MenuItemIdInput)
def check_allergens(item_id: str) -> dict[str, object]:
    """Check known allergens, supplier verification status, and cross-contact status for a menu item ID."""
    db = SessionLocal()
    try:
        report = svc_check_allergens(db, item_id)
        if report is None:
            return {"error": f"Menu item '{item_id}' not found."}
        return report
    finally:
        db.close()


@tool(args_schema=CheckAvailabilityInput)
def check_availability(
    reservation_date: str,
    reservation_time: str,
    party_size: int,
) -> dict[str, object]:
    """Check if a table is available for the given date, time, and party size."""
    db = SessionLocal()
    try:
        parsed_date = date.fromisoformat(reservation_date.strip())
        parsed_time = time.fromisoformat(reservation_time.strip())
        tables = svc_find_available_tables(
            db,
            reservation_date=parsed_date,
            reservation_time=parsed_time,
            party_size=party_size,
        )
        return {
            "available": len(tables) > 0,
            "available_table_count": len(tables),
            "suggested_table": (
                {
                    "table_id": tables[0].table_id,
                    "table_number": tables[0].table_number,
                    "seating_capacity": tables[0].seating_capacity,
                }
                if tables
                else None
            ),
            "available_tables": [
                {
                    "table_id": t.table_id,
                    "table_number": t.table_number,
                    "seating_capacity": t.seating_capacity,
                }
                for t in tables[:10]
            ],
        }
    except ValueError as exc:
        return {"available": False, "error": str(exc)}
    finally:
        db.close()


@tool(args_schema=CreateReservationInput)
def create_reservation(
    customer_name: str,
    customer_phone: str,
    reservation_date: str,
    reservation_time: str,
    party_size: int,
    special_requests: str = "none",
    table_id: str | None = None,
) -> dict[str, object]:
    """Create a confirmed table reservation after the customer has explicitly confirmed."""
    db = SessionLocal()
    try:
        parsed_date = date.fromisoformat(reservation_date.strip())
        parsed_time = time.fromisoformat(reservation_time.strip())
        res = svc_create_reservation(
            db,
            customer_name=customer_name,
            customer_phone=customer_phone,
            reservation_date=parsed_date,
            reservation_time=parsed_time,
            party_size=party_size,
            special_requests=special_requests,
            table_id=table_id,
        )
        return {
            "reservation_id": res.reservation_id,
            "customer_name": res.customer_name,
            "reservation_date": res.reservation_date.isoformat(),
            "reservation_time": res.reservation_time.strftime("%H:%M"),
            "party_size": res.party_size,
            "table_id": res.table_id,
            "status": res.status,
        }
    except ValueError as exc:
        return {"error": str(exc)}
    finally:
        db.close()


@tool(args_schema=CancelReservationInput)
def cancel_reservation(reservation_id: str, customer_phone: str) -> dict[str, object]:
    """Cancel an existing reservation after verifying reservation_id and customer_phone."""
    db = SessionLocal()
    try:
        res = svc_cancel_reservation(db, reservation_id=reservation_id, customer_phone=customer_phone)
        return {
            "reservation_id": res.reservation_id,
            "status": res.status,
        }
    except ValueError as exc:
        return {"error": str(exc)}
    finally:
        db.close()


ALL_RESTAURANT_TOOLS = [
    get_restaurant_info,
    get_opening_hours,
    search_menu,
    get_menu_item_details,
    check_allergens,
    check_availability,
    create_reservation,
    cancel_reservation,
]
