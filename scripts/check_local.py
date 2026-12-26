"""Проверка локального API и PostgreSQL без изменения учебных товаров и остатков.

Сначала запустите API, затем из корня проекта: python -m scripts.check_local
"""

import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from urllib.error import HTTPError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
from uuid import uuid4
from zoneinfo import ZoneInfo

import psycopg

from app.config import get_settings
from app.cache import clear_catalog_cache, redis_client


BASE_URL = os.getenv("BUSHE_TEST_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
PRODUCT_MAIN = "seed-eclair-01"
PRODUCT_LAST = "seed-eclair-02"


def call(method: str, path: str, body: dict | None = None, key: str | None = None):
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if key is not None:
        headers["Idempotency-Key"] = key
    request = Request(
        BASE_URL + quote(path, safe="/?=&%"),
        data=json.dumps(body, ensure_ascii=False).encode() if body is not None else None,
        headers=headers,
        method=method,
    )
    try:
        response = urlopen(request, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        payload = response.read()
        content_type = response.headers.get("Content-Type", "")
        result = json.loads(payload) if "application/json" in content_type else payload.decode()
        return response.status, result


def expect(method: str, path: str, status: int, code: str | None = None, **kwargs):
    actual, payload = call(method, path, **kwargs)
    assert actual == status, f"{method} {path}: ожидался {status}, получен {actual}: {payload}"
    if code is not None:
        assert payload.get("code") == code, f"{method} {path}: {payload}"
    return payload


def order_body(cafe_id: str, product_id: str, quantity: int, start: str, end: str) -> dict:
    return {
        "items": [{"productId": product_id, "quantity": quantity}],
        "customer": {"name": "Проверка API", "phone": "+79990000000"},
        "fulfillment": {
            "type": "pickup",
            "cafeId": cafe_id,
            "requestedAt": start,
            "requestedUntil": end,
        },
    }


def cleanup(cafe_id: str) -> None:
    with psycopg.connect(get_settings().database_url) as db:
        with db.cursor() as cursor:
            cursor.execute(
                "DELETE FROM idempotency_keys WHERE order_id IN "
                "(SELECT id FROM orders WHERE cafe_id = %s)", (cafe_id,)
            )
            cursor.execute(
                "DELETE FROM order_items WHERE order_id IN "
                "(SELECT id FROM orders WHERE cafe_id = %s)", (cafe_id,)
            )
            cursor.execute("DELETE FROM orders WHERE cafe_id = %s", (cafe_id,))
            cursor.execute("DELETE FROM stock WHERE cafe_id = %s", (cafe_id,))
            cursor.execute("DELETE FROM opening_hours WHERE cafe_id = %s", (cafe_id,))
            cursor.execute("DELETE FROM cafes WHERE id = %s", (cafe_id,))


def main() -> None:
    if urlparse(BASE_URL).hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Проверка допускает только локальный API")
    if urlparse(get_settings().database_url).hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Проверка допускает только локальную базу")

    run_id = uuid4().hex[:12]
    client = redis_client()
    rate_keys = list(client.scan_iter(match="rate:*:127.0.0.1"))
    if rate_keys:
        client.delete(*rate_keys)
    cafe_id = f"test-cafe-{run_id}"
    zone = ZoneInfo("Europe/Moscow")
    pickup_day = datetime.now(zone).date() + timedelta(days=1)
    start = datetime(pickup_day.year, pickup_day.month, pickup_day.day, 15, tzinfo=zone).isoformat()
    end = datetime(pickup_day.year, pickup_day.month, pickup_day.day, 16, tzinfo=zone).isoformat()
    closed_start = datetime(pickup_day.year, pickup_day.month, pickup_day.day, 22, tzinfo=zone).isoformat()
    closed_end = datetime(pickup_day.year, pickup_day.month, pickup_day.day, 23, tzinfo=zone).isoformat()

    try:
        clear_catalog_cache()
        with psycopg.connect(get_settings().database_url) as db:
            with db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO cafes (id, name, address, time_zone) VALUES (%s, %s, %s, %s)",
                    (cafe_id, "Временное кафе проверки", "Тестовый адрес", "Europe/Moscow"),
                )
                for day in range(1, 8):
                    cursor.execute(
                        "INSERT INTO opening_hours (cafe_id, day_of_week, opens_at, closes_at) "
                        "VALUES (%s, %s, %s, %s)",
                        (cafe_id, day, "09:00", "21:00"),
                    )
                for product_id, quantity in ((PRODUCT_MAIN, 2), (PRODUCT_LAST, 1)):
                    cursor.execute(
                        "INSERT INTO stock (cafe_id, product_id, quantity) VALUES (%s, %s, %s)",
                        (cafe_id, product_id, quantity),
                    )

        expect("GET", "/health", 200)
        status, docs = call("GET", "/docs")
        assert status == 200 and "swagger-ui" in docs.lower()
        spec = expect("GET", "/openapi.json", 200)
        assert "post" in spec["paths"]["/orders"]
        print("OK: /docs и схема Swagger доступны")

        cart = expect("POST", "/cart-sessions", 201)
        session_id = cart["sessionId"]
        assert cart["items"] == [] and cart["expiresInSeconds"] == 86400
        updated_cart = expect(
            "PUT", f"/cart-sessions/{session_id}", 200,
            body={"cafeId": cafe_id, "items": [{"productId": PRODUCT_MAIN, "quantity": 2}]},
        )
        assert updated_cart["items"][0]["quantity"] == 2
        loaded_cart = expect("GET", f"/cart-sessions/{session_id}", 200)
        assert loaded_cart["cafeId"] == cafe_id and loaded_cart["items"] == updated_cart["items"]
        expect("DELETE", f"/cart-sessions/{session_id}", 204)
        expect("GET", f"/cart-sessions/{session_id}", 404, "CART_NOT_FOUND")
        print("OK: корзина в Redis создаётся, обновляется, читается и удаляется")

        categories = expect("GET", "/categories", 200)
        assert any(item["categoryId"] == "cat-seed-eclairs" for item in categories["items"])
        all_products = expect("GET", "/products?page=1&pageSize=2", 200)
        assert len(all_products["items"]) == 2 and all_products["totalItems"] >= 20
        eclairs = expect("GET", "/products?categoryId=cat-seed-eclairs", 200)
        assert eclairs["items"] and all(item["categoryId"] == "cat-seed-eclairs" for item in eclairs["items"])
        search = expect("GET", "/products?q=Ореховое", 200)
        assert any(item["productId"] == PRODUCT_MAIN for item in search["items"])
        available = expect("GET", f"/products?cafeId={cafe_id}&inStock=true", 200)
        assert {item["productId"] for item in available["items"]} == {PRODUCT_MAIN, PRODUCT_LAST}
        detail = expect("GET", f"/products/{PRODUCT_MAIN}?cafeId={cafe_id}", 200)
        assert detail["availability"]["availableQuantity"] == 2
        cafes = expect("GET", "/cafes", 200)
        assert any(cafe["cafeId"] == cafe_id for cafe in cafes["items"])
        assert redis_client().ttl("catalog:cafes") > 0
        assert redis_client().ttl("catalog:categories") > 0
        expect("GET", "/products/unknown-product", 404, "PRODUCT_NOT_FOUND")
        expect("GET", "/products?categoryId=unknown-category", 404, "CATEGORY_NOT_FOUND")
        expect("GET", "/products?cafeId=unknown-cafe", 404, "CAFE_NOT_FOUND")
        expect("GET", "/products?page=0", 400, "INVALID_QUERY")
        print("OK: каталог, фильтры, кафе, пагинация и ошибки 400/404")

        body = order_body(cafe_id, PRODUCT_MAIN, 1, start, end)
        key = f"test-create-{run_id}"
        created = expect("POST", "/orders", 201, body=body, key=key)
        assert created["status"] == "confirmed" and created["fulfillment"]["requestedUntil"][:16] == end[:16]
        repeated = expect("POST", "/orders", 200, body=body, key=key)
        assert repeated["orderId"] == created["orderId"]
        expect("POST", "/orders", 409, "IDEMPOTENCY_CONFLICT",
               body=order_body(cafe_id, PRODUCT_MAIN, 2, start, end), key=key)
        expect("POST", "/orders", 409, "INSUFFICIENT_STOCK",
               body=order_body(cafe_id, PRODUCT_MAIN, 2, start, end), key=f"test-short-{run_id}")
        expect("POST", "/orders", 409, "TIME_UNAVAILABLE",
               body=order_body(cafe_id, PRODUCT_MAIN, 1, closed_start, closed_end), key=f"test-time-{run_id}")
        expect("POST", "/orders", 422, "UNKNOWN_PRODUCT",
               body=order_body(cafe_id, "unknown-product", 1, start, end), key=f"test-unknown-{run_id}")
        expect("POST", "/orders", 404, "CAFE_NOT_FOUND",
               body=order_body("unknown-cafe", PRODUCT_MAIN, 1, start, end), key=f"test-cafe-{run_id}")
        expect("POST", "/orders", 400, "INVALID_IDEMPOTENCY_KEY", body=body)
        print("OK: заказ 201, повтор 200, остаток/время/ключ 409, неизвестные ID")

        # Первый товар успевает обновиться, второй отклоняется: транзакция должна вернуть первый остаток.
        partial = order_body(cafe_id, PRODUCT_MAIN, 1, start, end)
        partial["items"].append({"productId": PRODUCT_LAST, "quantity": 2})
        expect("POST", "/orders", 409, "INSUFFICIENT_STOCK", body=partial, key=f"test-rollback-{run_id}")
        detail = expect("GET", f"/products/{PRODUCT_MAIN}?cafeId={cafe_id}", 200)
        assert detail["availability"]["availableQuantity"] == 1, "Остаток не откатился"

        race_body = order_body(cafe_id, PRODUCT_LAST, 1, start, end)
        barrier = threading.Barrier(3)

        def race(number: int):
            barrier.wait()
            return call("POST", "/orders", race_body, f"test-race-{run_id}-{number}")

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(race, number) for number in (1, 2)]
            barrier.wait()
            results = [future.result() for future in futures]
        assert sorted(status for status, _ in results) == [201, 409], results
        assert next(payload for status, payload in results if status == 409)["code"] == "INSUFFICIENT_STOCK"
        with psycopg.connect(get_settings().database_url) as db:
            with db.cursor() as cursor:
                cursor.execute("SELECT product_id, quantity FROM stock WHERE cafe_id = %s", (cafe_id,))
                assert dict(cursor.fetchall()) == {PRODUCT_MAIN: 1, PRODUCT_LAST: 0}
                cursor.execute("SELECT count(*) FROM orders WHERE cafe_id = %s", (cafe_id,))
                assert cursor.fetchone()[0] == 2
        print("OK: откат транзакции; одновременные заказы дали 201 и 409, создан один заказ на последний товар")
    finally:
        cleanup(cafe_id)
        clear_catalog_cache()
        rate_keys = list(client.scan_iter(match="rate:*:127.0.0.1"))
        if rate_keys:
            client.delete(*rate_keys)
        print("Временные записи удалены")


if __name__ == "__main__":
    main()
