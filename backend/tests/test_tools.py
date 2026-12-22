import pytest
from pydantic import ValidationError

from app.db.session import SessionLocal
from app.models.reservation import Reservation
from app.tools.restaurant_tools import (
    ALL_RESTAURANT_TOOLS,
    cancel_reservation,
    check_allergens,
    check_availability,
    create_reservation,
    get_menu_item_details,
    get_opening_hours,
    get_restaurant_info,
    search_menu,
)


def test_all_eight_tools_registered():
    assert len(ALL_RESTAURANT_TOOLS) == 8


def test_info_and_menu_tools():
    info = get_restaurant_info.invoke({})
    assert info["restaurant_name"] == "The Kitchen"

    hours = get_opening_hours.invoke({"day_of_week": "Monday"})
    assert len(hours["hours"]) == 1

    menu = search_menu.invoke({"query": "Paneer"})
    assert menu["count"] > 0

    item_id = menu["items"][0]["menu_item_id"]
    details = get_menu_item_details.invoke({"item_id": item_id})
    assert details["price_inr"] > 0

    allergens = check_allergens.invoke({"item_id": item_id})
    assert "known_allergens" in allergens


def test_reservation_tools_and_validation():
    avail = check_availability.invoke(
        {"reservation_date": "2026-12-30", "reservation_time": "20:00", "party_size": 4}
    )
    assert avail["available"] is True

    with pytest.raises(ValidationError):
        create_reservation.invoke(
            {
                "customer_name": "Bad Phone",
                "customer_phone": "123",
                "reservation_date": "2026-12-30",
                "reservation_time": "20:00",
                "party_size": 2,
            }
        )

    created = create_reservation.invoke(
        {
            "customer_name": "Tool Test Guest",
            "customer_phone": "+919777777777",
            "reservation_date": "2026-12-30",
            "reservation_time": "20:00",
            "party_size": 4,
        }
    )
    assert created["status"] == "confirmed"
    res_id = created["reservation_id"]

    try:
        cancelled = cancel_reservation.invoke(
            {"reservation_id": res_id, "customer_phone": "+919777777777"}
        )
        assert cancelled["status"] == "cancelled"
    finally:
        db = SessionLocal()
        try:
            db.query(Reservation).filter(Reservation.reservation_id == res_id).delete()
            db.commit()
        finally:
            db.close()
