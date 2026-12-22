from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.menu import (
    Allergen,
    Ingredient,
    IngredientAllergen,
    MenuAllergenReviewStatus,
    MenuItem,
    MenuItemIngredient,
)


def search_menu_items(
    db: Session,
    query: str | None = None,
    category: str | None = None,
    available_only: bool = False,
) -> list[MenuItem]:
    stmt = select(MenuItem)
    if query:
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(MenuItem.item_name.ilike(pattern) | MenuItem.description.ilike(pattern))
    if category:
        stmt = stmt.where(MenuItem.category.ilike(category.strip()))
    if available_only:
        stmt = stmt.where(MenuItem.availability_status == "available")
    return list(db.scalars(stmt.order_by(MenuItem.menu_item_id)))


def get_menu_item_details(db: Session, item_id: str) -> dict[str, object] | None:
    item = db.scalar(
        select(MenuItem)
        .options(
            joinedload(MenuItem.ingredient_links).joinedload(MenuItemIngredient.ingredient),
            joinedload(MenuItem.allergen_review_status),
        )
        .where(MenuItem.menu_item_id == item_id.strip())
    )
    if item is None:
        return None

    ingredients = [link.ingredient.ingredient_name for link in item.ingredient_links]
    return {
        "menu_item_id": item.menu_item_id,
        "item_name": item.item_name,
        "description": item.description,
        "category": item.category,
        "price_inr": float(item.price_inr),
        "dietary_classification": item.dietary_classification,
        "availability_status": item.availability_status,
        "ingredients": sorted(ingredients),
    }


def check_menu_item_allergens(db: Session, item_id: str) -> dict[str, object] | None:
    item = db.scalar(select(MenuItem).where(MenuItem.menu_item_id == item_id.strip()))
    if item is None:
        return None

    ingredients = list(
        db.scalars(
            select(Ingredient.ingredient_name)
            .join(MenuItemIngredient, MenuItemIngredient.ingredient_id == Ingredient.ingredient_id)
            .where(MenuItemIngredient.menu_item_id == item.menu_item_id)
            .order_by(Ingredient.ingredient_name)
        )
    )

    known_allergens = list(
        db.scalars(
            select(Allergen.allergen_name)
            .join(IngredientAllergen, IngredientAllergen.allergen_id == Allergen.allergen_id)
            .join(MenuItemIngredient, MenuItemIngredient.ingredient_id == IngredientAllergen.ingredient_id)
            .where(MenuItemIngredient.menu_item_id == item.menu_item_id)
            .distinct()
            .order_by(Allergen.allergen_name)
        )
    )

    review = db.scalar(
        select(MenuAllergenReviewStatus).where(MenuAllergenReviewStatus.menu_item_id == item.menu_item_id)
    )

    supplier_status = review.supplier_verification_status if review else "unknown"
    cross_contact = review.cross_contact_status if review else "unknown"
    mapping_status = review.ingredient_mapping_status if review else "unknown"
    safety_verified = (
        mapping_status == "verified"
        and supplier_status == "verified"
        and cross_contact == "verified_safe"
    )

    return {
        "menu_item_id": item.menu_item_id,
        "item_name": item.item_name,
        "ingredients": ingredients,
        "known_allergens": known_allergens,
        "ingredient_mapping_status": mapping_status,
        "supplier_verification_status": supplier_status,
        "cross_contact_status": cross_contact,
        "safety_verified": safety_verified,
        "safety_notes": (
            review.safety_notes
            if review
            else "Allergen review status unavailable; cannot guarantee allergen safety. Please confirm with staff."
        ),
    }
