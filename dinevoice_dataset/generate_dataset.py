#!/usr/bin/env python3
"""Generate and validate the synthetic DineVoice AI dataset (standard library only).

Usage: python generate_dataset.py
Writes 10 CSV files and validation_report.json next to this script.
All data is synthetic. Allergen data is NOT verified for real-world use.
"""
import csv, json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent
RID = "R0001"
REVIEW_DATE = "2026-12-22"
AS_OF = datetime(2026, 12, 22, 12, 0)   # fixed "now" so output is reproducible
DURATION = timedelta(minutes=90)        # assumed length of one seating

ALLERGENS = ["Peanuts", "Tree nuts", "Milk", "Eggs", "Soy", "Wheat/Gluten",
             "Fish", "Shellfish", "Sesame", "Mustard"]

# Ingredients grouped by known allergen(s); "" means no allergen from the reference list.
INGREDIENT_GROUPS = {
    "Milk": "Paneer|Milk|Butter|Ghee|Fresh cream|Curd|Buttermilk|Cheese|Khoya|Condensed milk",
    "Tree nuts": "Cashews|Almonds|Pistachios",
    "Peanuts": "Peanuts|Groundnut oil",
    "Sesame": "Sesame seeds",
    "Mustard": "Mustard seeds",
    "Soy": "Tofu|Soya chunks",
    "Wheat/Gluten": "Wheat flour|Refined wheat flour|Semolina|Pav bread",
    "Soy,Wheat/Gluten": "Soy sauce",
    "": "Rice|Basmati rice|Rice flour|Flattened rice|Sago|Gram flour|Jowar flour|Cornflour|"
        "Chickpeas|Kidney beans|Black lentils|Pigeon peas|Split chickpeas|Black gram|Moong beans|"
        "Moth beans|Tomatoes|Onions|Garlic|Ginger|Potatoes|Cauliflower|Green peas|Carrots|"
        "French beans|Capsicum|Spinach|Fenugreek leaves|Brinjal|Okra|Drumstick|Pumpkin|"
        "Purple yam|Sweet potato|Flat beans|Raw banana|Mushrooms|Sweet corn|Cabbage|Cucumber|"
        "Green chillies|Red chilli powder|Turmeric|Cumin seeds|Coriander powder|Coriander leaves|"
        "Mint leaves|Curry leaves|Black pepper|Cardamom|Saffron|Tamarind|Kokum|Lemon juice|"
        "Coconut|Coconut milk|Jaggery|Sugar|Salt|Sunflower oil|Yeast|Tea leaves|Coffee|Soda water",
}

# Processed or blended items whose full composition is unverified.
NEEDS_REVIEW = {
    "Asafoetida (compounded)": "compounded hing is often blended with wheat flour",
    "Garam masala": "spice blend",
    "Sambar powder": "spice blend; may include compounded asafoetida",
    "Chaat masala": "spice blend; may include compounded asafoetida",
    "Chole masala": "spice blend",
    "Pav bhaji masala": "spice blend",
    "Biryani masala": "spice blend",
    "Goda masala": "spice blend; may include sesame, coconut or asafoetida",
    "Kolhapuri masala": "spice blend; may include sesame, peanuts or coconut",
    "Pav bread": "bakery product; may include milk, soy or other additives",
    "Soy sauce": "brand formulation unverified",
    "Sev": "fried snack; spices and frying oil unverified",
    "Papad": "packaged product; spice mix unverified",
    "Mango pulp": "packaged product; additives unverified",
    "Rose syrup": "packaged product; additives unverified",
    "Vanilla ice cream": "packaged dessert; may include eggs, nuts or soy",
}
# Names that must also appear in the ingredient table with their mapped allergen.
EXTRA_REVIEW_ALLERGENS = {"Vanilla ice cream": ["Milk"]}

# name | price | description | ingredients
MENU = {
"Starters": """
Paneer Tikka|320|Char-grilled paneer in spiced curd marinade|Paneer,Curd,Capsicum,Onions,Ginger,Garlic,Red chilli powder,Garam masala,Sunflower oil,Lemon juice,Salt
Hara Bhara Kebab|260|Spinach and green pea patties|Spinach,Green peas,Potatoes,Cornflour,Ginger,Green chillies,Chaat masala,Sunflower oil,Salt
Veg Seekh Kebab|280|Minced vegetable skewers|Potatoes,Carrots,French beans,Paneer,Gram flour,Ginger,Garlic,Garam masala,Butter,Salt
Crispy Corn|240|Fried sweet corn tossed with pepper|Sweet corn,Cornflour,Rice flour,Onions,Capsicum,Black pepper,Sunflower oil,Salt
Chilli Paneer|310|Indo-Chinese paneer with capsicum|Paneer,Cornflour,Capsicum,Onions,Garlic,Ginger,Green chillies,Soy sauce,Sunflower oil,Salt
Vegetable Manchurian|270|Vegetable dumplings in soy-garlic sauce|Cabbage,Carrots,Refined wheat flour,Cornflour,Garlic,Ginger,Soy sauce,Sunflower oil,Salt
Mushroom Pepper Fry|290|Mushrooms tossed with black pepper|Mushrooms,Onions,Black pepper,Curry leaves,Garlic,Sunflower oil,Salt
Masala Papad|90|Roasted papad with onion-tomato topping|Papad,Onions,Tomatoes,Coriander leaves,Chaat masala,Lemon juice""",
"North Indian main course": """
Paneer Butter Masala|360|Paneer in a buttery tomato-cashew gravy|Paneer,Butter,Fresh cream,Cashews,Tomatoes,Onions,Ginger,Garlic,Garam masala,Red chilli powder,Sugar,Salt
Dal Makhani|320|Slow-cooked black lentils with butter and cream|Black lentils,Kidney beans,Butter,Fresh cream,Tomatoes,Onions,Ginger,Garlic,Garam masala,Salt
Palak Paneer|340|Paneer in spinach gravy|Paneer,Spinach,Fresh cream,Onions,Garlic,Ginger,Cumin seeds,Ghee,Salt
Chole Bhature|280|Spiced chickpeas with fried leavened bread|Chickpeas,Refined wheat flour,Semolina,Curd,Yeast,Onions,Tomatoes,Ginger,Chole masala,Sunflower oil,Salt
Dal Tadka|240|Yellow dal tempered with ghee and cumin|Pigeon peas,Ghee,Cumin seeds,Garlic,Onions,Tomatoes,Turmeric,Asafoetida (compounded),Salt
Aloo Gobi|250|Dry potato and cauliflower curry|Potatoes,Cauliflower,Onions,Tomatoes,Turmeric,Cumin seeds,Coriander powder,Sunflower oil,Salt
Malai Kofta|370|Paneer-potato dumplings in cashew cream gravy|Paneer,Potatoes,Cornflour,Cashews,Fresh cream,Onions,Tomatoes,Cardamom,Garam masala,Sunflower oil,Salt
Bhindi Masala|240|Okra stir-fried with onion and spices|Okra,Onions,Tomatoes,Turmeric,Coriander powder,Sunflower oil,Salt
Soya Chaap Curry|300|Soya chunks in onion-tomato gravy|Soya chunks,Curd,Onions,Tomatoes,Ginger,Garlic,Garam masala,Sunflower oil,Salt
Tofu Matar|310|Tofu and green pea curry|Tofu,Green peas,Onions,Tomatoes,Ginger,Garlic,Cumin seeds,Sunflower oil,Salt""",
"South Indian": """
Plain Dosa|140|Crisp fermented rice and lentil crepe|Rice,Black gram,Sunflower oil,Coconut,Split chickpeas,Green chillies,Pigeon peas,Sambar powder,Tamarind,Tomatoes,Mustard seeds,Curry leaves,Salt
Masala Dosa|180|Dosa with potato filling, sambar and chutney|Rice,Black gram,Potatoes,Onions,Turmeric,Mustard seeds,Curry leaves,Coconut,Split chickpeas,Green chillies,Pigeon peas,Sambar powder,Tamarind,Tomatoes,Sunflower oil,Salt
Idli Sambar|120|Steamed rice cakes with sambar and chutney|Rice,Black gram,Pigeon peas,Sambar powder,Tamarind,Drumstick,Pumpkin,Onions,Tomatoes,Coconut,Split chickpeas,Green chillies,Mustard seeds,Curry leaves,Salt
Medu Vada|140|Fried lentil doughnuts with sambar and chutney|Black gram,Black pepper,Curry leaves,Sunflower oil,Pigeon peas,Sambar powder,Tamarind,Tomatoes,Coconut,Split chickpeas,Mustard seeds,Salt
Onion Uttapam|170|Thick rice-lentil pancake with onion|Rice,Black gram,Onions,Green chillies,Coriander leaves,Sunflower oil,Coconut,Split chickpeas,Mustard seeds,Salt
Rava Upma|120|Tempered semolina with vegetables|Semolina,Onions,Green peas,Carrots,Cashews,Mustard seeds,Curry leaves,Ghee,Salt
Lemon Rice|180|Tangy tempered rice with peanuts|Rice,Lemon juice,Peanuts,Mustard seeds,Curry leaves,Turmeric,Sunflower oil,Salt""",
"Gujarati": """
Khaman Dhokla|150|Steamed gram flour cakes with tempering|Gram flour,Curd,Sugar,Lemon juice,Mustard seeds,Sesame seeds,Curry leaves,Green chillies,Sunflower oil,Salt
Khandvi|170|Rolled gram flour and buttermilk bites|Gram flour,Buttermilk,Mustard seeds,Sesame seeds,Coconut,Coriander leaves,Sunflower oil,Turmeric,Salt
Methi Thepla|160|Fenugreek flatbreads with curd|Wheat flour,Gram flour,Fenugreek leaves,Curd,Sesame seeds,Turmeric,Sunflower oil,Salt
Undhiyu|340|Winter mixed vegetable and fenugreek dumpling curry|Flat beans,Purple yam,Sweet potato,Potatoes,Brinjal,Raw banana,Fenugreek leaves,Gram flour,Coconut,Sesame seeds,Peanuts,Green chillies,Groundnut oil,Salt
Sev Tameta nu Shaak|230|Sweet-tangy tomato curry topped with sev|Tomatoes,Sev,Jaggery,Cumin seeds,Red chilli powder,Sunflower oil,Salt
Gujarati Kadhi|180|Sweetened curd and gram flour soup|Curd,Gram flour,Jaggery,Ghee,Cumin seeds,Curry leaves,Ginger,Salt
Gujarati Thali|480|Kadhi, dal, Undhiyu, roti, rice, dhokla, shrikhand and buttermilk|Curd,Gram flour,Pigeon peas,Jaggery,Peanuts,Flat beans,Purple yam,Potatoes,Brinjal,Fenugreek leaves,Coconut,Sesame seeds,Groundnut oil,Wheat flour,Ghee,Rice,Sugar,Cardamom,Saffron,Buttermilk,Mustard seeds,Curry leaves,Lemon juice,Salt""",
"Maharashtrian": """
Misal Pav|170|Spicy sprouted bean curry with farsan-style sev and pav|Moth beans,Onions,Tomatoes,Coconut,Goda masala,Sev,Pav bread,Coriander leaves,Lemon juice,Groundnut oil,Salt
Pav Bhaji|220|Buttery mashed vegetable curry with pav|Potatoes,Cauliflower,Green peas,Capsicum,Tomatoes,Onions,Butter,Pav bhaji masala,Pav bread,Lemon juice,Salt
Vada Pav|80|Potato fritter in a bun with garlic chutney|Potatoes,Gram flour,Pav bread,Garlic,Peanuts,Coconut,Mustard seeds,Green chillies,Groundnut oil,Salt
Kanda Poha|100|Flattened rice with onion and peanuts|Flattened rice,Onions,Peanuts,Mustard seeds,Curry leaves,Turmeric,Lemon juice,Groundnut oil,Salt
Sabudana Khichdi|150|Sago with potato and crushed peanuts|Sago,Potatoes,Peanuts,Cumin seeds,Green chillies,Ghee,Salt
Veg Kolhapuri|300|Fiery mixed vegetable curry|Cauliflower,Carrots,French beans,Green peas,Potatoes,Onions,Tomatoes,Coconut,Kolhapuri masala,Sunflower oil,Salt
Bharli Vangi|270|Baby brinjal stuffed with peanut-coconut masala|Brinjal,Peanuts,Coconut,Sesame seeds,Goda masala,Jaggery,Tamarind,Groundnut oil,Salt
Zunka Bhakri|190|Dry gram flour curry with jowar flatbread|Gram flour,Jowar flour,Onions,Garlic,Green chillies,Mustard seeds,Groundnut oil,Salt
Puran Poli|130|Sweet lentil-stuffed flatbread with ghee|Wheat flour,Refined wheat flour,Split chickpeas,Jaggery,Cardamom,Ghee,Salt""",
"Rice and biryani": """
Steamed Basmati Rice|140|Plain steamed basmati|Basmati rice,Salt
Jeera Rice|180|Basmati rice tempered with cumin|Basmati rice,Cumin seeds,Ghee,Salt
Veg Biryani|320|Layered vegetable dum rice with curd and saffron|Basmati rice,Carrots,French beans,Green peas,Cauliflower,Onions,Curd,Ghee,Mint leaves,Saffron,Biryani masala,Salt
Paneer Biryani|360|Dum rice with marinated paneer|Basmati rice,Paneer,Onions,Curd,Ghee,Mint leaves,Saffron,Biryani masala,Salt
Vegetable Pulao|260|Mildly spiced vegetable rice|Basmati rice,Carrots,Green peas,French beans,Cumin seeds,Garam masala,Sunflower oil,Salt
Curd Rice|180|Tempered yoghurt rice|Rice,Curd,Milk,Mustard seeds,Curry leaves,Ginger,Sunflower oil,Salt""",
"Breads": """
Tandoori Roti|35|Whole wheat clay-oven bread|Wheat flour,Salt
Butter Naan|70|Leavened bread brushed with butter|Refined wheat flour,Curd,Milk,Yeast,Butter,Sugar,Salt
Garlic Naan|85|Naan with garlic and butter|Refined wheat flour,Curd,Milk,Yeast,Garlic,Coriander leaves,Butter,Salt
Cheese Naan|120|Naan stuffed with cheese|Refined wheat flour,Curd,Milk,Yeast,Cheese,Butter,Salt
Lachha Paratha|70|Layered whole wheat bread|Wheat flour,Ghee,Salt
Phulka|25|Soft puffed roti without fat|Wheat flour,Salt
Jowar Bhakri|45|Sorghum flatbread|Jowar flour,Salt""",
"Desserts": """
Gulab Jamun|130|Fried milk dumplings in cardamom syrup|Khoya,Paneer,Refined wheat flour,Sugar,Cardamom,Ghee
Rasmalai|160|Soft paneer discs in saffron milk|Paneer,Milk,Sugar,Saffron,Cardamom,Pistachios,Almonds
Gajar Halwa|170|Slow-cooked carrot pudding|Carrots,Milk,Khoya,Sugar,Ghee,Cashews,Almonds,Cardamom
Shrikhand|140|Sweet strained yoghurt with saffron|Curd,Sugar,Saffron,Cardamom,Pistachios
Ukadiche Modak|150|Steamed rice dumplings with coconut-jaggery filling|Rice flour,Coconut,Jaggery,Cardamom,Ghee,Salt
Aamras|180|Seasonal sweet mango puree|Mango pulp,Sugar,Cardamom
Kesar Pista Kulfi|150|Dense frozen milk dessert|Milk,Condensed milk,Sugar,Saffron,Pistachios,Cardamom
Rose Ice Cream Shake|190|Rose milk blended with vanilla ice cream|Milk,Rose syrup,Vanilla ice cream,Sugar,Pistachios""",
"Beverages": """
Mango Lassi|150|Sweet mango yoghurt drink|Curd,Mango pulp,Sugar,Milk
Sweet Lassi|110|Chilled sweet yoghurt drink|Curd,Sugar,Cardamom
Masala Chaas|70|Spiced buttermilk|Buttermilk,Cumin seeds,Mint leaves,Green chillies,Chaat masala,Salt
Masala Chai|50|Spiced milk tea|Tea leaves,Milk,Ginger,Cardamom,Sugar
Filter Coffee|80|South Indian milk coffee|Coffee,Milk,Sugar
Fresh Lime Soda|90|Lime with soda, sweet or salted|Lemon juice,Soda water,Sugar,Salt
Sol Kadhi|100|Kokum and coconut milk digestive drink|Kokum,Coconut milk,Garlic,Green chillies,Coriander leaves,Salt
Rose Milk|100|Chilled rose-flavoured milk|Milk,Rose syrup""",
}

UNAVAILABLE = {"Aamras"}  # out of mango season

FIELDS = {
    "restaurants": "restaurant_id restaurant_name location cuisine price_range rating review_count avg_meal_price seating_capacity phone_number timezone description",
    "menu_items": "menu_item_id restaurant_id item_name description category price_inr dietary_classification availability_status",
    "ingredients": "ingredient_id ingredient_name",
    "menu_item_ingredients": "menu_item_id ingredient_id",
    "allergens": "allergen_id allergen_name",
    "ingredient_allergens": "ingredient_id allergen_id",
    "menu_allergen_review_status": "menu_item_id ingredient_mapping_status supplier_verification_status cross_contact_status last_reviewed safety_notes",
    "restaurant_hours": "restaurant_id day_of_week opening_time closing_time is_closed",
    "dining_tables": "table_id restaurant_id table_number seating_capacity is_active",
    "reservations": "reservation_id restaurant_id customer_name customer_phone reservation_date reservation_time party_size table_id status special_requests created_at",
}
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


def build():
    allergen_id = {n: f"A{i:03d}" for i, n in enumerate(ALLERGENS, 1)}
    allergy = {}
    for group, names in INGREDIENT_GROUPS.items():
        for n in names.split("|"):
            allergy[n] = group.split(",") if group else []
    for n in NEEDS_REVIEW:
        allergy.setdefault(n, EXTRA_REVIEW_ALLERGENS.get(n, []))

    dishes = []
    for category, block in MENU.items():
        for line in block.strip().split("\n"):
            name, price, desc, ings = line.split("|")
            dishes.append((name, category, int(price), desc, ings.split(",")))

    used = sorted({i for d in dishes for i in d[4]})
    unknown = [i for i in used if i not in allergy]
    if unknown:
        sys.exit(f"Undefined ingredients: {unknown}")
    ing_id = {n: f"I{i:03d}" for i, n in enumerate(used, 1)}

    data = {k: [] for k in FIELDS}
    data["allergens"] = [dict(allergen_id=i, allergen_name=n) for n, i in allergen_id.items()]
    data["ingredients"] = [dict(ingredient_id=i, ingredient_name=n) for n, i in ing_id.items()]
    data["ingredient_allergens"] = [
        dict(ingredient_id=ing_id[n], allergen_id=allergen_id[a]) for n in used for a in allergy[n]]

    for num, (name, category, price, desc, ings) in enumerate(dishes, 1):
        mid = f"M{num:03d}"
        review = [i for i in ings if i in NEEDS_REVIEW]
        if any("Milk" in allergy[i] for i in ings):
            diet = "contains_dairy"
        else:
            diet = "vegetarian" if review else "vegan"  # never claim vegan if unverified
        data["menu_items"].append(dict(
            menu_item_id=mid, restaurant_id=RID, item_name=name, description=desc,
            category=category, price_inr=price, dietary_classification=diet,
            availability_status="unavailable" if name in UNAVAILABLE else "available"))
        data["menu_item_ingredients"] += [
            dict(menu_item_id=mid, ingredient_id=ing_id[i]) for i in ings]
        note = ("Synthetic data. Supplier verification and kitchen cross-contact checks have NOT "
                "been completed. Allergen safety cannot be guaranteed; confirm with staff.")
        if review:
            note += " Unverified composition: " + "; ".join(
                f"{i} ({NEEDS_REVIEW[i]})" for i in review) + "."
        data["menu_allergen_review_status"].append(dict(
            menu_item_id=mid, ingredient_mapping_status="needs_review" if review else "mapped",
            supplier_verification_status="pending", cross_contact_status="unknown",
            last_reviewed=REVIEW_DATE, safety_notes=note))

    for day in DAYS:
        late = day in ("Friday", "Saturday", "Sunday")
        data["restaurant_hours"].append(dict(
            restaurant_id=RID, day_of_week=day,
            opening_time="09:00" if day in ("Saturday", "Sunday") else "11:00",
            closing_time="23:30" if late else "23:00", is_closed=0))

    for n, seats in enumerate([2] * 12 + [4] * 5 + [6] * 3, 1):
        data["dining_tables"].append(dict(
            table_id=f"T{n:03d}", restaurant_id=RID, table_number=n,
            seating_capacity=seats, is_active=1))

    bookings = [
        ("Aarav Sharma", "2026-12-12", "13:00", 2, 1, "completed", "none", "2026-12-10 18:20"),
        ("Priya Iyer", "2026-12-13", "20:00", 4, 13, "completed", "Less spicy food", "2026-12-11 09:45"),
        ("Rohan Deshmukh", "2026-12-15", "19:30", 6, 18, "completed", "Birthday celebration", "2026-12-08 14:05"),
        ("Sneha Patel", "2026-12-18", "21:00", 2, 3, "cancelled", "Window seat if possible", "2026-12-16 11:30"),
        ("Vikram Nair", "2026-12-20", "12:30", 3, 14, "completed", "none", "2026-12-19 20:10"),
        ("Ananya Kulkarni", "2026-12-24", "20:00", 4, 15, "confirmed", "Peanut allergy in party; staff to confirm ingredients", "2026-12-20 16:40"),
        ("Farhan Shaikh", "2026-12-24", "20:30", 2, 5, "confirmed", "none", "2026-12-21 10:15"),
        ("Meera Joshi", "2026-12-25", "13:30", 5, 19, "confirmed", "High chair for a toddler", "2026-12-18 12:00"),
        ("Karan Malhotra", "2026-12-27", "19:00", 2, 2, "cancelled", "none", "2026-12-15 17:25"),
        ("Divya Reddy", "2026-12-31", "21:00", 6, 20, "confirmed", "New Year's Eve dinner", "2026-12-14 13:50"),
        ("Nikhil Banerjee", "2027-01-02", "14:00", 4, 16, "confirmed", "Jain preparation requested; staff to confirm", "2026-12-21 19:05"),
        ("Ishita Gupta", "2027-01-03", "11:30", 2, 8, "confirmed", "Wheelchair accessible table", "2026-12-22 09:10"),
    ]
    for n, (who, d, t, size, table, status, req, created) in enumerate(bookings, 1):
        data["reservations"].append(dict(
            reservation_id=f"RES{n:03d}", restaurant_id=RID, customer_name=who,
            customer_phone=f"+91900000{n:04d}", reservation_date=d, reservation_time=t,
            party_size=size, table_id=f"T{table:03d}", status=status,
            special_requests=req, created_at=created))

    data["restaurants"] = [dict(
        restaurant_id=RID, restaurant_name="The Kitchen", location="Mumbai, Maharashtra, India",
        cuisine="Indian vegetarian", price_range="₹₹", rating=4.4, review_count=1286,
        avg_meal_price=500, seating_capacity=62, phone_number="+912200000000",
        timezone="Asia/Kolkata",
        description="Fictional pure-vegetarian restaurant serving North Indian, South Indian, "
                    "Gujarati and Maharashtrian food.")]
    return data


def write(data):
    for name, rows in data.items():
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS[name].split())
            w.writeheader()
            w.writerows(rows)


def validate():
    """Re-read the CSVs from disk and check them."""
    d, checks = {}, {}
    def check(group, name, errors):
        checks.setdefault(group, {})[name] = {"passed": not errors, "errors": errors}

    for name, cols in FIELDS.items():
        with open(OUT / f"{name}.csv", newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            d[name] = list(r)
            check("columns", name, [] if r.fieldnames == cols.split() else [str(r.fieldnames)])
        check("missing_values", name, [f"row {i} {k}" for i, row in enumerate(d[name], 2)
              for k, v in row.items() if v is None or not v.strip()])
        rows = [tuple(x.values()) for x in d[name]]
        check("duplicate_rows", name, ["duplicates found"] if len(rows) != len(set(rows)) else [])

    keys = {"restaurants": ["restaurant_id"], "menu_items": ["menu_item_id"],
            "ingredients": ["ingredient_id"], "allergens": ["allergen_id"],
            "dining_tables": ["table_id"], "reservations": ["reservation_id"],
            "menu_item_ingredients": ["menu_item_id", "ingredient_id"],
            "ingredient_allergens": ["ingredient_id", "allergen_id"],
            "menu_allergen_review_status": ["menu_item_id"],
            "restaurant_hours": ["restaurant_id", "day_of_week"]}
    for t, cols in keys.items():
        vals = [tuple(r[c] for c in cols) for r in d[t]]
        check("primary_keys", t, ["not unique"] if len(vals) != len(set(vals)) else [])
    for t, col in [("ingredients", "ingredient_name"), ("menu_items", "item_name"),
                   ("allergens", "allergen_name"), ("dining_tables", "table_number")]:
        vals = [r[col].strip().lower() for r in d[t]]
        check("unique_names", f"{t}.{col}", ["not unique"] if len(vals) != len(set(vals)) else [])

    fks = [("menu_items", "restaurant_id", "restaurants"),
           ("restaurant_hours", "restaurant_id", "restaurants"),
           ("dining_tables", "restaurant_id", "restaurants"),
           ("reservations", "restaurant_id", "restaurants"),
           ("reservations", "table_id", "dining_tables"),
           ("menu_item_ingredients", "menu_item_id", "menu_items"),
           ("menu_item_ingredients", "ingredient_id", "ingredients"),
           ("ingredient_allergens", "ingredient_id", "ingredients"),
           ("ingredient_allergens", "allergen_id", "allergens"),
           ("menu_allergen_review_status", "menu_item_id", "menu_items")]
    for t, col, parent in fks:
        valid = {r[keys[parent][0]] for r in d[parent]}
        check("foreign_keys", f"{t}.{col}", [r[col] for r in d[t] if r[col] not in valid])

    def expect(name, ok, msg):
        check("business_rules", name, [] if ok else [msg])
    items = d["menu_items"]
    expect("one_restaurant", [r["restaurant_id"] for r in d["restaurants"]] == [RID], "bad restaurant")
    expect("at_least_50_items", len(items) >= 50, str(len(items)))
    expect("positive_prices", all(int(r["price_inr"]) > 0 for r in items), "price <= 0")
    expect("twenty_tables", len(d["dining_tables"]) == 20, "count")
    seats = sum(int(r["seating_capacity"]) for r in d["dining_tables"])
    expect("seating_is_62", seats == 62 == int(d["restaurants"][0]["seating_capacity"]), str(seats))
    expect("seven_days", sorted(r["day_of_week"] for r in d["restaurant_hours"]) == sorted(DAYS), "days")
    expect("twelve_reservations", len(d["reservations"]) == 12, "count")

    ids = {r["menu_item_id"] for r in items}
    mapped = {r["menu_item_id"] for r in d["menu_item_ingredients"]}
    expect("every_item_has_ingredients", ids == mapped, str(ids - mapped))
    expect("one_review_row_per_item",
           sorted(r["menu_item_id"] for r in d["menu_allergen_review_status"]) == sorted(ids), "mismatch")
    used = {r["ingredient_id"] for r in d["menu_item_ingredients"]}
    expect("no_unused_ingredients", used == {r["ingredient_id"] for r in d["ingredients"]}, "unused")

    iname = {r["ingredient_id"]: r["ingredient_name"] for r in d["ingredients"]}
    aname = {r["allergen_id"]: r["allergen_name"] for r in d["allergens"]}
    known = {i: set() for i in iname}
    for r in d["ingredient_allergens"]:
        known.get(r["ingredient_id"], set()).add(aname.get(r["allergen_id"]))
    expect("required_allergens_present", set(ALLERGENS[:9]) <= set(aname.values()), "missing")

    # Independent keyword rules, cross-checking the hand-written mapping.
    rules = {"Milk": r"paneer|\bmilk\b|butter|ghee|cream|curd|cheese|khoya",
             "Peanuts": r"peanut|groundnut", "Tree nuts": r"cashew|almond|pistachio|walnut",
             "Wheat/Gluten": r"wheat|semolina|pav bread|soy sauce", "Sesame": r"sesame",
             "Soy": r"tofu|soya|soy sauce", "Mustard": r"mustard"}
    for allergen, pattern in rules.items():
        bad = [n for i, n in iname.items()
               if bool(re.search(pattern, n.lower().replace("coconut milk", ""))) != (allergen in known[i])]
        check("allergen_consistency", allergen, bad)

    review = {r["menu_item_id"]: r for r in d["menu_allergen_review_status"]}
    errs = []
    for m in items:
        ings = [r["ingredient_id"] for r in d["menu_item_ingredients"] if r["menu_item_id"] == m["menu_item_id"]]
        dairy = any("Milk" in known.get(i, set()) for i in ings)
        unsure = any(iname.get(i) in NEEDS_REVIEW for i in ings)
        row = review.get(m["menu_item_id"], {})
        if dairy != (m["dietary_classification"] == "contains_dairy"):
            errs.append(f"{m['item_name']}: dairy label")
        if unsure and (m["dietary_classification"] == "vegan" or row.get("ingredient_mapping_status") != "needs_review"):
            errs.append(f"{m['item_name']}: unverified ingredient not flagged")
        if row.get("cross_contact_status") != "unknown" or row.get("supplier_verification_status") != "pending":
            errs.append(f"{m['item_name']}: overstated verification")
    check("allergen_consistency", "labels_and_review_flags", errs)

    tables = {r["table_id"]: r for r in d["dining_tables"]}
    hours = {r["day_of_week"]: r for r in d["restaurant_hours"]}
    errs, active = [], []
    for r in d["reservations"]:
        rid = r["reservation_id"]
        try:
            start = datetime.strptime(f"{r['reservation_date']} {r['reservation_time']}", "%Y-%m-%d %H:%M")
            created = datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M")
        except ValueError:
            errs.append(f"{rid}: date/time format"); continue
        h = hours[DAYS[start.weekday()]]
        close = datetime.combine(start.date(), datetime.strptime(h["closing_time"], "%H:%M").time())
        if not (h["opening_time"] <= r["reservation_time"] and start + DURATION <= close):
            errs.append(f"{rid}: outside opening hours")
        t = tables.get(r["table_id"])
        if not t or t["is_active"] != "1" or not 1 <= int(r["party_size"]) <= int(t["seating_capacity"]):
            errs.append(f"{rid}: table or capacity")
        if not re.fullmatch(r"\+91[6-9]\d{9}", r["customer_phone"]):
            errs.append(f"{rid}: phone format")
        if created > min(start, AS_OF):
            errs.append(f"{rid}: created_at too late")
        if r["status"] not in ("confirmed", "cancelled", "completed"):
            errs.append(f"{rid}: status")
        if (r["status"] == "completed" and start + DURATION > AS_OF) or (r["status"] == "confirmed" and start <= AS_OF):
            errs.append(f"{rid}: status does not fit date")
        if r["status"] == "confirmed":
            for other_table, other_start, other in active:
                if other_table == r["table_id"] and abs(start - other_start) < DURATION:
                    errs.append(f"{rid}: overlaps {other}")
            active.append((r["table_id"], start, rid))
    check("reservations", "consistency", errs)

    passed = all(c["passed"] for g in checks.values() for c in g.values())
    report = {"validation_passed": passed, "validated_as_of": AS_OF.strftime("%Y-%m-%d %H:%M"),
              "assumed_seating_minutes": 90,
              "row_counts": {k: len(v) for k, v in d.items()},
              "total_seating_capacity": seats,
              "items_needing_ingredient_review": sum(
                  r["ingredient_mapping_status"] == "needs_review" for r in d["menu_allergen_review_status"]),
              "scope_note": "Checks internal consistency only. It does not verify real recipes, suppliers or allergen safety.",
              "checks": checks}
    (OUT / "validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    write(build())
    rep = validate()
    print(json.dumps({k: v for k, v in rep.items() if k != "checks"}, indent=2))
    for g, cs in rep["checks"].items():
        for n, c in cs.items():
            if not c["passed"]:
                print("FAIL", g, n, c["errors"][:10])
    sys.exit(0 if rep["validation_passed"] else 1)
