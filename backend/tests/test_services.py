from datetime import date, time

import pytest

from app.db.session import SessionLocal
from app.models.reservation import Reservation
from app.services.menu_service import (
    check_menu_item_allergens,
    get_menu_item_details,
    search_menu_items,
)
from app.services.reservation_service import (
    cancel_reservation,
    create_reservation,
    find_available_tables,
)
from app.services.restaurant_service import (
    get_opening_hours,
    get_restaurant_info,
    is_restaurant_open,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_restaurant_info_and_hours(db):
    restaurant = get_restaurant_info(db)
    assert restaurant is not None
    assert restaurant.restaurant_name == "The Kitchen"
    assert restaurant.seating_capacity == 62

    hours = get_opening_hours(db)
    assert len(hours) == 7

    status = is_restaurant_open(db)
    assert "is_open" in status


def test_menu_search_and_allergens(db):
    items = search_menu_items(db, query="Paneer")
    assert len(items) > 0

    first_id = items[0].menu_item_id
    details = get_menu_item_details(db, first_id)
    assert details is not None
    assert details["price_inr"] > 0
    assert len(details["ingredients"]) > 0

    allergens = check_menu_item_allergens(db, first_id)
    assert allergens is not None
    assert "known_allergens" in allergens
    assert "supplier_verification_status" in allergens
    assert "cross_contact_status" in allergens


def test_reservation_lifecycle(db):
    target_date = date(2026, 12, 28)
    target_time = time(19, 30)

    tables = find_available_tables(db, target_date, target_time, party_size=4)
    assert len(tables) > 0

    created = create_reservation(
        db,
        customer_name="Test Guest",
        customer_phone="+919999999999",
        reservation_date=target_date,
        reservation_time=target_time,
        party_size=4,
    )
    try:
        assert created.status == "confirmed"
        cancelled = cancel_reservation(db, created.reservation_id, customer_phone="+919999999999")
        assert cancelled.status == "cancelled"
    finally:
        db.query(Reservation).filter(Reservation.reservation_id == created.reservation_id).delete()
        db.commit()
