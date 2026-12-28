import requests
import json
BASE_URL = "http://localhost:8000"
# Данные заказа
order_data = {
    "items": [
        {
            "productId": "seed-eclair-01",
            "quantity": 2
        }
    ],
    "customer": {
        "name": "Анна",
        "phone": "+79990000000"
    },
    "fulfillment": {
        "type": "pickup",
        "cafeId": "seed-cafe-01",
        "requestedAt": "2027-01-15T15:00:00+03:00",
        "requestedUntil": "2027-01-15T16:00:00+03:00"
    }
}

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Idempotency-Key": "order-demo-2027-001"
}

# 1. Первый запрос — создание заказа
response = requests.post(
    f"{BASE_URL}/orders",
    json=order_data,
    headers=headers
)

print("Первый запрос:", response.status_code)

result = response.json()
print("Ответ:")
print(json.dumps(result, ensure_ascii=False, indent=2))

# Сохраняем ID созданного заказа
order_id = result.get("orderId")

# 2. Повторяем запрос с тем же ключом
response_repeat = requests.post(
    f"{BASE_URL}/orders",
    json=order_data,
    headers=headers
)

print("\nПовторный запрос:", response_repeat.status_code)
repeat_result = response_repeat.json()
print("Ответ:")
print(json.dumps(repeat_result, ensure_ascii=False, indent=2))
# Проверяем идемпотентность
print("\nОдин и тот же заказ:",
      order_id == repeat_result.get("orderId"))
