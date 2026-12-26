import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, Response
from psycopg import Connection
from psycopg.rows import dict_row

from app.db.connection import get_db
from app.errors import APIError
from app.schemas.orders import OrderIn, OrderOut


router = APIRouter(tags=["Заказы"])
KEY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")


def load_order(db: Connection, order_id: str) -> OrderOut:
    with db.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            "SELECT o.id, o.order_number, o.status, o.items_total, o.total, "
            "o.cafe_id, o.pickup_cafe_name, o.pickup_cafe_address, "
            "o.requested_at, o.requested_until, c.time_zone "
            "FROM orders AS o JOIN cafes AS c ON c.id = o.cafe_id WHERE o.id = %s",
            (order_id,),
        )
        order = cursor.fetchone()
        cursor.execute(
            "SELECT product_id, product_name, quantity, unit_price, line_total "
            "FROM order_items WHERE order_id = %s ORDER BY product_id",
            (order_id,),
        )
        items = cursor.fetchall()
    local_zone = ZoneInfo(order["time_zone"])
    return OrderOut(
        order_id=order["id"],
        order_number=order["order_number"],
        status=order["status"],
        items=[
            {
                "product_id": item["product_id"],
                "name": item["product_name"],
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
                "line_total": item["line_total"],
            }
            for item in items
        ],
        items_total=order["items_total"],
        total=order["total"],
        fulfillment={
            "pickup_cafe": {
                "cafe_id": order["cafe_id"],
                "name": order["pickup_cafe_name"],
                "address": order["pickup_cafe_address"],
            },
            "requested_at": order["requested_at"].astimezone(local_zone),
            "requested_until": order["requested_until"].astimezone(local_zone),
        },
    )


@router.post(
    "/orders",
    response_model=OrderOut,
    status_code=201,
    responses={
        200: {"model": OrderOut, "description": "Повтор с тем же ключом и телом"},
        400: {"description": "Отсутствует или некорректен Idempotency-Key"},
        404: {"description": "Кафе не найдено"},
        409: {"description": "Нет остатка, время недоступно или конфликт ключа"},
        422: {"description": "Некорректные данные или неизвестный товар"},
    },
)
def create_order(
    request: OrderIn,
    response: Response,
    db: Annotated[Connection, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header()] = None,
) -> OrderOut:
    if idempotency_key is None or KEY_PATTERN.fullmatch(idempotency_key) is None:
        raise APIError(400, "INVALID_IDEMPOTENCY_KEY", "Нужен Idempotency-Key длиной 8–128 символов")

    # Сериализуем разобранный запрос: порядок ключей JSON и пробелы не влияют на повтор.
    request_hash = hashlib.sha256(
        json.dumps(request.model_dump(mode="json"), sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
    with db.cursor(row_factory=dict_row) as cursor:
        # Один ключ обрабатывается последовательно даже при одновременных запросах.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (idempotency_key,))
        cursor.execute(
            "SELECT request_hash, order_id FROM idempotency_keys WHERE key = %s",
            (idempotency_key,),
        )
        previous = cursor.fetchone()
        if previous is not None:
            if previous["request_hash"] != request_hash:
                raise APIError(409, "IDEMPOTENCY_CONFLICT", "Ключ уже использован для другого заказа")
            result = load_order(db, previous["order_id"])
            db.commit()
            response.status_code = 200
            return result

        if len({item.product_id for item in request.items}) != len(request.items):
            raise APIError(422, "INVALID_INPUT", "Товар не должен повторяться в заказе")
        if not request.customer.name.strip():
            raise APIError(422, "INVALID_INPUT", "Укажите имя покупателя")

        pickup = request.fulfillment
        start, end = pickup.requested_at, pickup.requested_until
        if start.tzinfo is None or end.tzinfo is None or start.utcoffset() is None or end.utcoffset() is None:
            raise APIError(422, "INVALID_INPUT", "Укажите время с часовым поясом")
        seconds = (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds()
        if seconds <= 0 or seconds > 3600 or start <= datetime.now(timezone.utc):
            raise APIError(422, "INVALID_INPUT", "Укажите будущий интервал длительностью до часа")

        cursor.execute("SELECT id, name, address, time_zone FROM cafes WHERE id = %s", (pickup.cafe_id,))
        cafe = cursor.fetchone()
        if cafe is None:
            raise APIError(404, "CAFE_NOT_FOUND", "Кафе не найдено")
        local_zone = ZoneInfo(cafe["time_zone"])
        local_start = start.astimezone(local_zone)
        local_end = end.astimezone(local_zone)
        if local_start.date() != local_end.date():
            raise APIError(409, "TIME_UNAVAILABLE", "Интервал должен быть в пределах одного рабочего дня")
        cursor.execute(
            "SELECT opens_at, closes_at FROM opening_hours "
            "WHERE cafe_id = %s AND day_of_week = %s",
            (pickup.cafe_id, local_start.isoweekday()),
        )
        hours = cursor.fetchall()
        if not any(
            hour["opens_at"] <= local_start.time().replace(tzinfo=None)
            and local_end.time().replace(tzinfo=None) <= hour["closes_at"]
            for hour in hours
        ):
            raise APIError(409, "TIME_UNAVAILABLE", "Кафе закрыто в выбранный интервал")

        product_ids = sorted(item.product_id for item in request.items)
        cursor.execute(
            "SELECT id, name, price FROM products WHERE id = ANY(%s)",
            (product_ids,),
        )
        products = {row["id"]: row for row in cursor.fetchall()}
        if len(products) != len(product_ids):
            raise APIError(422, "UNKNOWN_PRODUCT", "Один из товаров не найден")

        quantities = {item.product_id: item.quantity for item in request.items}
        for product_id in product_ids:
            cursor.execute(
                "UPDATE stock SET quantity = quantity - %s "
                "WHERE cafe_id = %s AND product_id = %s AND quantity >= %s "
                "RETURNING quantity",
                (quantities[product_id], pickup.cafe_id, product_id, quantities[product_id]),
            )
            if cursor.fetchone() is None:
                raise APIError(409, "INSUFFICIENT_STOCK", "Недостаточно товара в выбранном кафе")

        items_total = sum(products[pid]["price"] * quantities[pid] for pid in product_ids)
        order_id = f"ord-{uuid4().hex}"
        order_number = f"B-{uuid4().hex[:12].upper()}"
        cursor.execute(
            "INSERT INTO orders (id, order_number, customer_name, customer_phone, cafe_id, "
            "pickup_cafe_name, pickup_cafe_address, requested_at, requested_until, items_total, total) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                order_id, order_number, request.customer.name.strip(), request.customer.phone,
                cafe["id"], cafe["name"], cafe["address"], start, end, items_total, items_total,
            ),
        )
        for product_id in product_ids:
            product = products[product_id]
            quantity = quantities[product_id]
            cursor.execute(
                "INSERT INTO order_items "
                "(order_id, product_id, product_name, quantity, unit_price, line_total) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (order_id, product_id, product["name"], quantity, product["price"], product["price"] * quantity),
            )
        cursor.execute(
            "INSERT INTO idempotency_keys (key, request_hash, order_id) VALUES (%s, %s, %s)",
            (idempotency_key, request_hash, order_id),
        )

    result = load_order(db, order_id)
    db.commit()
    return result
