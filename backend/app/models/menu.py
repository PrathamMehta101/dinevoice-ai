from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class MenuItem(Base):
    __tablename__ = "menu_items"

    menu_item_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("restaurants.restaurant_id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    price_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    dietary_classification: Mapped[str] = mapped_column(String(80), nullable=False)
    availability_status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)

    restaurant: Mapped["Restaurant"] = relationship(back_populates="menu_items")
    ingredient_links: Mapped[list["MenuItemIngredient"]] = relationship(
        back_populates="menu_item", cascade="all, delete-orphan"
    )
    allergen_review_status: Mapped["MenuAllergenReviewStatus | None"] = relationship(
        back_populates="menu_item", uselist=False, cascade="all, delete-orphan"
    )


class Ingredient(Base):
    __tablename__ = "ingredients"

    ingredient_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    ingredient_name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True, index=True)

    menu_item_links: Mapped[list["MenuItemIngredient"]] = relationship(
        back_populates="ingredient", cascade="all, delete-orphan"
    )
    allergen_links: Mapped[list["IngredientAllergen"]] = relationship(
        back_populates="ingredient", cascade="all, delete-orphan"
    )


class MenuItemIngredient(Base):
    __tablename__ = "menu_item_ingredients"

    menu_item_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("menu_items.menu_item_id", ondelete="CASCADE"), primary_key=True
    )
    ingredient_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("ingredients.ingredient_id", ondelete="CASCADE"), primary_key=True
    )

    menu_item: Mapped["MenuItem"] = relationship(back_populates="ingredient_links")
    ingredient: Mapped["Ingredient"] = relationship(back_populates="menu_item_links")


class Allergen(Base):
    __tablename__ = "allergens"

    allergen_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    allergen_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)

    ingredient_links: Mapped[list["IngredientAllergen"]] = relationship(
        back_populates="allergen", cascade="all, delete-orphan"
    )


class IngredientAllergen(Base):
    __tablename__ = "ingredient_allergens"

    ingredient_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("ingredients.ingredient_id", ondelete="CASCADE"), primary_key=True
    )
    allergen_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("allergens.allergen_id", ondelete="CASCADE"), primary_key=True
    )

    ingredient: Mapped["Ingredient"] = relationship(back_populates="allergen_links")
    allergen: Mapped["Allergen"] = relationship(back_populates="ingredient_links")


class MenuAllergenReviewStatus(Base):
    __tablename__ = "menu_allergen_review_status"

    menu_item_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("menu_items.menu_item_id", ondelete="CASCADE"), primary_key=True
    )
    ingredient_mapping_status: Mapped[str] = mapped_column(String(50), nullable=False)
    supplier_verification_status: Mapped[str] = mapped_column(String(50), nullable=False)
    cross_contact_status: Mapped[str] = mapped_column(String(50), nullable=False)
    last_reviewed: Mapped[date] = mapped_column(Date, nullable=False)
    safety_notes: Mapped[str] = mapped_column(Text, nullable=False)

    menu_item: Mapped["MenuItem"] = relationship(back_populates="allergen_review_status")
