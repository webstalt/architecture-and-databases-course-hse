from typing import Annotated

from fastapi import APIRouter, Depends
from psycopg import Connection
from psycopg.rows import dict_row

from app.cache import read_cache, write_cache
from app.db.connection import get_db
from app.schemas.cafes import CafeOut, CafesOut, OpeningHourOut


router = APIRouter(tags=["Кафе"])


@router.get("/cafes", response_model=CafesOut)
def get_cafes(db: Annotated[Connection, Depends(get_db)]) -> CafesOut:
    cached = read_cache("cafes")
    if cached is not None:
        return CafesOut.model_validate(cached)
    with db.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            "SELECT c.id, c.name, c.address, c.time_zone, "
            "h.day_of_week, h.opens_at, h.closes_at "
            "FROM cafes AS c "
            "LEFT JOIN opening_hours AS h ON h.cafe_id = c.id "
            "ORDER BY c.name, c.id, h.day_of_week, h.opens_at"
        )
        rows = cursor.fetchall()

    cafes: dict[str, CafeOut] = {}
    for row in rows:
        cafe = cafes.get(row["id"])
        if cafe is None:
            cafe = CafeOut(
                cafe_id=row["id"],
                name=row["name"],
                address=row["address"],
                time_zone=row["time_zone"],
                opening_hours=[],
            )
            cafes[row["id"]] = cafe
        if row["day_of_week"] is not None:
            cafe.opening_hours.append(
                OpeningHourOut(
                    day_of_week=row["day_of_week"],
                    opens_at=row["opens_at"].strftime("%H:%M"),
                    closes_at=row["closes_at"].strftime("%H:%M"),
                )
            )
    result = CafesOut(items=list(cafes.values()))
    write_cache("cafes", result.model_dump(mode="json", by_alias=True))
    return result

