from datetime import date, datetime, time, timedelta
import uuid
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reservation import DiningTable, Reservation
from app.models.restaurant import Restaurant, RestaurantHours

IST = ZoneInfo("Asia/Kolkata")
DEFAULT_RESERVATION_DURATION_MINUTES = 90
ACTIVE_RESERVATION_STATUSES = {"confirmed", "pending"}


def _time_windows_overlap(start_a: time, start_b: time, duration_minutes: int) -> bool:
    anchor = date(2000, 1, 1)
    dt_a_start = datetime.combine(anchor, start_a)
    dt_a_end = dt_a_start + timedelta(minutes=duration_minutes)
    dt_b_start = datetime.combine(anchor, start_b)
    dt_b_end = dt_b_start + timedelta(minutes=duration_minutes)
    return dt_a_start < dt_b_end and dt_b_start < dt_a_end


def _validate_open_for_reservation(
    db: Session, reservation_date: date, reservation_time: time
) -> str | None:
    today_ist = datetime.now(IST).date()
    if reservation_date < today_ist:
        return "Cannot book a reservation for a past date."

    day_name = reservation_date.strftime("%A")
    hours = db.scalar(
        select(RestaurantHours).where(RestaurantHours.day_of_week.ilike(day_name))
    )
    if hours is None or hours.is_closed:
        return f"Restaurant is closed on {day_name}."
    if not (hours.opening_time <= reservation_time <= hours.closing_time):
        return (
            f"Requested time {reservation_time.strftime('%H:%M')} is outside opening hours "
            f"({hours.opening_time.strftime('%H:%M')} - {hours.closing_time.strftime('%H:%M')})."
        )
    return None


def find_available_tables(
    db: Session,
    reservation_date: date,
    reservation_time: time,
    party_size: int,
    duration_minutes: int = DEFAULT_RESERVATION_DURATION_MINUTES,
    lock_rows: bool = False,
) -> list[DiningTable]:
    if party_size <= 0:
        raise ValueError("party_size must be greater than 0")

    closed_reason = _validate_open_for_reservation(db, reservation_date, reservation_time)
    if closed_reason:
        return []

    table_stmt = (
        select(DiningTable)
        .where(
            DiningTable.is_active.is_(True),
            DiningTable.seating_capacity >= party_size,
        )
        .order_by(DiningTable.seating_capacity.asc(), DiningTable.table_number.asc())
    )
    if lock_rows:
        table_stmt = table_stmt.with_for_update()

    candidate_tables = list(db.scalars(table_stmt))
    if not candidate_tables:
        return []

    existing_reservations = list(
        db.scalars(
            select(Reservation).where(
                Reservation.reservation_date == reservation_date,
                Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
            )
        )
    )

    busy_table_ids = {
        res.table_id
        for res in existing_reservations
        if _time_windows_overlap(res.reservation_time, reservation_time, duration_minutes)
    }

    return [table for table in candidate_tables if table.table_id not in busy_table_ids]


def get_table_floor_plan(
    db: Session,
    reservation_date: date,
    reservation_time: time,
    party_size: int,
    duration_minutes: int = DEFAULT_RESERVATION_DURATION_MINUTES,
) -> dict[str, object]:
    if party_size <= 0:
        raise ValueError("party_size must be greater than 0")

    all_tables = list(
        db.scalars(select(DiningTable).order_by(DiningTable.table_number.asc()))
    )
    closed_reason = _validate_open_for_reservation(db, reservation_date, reservation_time)
    if closed_reason:
        return {
            "is_restaurant_open": False,
            "message": closed_reason,
            "tables": [
                {
                    "table_id": t.table_id,
                    "table_number": t.table_number,
                    "seating_capacity": t.seating_capacity,
                    "is_active": t.is_active,
                    "status": "unavailable",
                }
                for t in all_tables
            ],
        }

    existing_reservations = list(
        db.scalars(
            select(Reservation).where(
                Reservation.reservation_date == reservation_date,
                Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
            )
        )
    )
    busy_table_ids = {
        res.table_id
        for res in existing_reservations
        if _time_windows_overlap(res.reservation_time, reservation_time, duration_minutes)
    }

    items: list[dict[str, object]] = []
    available_count = 0
    for t in all_tables:
        if not t.is_active:
            table_status = "unavailable"
        elif t.table_id in busy_table_ids:
            table_status = "booked"
        elif t.seating_capacity < party_size:
            table_status = "unavailable"
        else:
            table_status = "available"
            available_count += 1

        items.append(
            {
                "table_id": t.table_id,
                "table_number": t.table_number,
                "seating_capacity": t.seating_capacity,
                "is_active": t.is_active,
                "status": table_status,
            }
        )

    message = (
        f"{available_count} table(s) available for {party_size} guest(s)."
        if available_count > 0
        else f"No tables available for {party_size} guest(s) at this time."
    )
    return {
        "is_restaurant_open": True,
        "message": message,
        "tables": items,
    }


def create_reservation(
    db: Session,
    customer_name: str,
    customer_phone: str,
    reservation_date: date,
    reservation_time: time,
    party_size: int,
    special_requests: str = "none",
    duration_minutes: int = DEFAULT_RESERVATION_DURATION_MINUTES,
    table_id: str | None = None,
) -> Reservation:
    if party_size <= 0:
        raise ValueError("party_size must be greater than 0")

    closed_reason = _validate_open_for_reservation(db, reservation_date, reservation_time)
    if closed_reason:
        raise ValueError(closed_reason)

    restaurant = db.scalar(select(Restaurant).limit(1))
    if restaurant is None:
        raise ValueError("Restaurant record not found")

    cleaned_phone = customer_phone.strip()
    existing_same_guest = list(
        db.scalars(
            select(Reservation).where(
                Reservation.customer_phone == cleaned_phone,
                Reservation.reservation_date == reservation_date,
                Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
            )
        )
    )
    if any(
        _time_windows_overlap(res.reservation_time, reservation_time, duration_minutes)
        for res in existing_same_guest
    ):
        raise ValueError(
            "An active reservation already exists for this phone number around the requested time."
        )

    available_tables = find_available_tables(
        db,
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
        duration_minutes=duration_minutes,
        lock_rows=True,
    )
    if not available_tables:
        raise ValueError("No tables available for the requested date, time, and party size.")

    if table_id:
        requested_id = table_id.strip()
        chosen_table = next((t for t in available_tables if t.table_id == requested_id), None)
        if chosen_table is None:
            raise ValueError(
                f"Table '{requested_id}' is not available for the requested date, time, and party size."
            )
    else:
        chosen_table = available_tables[0]
    reservation = Reservation(
        reservation_id=f"RES-{uuid.uuid4().hex[:8].upper()}",
        restaurant_id=restaurant.restaurant_id,
        customer_name=customer_name.strip(),
        customer_phone=customer_phone.strip(),
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
        table_id=chosen_table.table_id,
        status="confirmed",
        special_requests=special_requests.strip() or "none",
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


def cancel_reservation(
    db: Session,
    reservation_id: str,
    customer_phone: str | None = None,
) -> Reservation:
    reservation = db.scalar(
        select(Reservation).where(Reservation.reservation_id == reservation_id.strip())
    )
    if reservation is None:
        raise ValueError(f"Reservation '{reservation_id}' not found.")
    if customer_phone and reservation.customer_phone != customer_phone.strip():
        raise ValueError("Phone number does not match the reservation.")
    if reservation.status == "cancelled":
        raise ValueError(f"Reservation '{reservation_id}' is already cancelled.")

    reservation.status = "cancelled"
    db.commit()
    db.refresh(reservation)
    return reservation
