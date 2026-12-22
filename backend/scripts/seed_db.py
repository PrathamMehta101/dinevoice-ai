import argparse
import csv
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

# Ensure backend/ is on sys.path when run as a script
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.models import (
    Allergen,
    DiningTable,
    Ingredient,
    IngredientAllergen,
    MenuAllergenReviewStatus,
    MenuItem,
    MenuItemIngredient,
    Reservation,
    Restaurant,
    RestaurantHours,
)

DATASET_DIR = Path(__file__).resolve().parents[2] / "dinevoice_dataset"
IST = ZoneInfo("Asia/Kolkata")


def load_csv(filename: str) -> list[dict[str, str]]:
    path = DATASET_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing dataset file: {path}")
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_bool(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes"}


def parse_time(val: str) -> time:
    return time.fromisoformat(val.strip())


def parse_date(val: str) -> date:
    return date.fromisoformat(val.strip())


def parse_datetime_ist(val: str) -> datetime:
    dt = datetime.strptime(val.strip(), "%Y-%m-%d %H:%M")
    return dt.replace(tzinfo=IST)


def reset_tables(db: Session) -> None:
    for model in [
        Reservation,
        DiningTable,
        RestaurantHours,
        MenuAllergenReviewStatus,
        IngredientAllergen,
        MenuItemIngredient,
        Allergen,
        Ingredient,
        MenuItem,
        Restaurant,
    ]:
        db.query(model).delete()
    db.flush()


def seed_all(db: Session) -> dict[str, int]:
    counts: dict[str, int] = {}

    restaurants = load_csv("restaurants.csv")
    for r in restaurants:
        db.merge(
            Restaurant(
                restaurant_id=r["restaurant_id"].strip(),
                restaurant_name=r["restaurant_name"].strip(),
                location=r["location"].strip(),
                cuisine=r["cuisine"].strip(),
                price_range=r["price_range"].strip(),
                rating=Decimal(r["rating"].strip()),
                review_count=int(r["review_count"].strip()),
                avg_meal_price=Decimal(r["avg_meal_price"].strip()),
                seating_capacity=int(r["seating_capacity"].strip()),
                phone_number=r["phone_number"].strip(),
                timezone=r["timezone"].strip(),
                description=r["description"].strip(),
            )
        )
    counts["restaurants"] = len(restaurants)

    menu_items = load_csv("menu_items.csv")
    for m in menu_items:
        db.merge(
            MenuItem(
                menu_item_id=m["menu_item_id"].strip(),
                restaurant_id=m["restaurant_id"].strip(),
                item_name=m["item_name"].strip(),
                description=m["description"].strip(),
                category=m["category"].strip(),
                price_inr=Decimal(m["price_inr"].strip()),
                dietary_classification=m["dietary_classification"].strip(),
                availability_status=m["availability_status"].strip(),
            )
        )
    counts["menu_items"] = len(menu_items)

    ingredients = load_csv("ingredients.csv")
    for ing in ingredients:
        db.merge(
            Ingredient(
                ingredient_id=ing["ingredient_id"].strip(),
                ingredient_name=ing["ingredient_name"].strip(),
            )
        )
    counts["ingredients"] = len(ingredients)

    allergens = load_csv("allergens.csv")
    for a in allergens:
        db.merge(
            Allergen(
                allergen_id=a["allergen_id"].strip(),
                allergen_name=a["allergen_name"].strip(),
            )
        )
    counts["allergens"] = len(allergens)

    db.flush()

    mii_rows = load_csv("menu_item_ingredients.csv")
    for row in mii_rows:
        db.merge(
            MenuItemIngredient(
                menu_item_id=row["menu_item_id"].strip(),
                ingredient_id=row["ingredient_id"].strip(),
            )
        )
    counts["menu_item_ingredients"] = len(mii_rows)

    ia_rows = load_csv("ingredient_allergens.csv")
    for row in ia_rows:
        db.merge(
            IngredientAllergen(
                ingredient_id=row["ingredient_id"].strip(),
                allergen_id=row["allergen_id"].strip(),
            )
        )
    counts["ingredient_allergens"] = len(ia_rows)

    review_rows = load_csv("menu_allergen_review_status.csv")
    for row in review_rows:
        db.merge(
            MenuAllergenReviewStatus(
                menu_item_id=row["menu_item_id"].strip(),
                ingredient_mapping_status=row["ingredient_mapping_status"].strip(),
                supplier_verification_status=row["supplier_verification_status"].strip(),
                cross_contact_status=row["cross_contact_status"].strip(),
                last_reviewed=parse_date(row["last_reviewed"]),
                safety_notes=row["safety_notes"].strip(),
            )
        )
    counts["menu_allergen_review_status"] = len(review_rows)

    hours_rows = load_csv("restaurant_hours.csv")
    for row in hours_rows:
        rid = row["restaurant_id"].strip()
        day = row["day_of_week"].strip()
        existing = db.scalar(
            select(RestaurantHours).where(
                RestaurantHours.restaurant_id == rid,
                RestaurantHours.day_of_week == day,
            )
        )
        if existing is None:
            db.add(
                RestaurantHours(
                    restaurant_id=rid,
                    day_of_week=day,
                    opening_time=parse_time(row["opening_time"]),
                    closing_time=parse_time(row["closing_time"]),
                    is_closed=parse_bool(row["is_closed"]),
                )
            )
        else:
            existing.opening_time = parse_time(row["opening_time"])
            existing.closing_time = parse_time(row["closing_time"])
            existing.is_closed = parse_bool(row["is_closed"])
    counts["restaurant_hours"] = len(hours_rows)

    table_rows = load_csv("dining_tables.csv")
    for row in table_rows:
        db.merge(
            DiningTable(
                table_id=row["table_id"].strip(),
                restaurant_id=row["restaurant_id"].strip(),
                table_number=int(row["table_number"].strip()),
                seating_capacity=int(row["seating_capacity"].strip()),
                is_active=parse_bool(row["is_active"]),
            )
        )
    counts["dining_tables"] = len(table_rows)

    db.flush()

    res_rows = load_csv("reservations.csv")
    for row in res_rows:
        db.merge(
            Reservation(
                reservation_id=row["reservation_id"].strip(),
                restaurant_id=row["restaurant_id"].strip(),
                customer_name=row["customer_name"].strip(),
                customer_phone=row["customer_phone"].strip(),
                reservation_date=parse_date(row["reservation_date"]),
                reservation_time=parse_time(row["reservation_time"]),
                party_size=int(row["party_size"].strip()),
                table_id=row["table_id"].strip(),
                status=row["status"].strip(),
                special_requests=row["special_requests"].strip() or "none",
                created_at=parse_datetime_ist(row["created_at"]),
            )
        )
    counts["reservations"] = len(res_rows)
    return counts


def verify_counts(db: Session, expected: dict[str, int]) -> None:
    models = {
        "restaurants": Restaurant,
        "menu_items": MenuItem,
        "ingredients": Ingredient,
        "allergens": Allergen,
        "menu_item_ingredients": MenuItemIngredient,
        "ingredient_allergens": IngredientAllergen,
        "menu_allergen_review_status": MenuAllergenReviewStatus,
        "restaurant_hours": RestaurantHours,
        "dining_tables": DiningTable,
        "reservations": Reservation,
    }
    print("Database row counts:")
    for name, model in models.items():
        actual = db.scalar(select(func.count()).select_from(model))
        exp = expected[name]
        status = "OK" if actual == exp else f"MISMATCH (expected {exp})"
        print(f"  {name}: {actual} [{status}]")
        if actual != exp:
            raise RuntimeError(f"Row count mismatch for {name}: got {actual}, expected {exp}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed DineVoice AI PostgreSQL database.")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.reset:
            print("Resetting existing tables...")
            reset_tables(db)
        expected = seed_all(db)
        db.commit()
        verify_counts(db, expected)
        print("Seeding completed successfully.")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"Seeding failed, rolled back transaction: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
