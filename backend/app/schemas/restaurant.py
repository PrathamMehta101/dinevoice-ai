from datetime import time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    restaurant_id: str
    restaurant_name: str
    location: str
    cuisine: str
    price_range: str
    rating: Decimal
    review_count: int
    avg_meal_price: Decimal
    seating_capacity: int
    phone_number: str
    timezone: str
    description: str


class RestaurantHoursOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day_of_week: str
    opening_time: time
    closing_time: time
    is_closed: bool
