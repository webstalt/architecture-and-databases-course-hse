from pydantic import Field

from app.schemas.base import APIModel


class CartItem(APIModel):
    product_id: str = Field(min_length=1)
    quantity: int = Field(ge=1)


class CartUpdate(APIModel):
    cafe_id: str | None = None
    items: list[CartItem] = Field(max_length=100)


class CartOut(CartUpdate):
    session_id: str
    expires_in_seconds: int
