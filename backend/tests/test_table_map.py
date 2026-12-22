from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.reservation import Reservation

client = TestClient(app)


def test_table_floor_plan_and_selected_table_booking():
    res = client.get(
        "/reservations/tables",
        params={"reservation_date": "2027-01-10", "reservation_time": "20:00", "party_size": 4},
    )
    assert res.status_code == 200
    plan = res.json()
    assert plan["is_restaurant_open"] is True
    assert len(plan["tables"]) == 20

    # 2-seat tables must be unavailable for party_size=4; >=4-seat tables should be available
    two_seaters = [t for t in plan["tables"] if t["seating_capacity"] == 2]
    assert all(t["status"] == "unavailable" for t in two_seaters)

    four_seater = next(t for t in plan["tables"] if t["seating_capacity"] >= 4 and t["status"] == "available")
    selected_id = four_seater["table_id"]

    # Book the selected table
    booked = client.post(
        "/reservations",
        json={
            "customer_name": "Map Guest",
            "customer_phone": "+919333333333",
            "reservation_date": "2027-01-10",
            "reservation_time": "20:00",
            "party_size": 4,
            "table_id": selected_id,
        },
    )
    assert booked.status_code == 201
    booked_data = booked.json()
    assert booked_data["table_id"] == selected_id
    res_id = booked_data["reservation_id"]

    try:
        # Refresh floor plan: selected_id must now be 'booked' for overlapping time
        refreshed = client.get(
            "/reservations/tables",
            params={"reservation_date": "2027-01-10", "reservation_time": "20:30", "party_size": 4},
        )
        assert refreshed.status_code == 200
        updated_table = next(t for t in refreshed.json()["tables"] if t["table_id"] == selected_id)
        assert updated_table["status"] == "booked"

        # Another guest trying to book the same table at overlapping time must be rejected
        conflict = client.post(
            "/reservations",
            json={
                "customer_name": "Second Guest",
                "customer_phone": "+919222222222",
                "reservation_date": "2027-01-10",
                "reservation_time": "20:30",
                "party_size": 4,
                "table_id": selected_id,
            },
        )
        assert conflict.status_code == 400
    finally:
        db = SessionLocal()
        try:
            db.query(Reservation).filter(Reservation.reservation_id == res_id).delete()
            db.commit()
        finally:
            db.close()
