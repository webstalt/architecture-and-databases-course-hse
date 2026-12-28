import requests
import json

BASE_URL = "http://localhost:8000"
product_id = "seed-eclair-06"
cafe_id = "seed-cafe-01"
# 1. Проверяем наличие товара
response = requests.get(
    f"{BASE_URL}/products/{product_id}",
    params={"cafeId": cafe_id}
)
print("Проверка товара:", response.status_code)
product = response.json()
print(json.dumps(product, ensure_ascii=False, indent=2))

# 2. Формируем заказ
order_data = {
    "items": [
        {
            "productId": product_id,
            "quantity": 1
        }
    ],
    "customer": {
        "name": "Анна",
        "phone": "+79990000000"
    },
    "fulfillment": {
        "type": "pickup",
        "cafeId": cafe_id,
        "requestedAt": "2027-01-15T15:00:00+03:00",
        "requestedUntil": "2027-01-15T16:00:00+03:00"
    }
}

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Idempotency-Key": "order-demo-2027-002"
}
# 3. Пытаемся оформить заказ
response = requests.post(
    f"{BASE_URL}/orders",
    json=order_data,
    headers=headers
)
print("\nПопытка оформления заказа:", response.status_code)
print(json.dumps(
    response.json(),
    ensure_ascii=False,
    indent=2
))
