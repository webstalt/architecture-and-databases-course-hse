from datetime import datetime
from typing import Literal

from pydantic import Field

from app.schemas.base import APIModel


class OrderItemIn(APIModel):
    product_id: str = Field(min_length=1)
    quantity: int = Field(ge=1)


class CustomerIn(APIModel):
    name: str = Field(min_length=1, max_length=200)
    phone: str = Field(pattern=r"^\+7\d{10}$")


class PickupIn(APIModel):
    type: Literal["pickup"]
    cafe_id: str = Field(min_length=1)
    requested_at: datetime
    requested_until: datetime


class OrderIn(APIModel):
    items: list[OrderItemIn] = Field(min_length=1)
    customer: CustomerIn
    fulfillment: PickupIn


class OrderItemOut(APIModel):
    product_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int


class PickupCafeOut(APIModel):
    cafe_id: str
    name: str
    address: str


class PickupOut(APIModel):
    type: Literal["pickup"] = "pickup"
    pickup_cafe: PickupCafeOut
    requested_at: datetime
    requested_until: datetime


class OrderOut(APIModel):
    order_id: str
    order_number: str
    status: str
    items: list[OrderItemOut]
    currency: Literal["RUB"] = "RUB"
    items_total: int
    delivery_fee: Literal[0] = 0
    total: int
    fulfillment: PickupOut
