import csv
from pathlib import Path
import sys

DATASET_DIR = Path(__file__).resolve().parents[2] / "dinevoice_dataset"


def load_csv(filename: str) -> list[dict[str, str]]:
    path = DATASET_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing dataset file: {path}")
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_unique_pk(rows: list[dict[str, str]], pk: str, table: str) -> set[str]:
    seen: set[str] = set()
    for i, row in enumerate(rows, start=1):
        val = (row.get(pk) or "").strip()
        if not val:
            raise ValueError(f"{table} row {i}: missing primary key '{pk}'")
        if val in seen:
            raise ValueError(f"{table} row {i}: duplicate primary key '{pk}={val}'")
        seen.add(val)
    return seen


def check_fk(rows: list[dict[str, str]], fk: str, valid_ids: set[str], table: str) -> None:
    for i, row in enumerate(rows, start=1):
        val = (row.get(fk) or "").strip()
        if not val:
            raise ValueError(f"{table} row {i}: missing foreign key '{fk}'")
        if val not in valid_ids:
            raise ValueError(f"{table} row {i}: invalid foreign key '{fk}={val}'")


def main() -> int:
    restaurants = load_csv("restaurants.csv")
    menu_items = load_csv("menu_items.csv")
    ingredients = load_csv("ingredients.csv")
    allergens = load_csv("allergens.csv")
    menu_item_ingredients = load_csv("menu_item_ingredients.csv")
    ingredient_allergens = load_csv("ingredient_allergens.csv")
    review_statuses = load_csv("menu_allergen_review_status.csv")
    restaurant_hours = load_csv("restaurant_hours.csv")
    dining_tables = load_csv("dining_tables.csv")
    reservations = load_csv("reservations.csv")

    restaurant_ids = check_unique_pk(restaurants, "restaurant_id", "restaurants")
    menu_item_ids = check_unique_pk(menu_items, "menu_item_id", "menu_items")
    ingredient_ids = check_unique_pk(ingredients, "ingredient_id", "ingredients")
    allergen_ids = check_unique_pk(allergens, "allergen_id", "allergens")
    # restaurant_hours uses composite key (restaurant_id, day_of_week)
    seen_hours: set[tuple[str, str]] = set()
    for i, row in enumerate(restaurant_hours, start=1):
        key = ((row.get("restaurant_id") or "").strip(), (row.get("day_of_week") or "").strip())
        if not key[0] or not key[1]:
            raise ValueError(f"restaurant_hours row {i}: missing restaurant_id or day_of_week")
        if key in seen_hours:
            raise ValueError(f"restaurant_hours row {i}: duplicate (restaurant_id, day_of_week)={key}")
        seen_hours.add(key)
    table_ids = check_unique_pk(dining_tables, "table_id", "dining_tables")
    check_unique_pk(reservations, "reservation_id", "reservations")

    # Foreign keys
    check_fk(menu_items, "restaurant_id", restaurant_ids, "menu_items")
    check_fk(restaurant_hours, "restaurant_id", restaurant_ids, "restaurant_hours")
    check_fk(dining_tables, "restaurant_id", restaurant_ids, "dining_tables")

    check_fk(menu_item_ingredients, "menu_item_id", menu_item_ids, "menu_item_ingredients")
    check_fk(menu_item_ingredients, "ingredient_id", ingredient_ids, "menu_item_ingredients")

    check_fk(ingredient_allergens, "ingredient_id", ingredient_ids, "ingredient_allergens")
    check_fk(ingredient_allergens, "allergen_id", allergen_ids, "ingredient_allergens")

    check_fk(review_statuses, "menu_item_id", menu_item_ids, "menu_allergen_review_status")

    check_fk(reservations, "restaurant_id", restaurant_ids, "reservations")
    check_fk(reservations, "table_id", table_ids, "reservations")

    # Capacity check: must equal 62 seats
    total_capacity = sum(int(row["seating_capacity"]) for row in dining_tables)
    if total_capacity != 62:
        raise ValueError(f"Expected total dining table capacity of 62 seats, got {total_capacity}")

    print("Dataset validation passed:")
    print(f"  restaurants: {len(restaurants)}")
    print(f"  menu_items: {len(menu_items)}")
    print(f"  ingredients: {len(ingredients)}")
    print(f"  allergens: {len(allergens)}")
    print(f"  menu_item_ingredients: {len(menu_item_ingredients)}")
    print(f"  ingredient_allergens: {len(ingredient_allergens)}")
    print(f"  menu_allergen_review_status: {len(review_statuses)}")
    print(f"  restaurant_hours: {len(restaurant_hours)}")
    print(f"  dining_tables: {len(dining_tables)} (total capacity: {total_capacity} seats)")
    print(f"  reservations: {len(reservations)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Dataset validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
