from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.restaurant import RestaurantHoursOut, RestaurantOut
from app.services.restaurant_service import get_opening_hours, get_restaurant_info

router = APIRouter(prefix="/restaurant", tags=["restaurant"])


@router.get("", response_model=RestaurantOut)
def read_restaurant(db: Session = Depends(get_db)) -> RestaurantOut:
    restaurant = get_restaurant_info(db)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    return RestaurantOut.model_validate(restaurant)


@router.get("/hours", response_model=list[RestaurantHoursOut])
def read_restaurant_hours(
    day_of_week: str | None = None, db: Session = Depends(get_db)
) -> list[RestaurantHoursOut]:
    hours = get_opening_hours(db, day_of_week=day_of_week)
    return [RestaurantHoursOut.model_validate(h) for h in hours]
