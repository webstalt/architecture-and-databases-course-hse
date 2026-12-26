from app.schemas.base import APIModel


class OpeningHourOut(APIModel):
    day_of_week: int
    opens_at: str
    closes_at: str


class CafeOut(APIModel):
    cafe_id: str
    name: str
    address: str
    time_zone: str
    opening_hours: list[OpeningHourOut]


class CafesOut(APIModel):
    items: list[CafeOut]
