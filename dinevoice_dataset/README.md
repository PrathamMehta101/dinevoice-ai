# DineVoice AI: synthetic dataset for "The Kitchen"

> **All data here is synthetic.** The restaurant, ratings, prices, people and bookings are invented.
> Recipes and allergen mappings are illustrative. **Supplier verification and kitchen cross-contact
> checks have NOT been carried out.** Real-world verification is required before any production use.
> Phone numbers are format-valid placeholders: never call or message them.

Regenerate and validate with `python generate_dataset.py` (standard library only).

## Files and keys

| File | Contents | Primary key | Foreign keys |
|---|---|---|---|
| restaurants.csv | The single restaurant | restaurant_id | |
| menu_items.csv | Dishes, prices, availability | menu_item_id | restaurant_id |
| ingredients.csv | Ingredient names | ingredient_id | |
| menu_item_ingredients.csv | Dish to ingredient links | (menu_item_id, ingredient_id) | both columns |
| allergens.csv | Allergen reference | allergen_id | |
| ingredient_allergens.csv | Ingredient to allergen links | (ingredient_id, allergen_id) | both columns |
| menu_allergen_review_status.csv | Verification state per dish | menu_item_id | menu_item_id |
| restaurant_hours.csv | Weekly hours | (restaurant_id, day_of_week) | restaurant_id |
| dining_tables.csv | 20 tables, 62 seats | table_id | restaurant_id |
| reservations.csv | 12 seed bookings | reservation_id | restaurant_id, table_id |

## Relationships

- One restaurant has many menu items, hours rows, tables and reservations.
- Menu items and ingredients are many-to-many, as are ingredients and allergens.
- Each menu item has exactly one review status row.
- Each reservation holds one table. There is no table combining, so the largest party is 6.

Dish allergens are never stored directly. Derive them with a join.

## Allergen rules for the agent

```sql
SELECT DISTINCT a.allergen_name
FROM menu_item_ingredients mi
JOIN ingredient_allergens ia ON ia.ingredient_id = mi.ingredient_id
JOIN allergens a ON a.allergen_id = ia.allergen_id
WHERE mi.menu_item_id = :menu_item_id;
```

Always read `menu_allergen_review_status` in the same tool call.

- **Allergen found:** say the dish contains it.
- **Allergen not found:** say it is not among the listed ingredient allergens, never that the dish is safe.
- **`cross_contact_status = unknown`:** say safety cannot be guaranteed and ask the customer to confirm with staff.
- **`ingredient_mapping_status = needs_review`:** a blend or packaged ingredient has unverified contents (see `safety_notes`).
- **No rows returned:** this does not mean allergen-free.

Enforce these in the tool's return value, not only in the prompt.

## Modelling choices

- Mustard is included as a tenth allergen, beyond the nine requested.
- Coconut is not mapped to Tree nuts (classification differs between countries). Handle coconut questions by ingredient.
- `dietary_classification` holds one value: `contains_dairy`, `vegan` (by listed recipe only) or
  `vegetarian` (no dairy listed, but an ingredient is unverified). No dish contains egg in its listed
  recipe; packaged ice cream is flagged for review.
- `is_closed` and `is_active` are 0/1. `special_requests` uses `none` when empty.
- Seatings are assumed to last 90 minutes. There is no duration column, so define this in your booking logic.
- Reservation statuses are consistent as of 2026-12-22 12:00 IST. Dates are not updated as time passes.
- `created_at` is `YYYY-MM-DD HH:MM` in Asia/Kolkata.
- "Jain preparation" in a booking is a request only. The data does not mark any dish as Jain.

## Importing into SQLite

With Alembic, create the schema in a migration, then load parents before children in the order below.
Keep phone numbers as text (pandas will otherwise drop the `+`). SQLite needs
`PRAGMA foreign_keys = ON` on every connection.

Quick import from inside this folder:

```python
import csv, sqlite3

con = sqlite3.connect("dinevoice.db")
con.execute("PRAGMA foreign_keys = ON")
con.executescript("""
CREATE TABLE restaurants(restaurant_id TEXT PRIMARY KEY, restaurant_name TEXT NOT NULL, location TEXT,
 cuisine TEXT, price_range TEXT, rating REAL, review_count INTEGER, avg_meal_price INTEGER,
 seating_capacity INTEGER, phone_number TEXT, timezone TEXT, description TEXT);
CREATE TABLE menu_items(menu_item_id TEXT PRIMARY KEY, restaurant_id TEXT NOT NULL REFERENCES restaurants,
 item_name TEXT NOT NULL UNIQUE, description TEXT, category TEXT, price_inr INTEGER CHECK(price_inr>0),
 dietary_classification TEXT, availability_status TEXT);
CREATE TABLE ingredients(ingredient_id TEXT PRIMARY KEY, ingredient_name TEXT NOT NULL UNIQUE);
CREATE TABLE allergens(allergen_id TEXT PRIMARY KEY, allergen_name TEXT NOT NULL UNIQUE);
CREATE TABLE menu_item_ingredients(menu_item_id TEXT REFERENCES menu_items,
 ingredient_id TEXT REFERENCES ingredients, PRIMARY KEY(menu_item_id, ingredient_id));
CREATE TABLE ingredient_allergens(ingredient_id TEXT REFERENCES ingredients,
 allergen_id TEXT REFERENCES allergens, PRIMARY KEY(ingredient_id, allergen_id));
CREATE TABLE menu_allergen_review_status(menu_item_id TEXT PRIMARY KEY REFERENCES menu_items,
 ingredient_mapping_status TEXT, supplier_verification_status TEXT, cross_contact_status TEXT,
 last_reviewed TEXT, safety_notes TEXT);
CREATE TABLE restaurant_hours(restaurant_id TEXT REFERENCES restaurants, day_of_week TEXT,
 opening_time TEXT, closing_time TEXT, is_closed INTEGER, PRIMARY KEY(restaurant_id, day_of_week));
CREATE TABLE dining_tables(table_id TEXT PRIMARY KEY, restaurant_id TEXT REFERENCES restaurants,
 table_number INTEGER UNIQUE, seating_capacity INTEGER, is_active INTEGER);
CREATE TABLE reservations(reservation_id TEXT PRIMARY KEY, restaurant_id TEXT REFERENCES restaurants,
 customer_name TEXT, customer_phone TEXT, reservation_date TEXT, reservation_time TEXT,
 party_size INTEGER CHECK(party_size>0), table_id TEXT REFERENCES dining_tables, status TEXT,
 special_requests TEXT, created_at TEXT);
""")
order = ["restaurants", "menu_items", "ingredients", "allergens", "menu_item_ingredients",
         "ingredient_allergens", "menu_allergen_review_status", "restaurant_hours",
         "dining_tables", "reservations"]
with con:
    for table in order:
        with open(f"{table}.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cols = list(rows[0])
        con.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                        [tuple(r[c] for c in cols) for r in rows])
con.close()
```
