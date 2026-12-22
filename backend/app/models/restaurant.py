from datetime import time
from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    restaurant_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    restaurant_name: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    cuisine: Mapped[str] = mapped_column(String(100), nullable=False)
    price_range: Mapped[str] = mapped_column(String(20), nullable=False)
    rating: Mapped[Decimal] = mapped_column(Numeric(3, 1), nullable=False)
    review_count: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_meal_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    seating_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    description: Mapped[str] = mapped_column(Text, nullable=False)

    hours: Mapped[list["RestaurantHours"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    menu_items: Mapped[list["MenuItem"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    dining_tables: Mapped[list["DiningTable"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    reservations: Mapped[list["Reservation"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )


class RestaurantHours(Base):
    __tablename__ = "restaurant_hours"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "day_of_week", name="uq_restaurant_hours_day"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    restaurant_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("restaurants.restaurant_id", ondelete="CASCADE"), nullable=False, index=True
    )
    day_of_week: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    opening_time: Mapped[time] = mapped_column(Time, nullable=False)
    closing_time: Mapped[time] = mapped_column(Time, nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    restaurant: Mapped["Restaurant"] = relationship(back_populates="hours")
