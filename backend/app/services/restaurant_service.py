from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.restaurant import Restaurant, RestaurantHours

IST = ZoneInfo("Asia/Kolkata")


def get_restaurant_info(db: Session) -> Restaurant | None:
    return db.scalar(select(Restaurant).limit(1))


def get_opening_hours(db: Session, day_of_week: str | None = None) -> list[RestaurantHours]:
    stmt = select(RestaurantHours)
    if day_of_week:
        stmt = stmt.where(RestaurantHours.day_of_week.ilike(day_of_week.strip()))
    return list(db.scalars(stmt.order_by(RestaurantHours.id)))


def is_restaurant_open(db: Session, check_dt: datetime | None = None) -> dict[str, object]:
    now_ist = check_dt.astimezone(IST) if check_dt else datetime.now(IST)
    day_name = now_ist.strftime("%A")
    current_time = now_ist.time().replace(tzinfo=None)

    hours = db.scalar(
        select(RestaurantHours).where(RestaurantHours.day_of_week.ilike(day_name))
    )
    if hours is None or hours.is_closed:
        return {
            "is_open": False,
            "day_of_week": day_name,
            "checked_time": current_time.strftime("%H:%M"),
            "reason": "Closed on this day",
        }

    is_open = hours.opening_time <= current_time <= hours.closing_time
    return {
        "is_open": is_open,
        "day_of_week": day_name,
        "checked_time": current_time.strftime("%H:%M"),
        "opening_time": hours.opening_time.strftime("%H:%M"),
        "closing_time": hours.closing_time.strftime("%H:%M"),
    }
