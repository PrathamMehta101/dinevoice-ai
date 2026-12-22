from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.reservation import Reservation

client = TestClient(app)


def test_restaurant_endpoints():
    res = client.get("/restaurant")
    assert res.status_code == 200
    assert res.json()["restaurant_name"] == "The Kitchen"

    hours = client.get("/restaurant/hours")
    assert hours.status_code == 200
    assert len(hours.json()) == 7


def test_menu_endpoints():
    menu = client.get("/menu")
    assert menu.status_code == 200
    assert len(menu.json()) == 70

    search = client.get("/menu/search", params={"q": "Paneer"})
    assert search.status_code == 200
    assert len(search.json()) > 0

    item_id = search.json()[0]["menu_item_id"]
    detail = client.get(f"/menu/{item_id}")
    assert detail.status_code == 200
    assert "ingredients" in detail.json()

    allergens = client.get(f"/menu/{item_id}/allergens")
    assert allergens.status_code == 200
    assert "known_allergens" in allergens.json()

    missing = client.get("/menu/NONEXISTENT")
    assert missing.status_code == 404


def test_reservation_endpoints_and_validation():
    avail = client.get(
        "/reservations/availability",
        params={"reservation_date": "2026-12-29", "reservation_time": "19:30", "party_size": 4},
    )
    assert avail.status_code == 200
    assert avail.json()["available"] is True

    bad_phone = client.post(
        "/reservations",
        json={
            "customer_name": "Invalid Phone",
            "customer_phone": "123",
            "reservation_date": "2026-12-29",
            "reservation_time": "19:30",
            "party_size": 2,
        },
    )
    assert bad_phone.status_code == 422

    created = client.post(
        "/reservations",
        json={
            "customer_name": "API Test Guest",
            "customer_phone": "+919888888888",
            "reservation_date": "2026-12-29",
            "reservation_time": "19:30",
            "party_size": 4,
            "special_requests": "Window seat",
        },
    )
    assert created.status_code == 201
    res_id = created.json()["reservation_id"]

    try:
        cancelled = client.post(
            f"/reservations/{res_id}/cancel",
            json={"customer_phone": "+919888888888"},
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"
    finally:
        db = SessionLocal()
        try:
            db.query(Reservation).filter(Reservation.reservation_id == res_id).delete()
            db.commit()
        finally:
            db.close()
