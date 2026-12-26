from typing import Literal

from pydantic import Field

from app.schemas.base import APIModel


class CategoryOut(APIModel):
    category_id: str
    name: str


class CategoriesOut(APIModel):
    items: list[CategoryOut]


class AvailabilityOut(APIModel):
    cafe_id: str
    available_quantity: int
    is_available: bool


class ProductOut(APIModel):
    product_id: str
    category_id: str
    name: str
    image_url: str | None
    price: int
    currency: Literal["RUB"] = "RUB"
    availability: AvailabilityOut | None = None


class ProductsOut(APIModel):
    items: list[ProductOut]
    page: int
    page_size: int
    total_items: int


class NutritionOut(APIModel):
    energy_kcal: float
    protein_g: float
    fat_g: float
    carbs_g: float


class ProductDetailOut(ProductOut):
    description: str
    ingredients: str
    nutrition_per_100g: NutritionOut | None = Field(default=None, alias="nutritionPer100g")
