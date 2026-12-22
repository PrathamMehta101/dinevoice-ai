from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class MenuItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    menu_item_id: str
    item_name: str
    description: str
    category: str
    price_inr: Decimal
    dietary_classification: str
    availability_status: str


class MenuItemDetailOut(BaseModel):
    menu_item_id: str
    item_name: str
    description: str
    category: str
    price_inr: float
    dietary_classification: str
    availability_status: str
    ingredients: list[str]


class AllergenReportOut(BaseModel):
    menu_item_id: str
    item_name: str
    ingredients: list[str]
    known_allergens: list[str]
    ingredient_mapping_status: str
    supplier_verification_status: str
    cross_contact_status: str
    safety_verified: bool = False
    safety_notes: str
