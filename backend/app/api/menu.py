from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.menu import AllergenReportOut, MenuItemDetailOut, MenuItemOut
from app.services.menu_service import (
    check_menu_item_allergens,
    get_menu_item_details,
    search_menu_items,
)

router = APIRouter(prefix="/menu", tags=["menu"])


@router.get("", response_model=list[MenuItemOut])
def list_menu(
    category: str | None = None,
    available_only: bool = False,
    db: Session = Depends(get_db),
) -> list[MenuItemOut]:
    items = search_menu_items(db, category=category, available_only=available_only)
    return [MenuItemOut.model_validate(item) for item in items]


@router.get("/search", response_model=list[MenuItemOut])
def search_menu(
    q: str = Query(..., min_length=1, max_length=100),
    category: str | None = None,
    available_only: bool = False,
    db: Session = Depends(get_db),
) -> list[MenuItemOut]:
    items = search_menu_items(db, query=q, category=category, available_only=available_only)
    return [MenuItemOut.model_validate(item) for item in items]


@router.get("/{item_id}", response_model=MenuItemDetailOut)
def read_menu_item(item_id: str, db: Session = Depends(get_db)) -> MenuItemDetailOut:
    details = get_menu_item_details(db, item_id)
    if details is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return MenuItemDetailOut(**details)


@router.get("/{item_id}/allergens", response_model=AllergenReportOut)
def read_menu_item_allergens(item_id: str, db: Session = Depends(get_db)) -> AllergenReportOut:
    report = check_menu_item_allergens(db, item_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return AllergenReportOut(**report)
