# REST API «Буше»

> Статус документа: проектная спецификация. Для первой версии приложения реализуется только сценарий самовывоза. Разделы доставки и интеграции с Яндекс Доставкой сохранены для будущих этапов.

## Общие правила HTTP и форматы

1. Формат запросов и ответов: JSON в UTF-8. В POST-запросах клиент указывает Content-Type: application/json. JSON-ответы имеют Content-Type: application/json.  
   Клиент указывает Accept: application/json.  
2. Все методы доступны без авторизации  
3. ID передаются строками. Суммы передаются целыми числами в копейках. Например, 32000 означает 320 рублей.  
4. Дата передаётся строкой YYYY-MM-DD  
5. Часы работы кафе указаны в местном времени кафе
6. Ошибки методов каталога и кафе возвращаются в JSON-формате `{"code": "КОД_ОШИБКИ", "message": "Описание"}`.

### Ограничения локального API

Лимиты за одну минуту для одного IP: 120 запросов чтения, 30 изменений корзины (`POST`, `PUT`, `DELETE /cart-sessions`), 20 запросов `POST /orders`. `GET /health` не ограничен. При превышении API возвращает `429 RATE_LIMITED` и заголовок `Retry-After` с числом секунд до следующей попытки. Тело `POST`, `PUT`, `PATCH` больше 65536 байт возвращает `413 BODY_TOO_LARGE`. Медленная отправка тела прерывается через 10 секунд ожидания следующей части (`408 REQUEST_TIMEOUT`). Если Redis недоступен, ограничитель возвращает `503 REDIS_UNAVAILABLE`.

   ## Методы

### GET /categories

Возвращает категории для навигации по каталогу.  
Ожидаемый ответ: **`200 OK`**.   
Поле items содержит массив категорий

#### Пример ответа:

```
{
  "items": [
    {"categoryId": "cat-1", "name": "Выпечка"}
  ]
}
```

### GET /products

Возвращает каталог продукции. Возможно применение фильтров в query-параметрах. 

| Query-параметр | Тип | Значение |
| ----- | ----- | ----- |
| categoryId | string | Необязательный ID категории |
| q | string | Необязательная строка поиска по названию |
| cafeId | string | Необязательный ID кафе, для которого нужен остаток |
| minPrice, maxPrice | integer | Необязательные границы цены включительно. Значения от нуля, минимум не больше максимума |
| inStock | boolean | true оставляет только товары в наличии, false допускает товары, которых нет в наличии. Для фильтра потребуется cafeId |
| page | integer | Номер страницы от 1, по умолчанию 1 |
| pageSize | integer | Размер страницы от 1 до 100, по умолчанию 20 |

#### Пример:

```
GET /products?categoryId=cat-1&q=круассан&cafeId=cafe-7&page=1
```

#### Поля ответа:

| Поле | Тип | Описание |
| ----- | ----- | ----- |
| `productId`, `categoryId`, `name` | string | ID товара, ID категории и название |
| `imageUrl` | string или `null` | URL фотографии или `null`, если фотографии нет |
| `price` | integer | Цена одной единицы в копейках |
| `currency` | string | `RUB` |
| `availability` | object или `null` | Остаток выбранного кафе. Без `cafeId` возвращается `null` |
| `availability.cafeId` | string | ID кафе, по которому посчитан остаток |
| `availability.availableQuantity` | integer | Текущий остаток товара в выбранном кафе. В первой версии подтверждённый заказ сразу уменьшает его; отдельного механизма резервов нет. |
| `availability.isAvailable` | boolean | `true`, если `availableQuantity > 0` |

#### Пример ответа:

```json
{
  "items": [
    {
      "productId": "seed-eclair-01",
      "categoryId": "cat-seed-eclairs",
      "name": "Эклер Ореховое пралине",
      "imageUrl": "https://bushe.ru/...",
      "price": 32000,
      "currency": "RUB",
      "availability": {
        "cafeId": "seed-cafe-01",
        "availableQuantity": 5,
        "isAvailable": true
      }
    }
  ],
  "page": 1,
  "pageSize": 20,
  "totalItems": 1
}
```

#### Ошибки:

400 INVALID\_QUERY для некорректных фильтров.  
404 CATEGORY\_NOT\_FOUND и 404 CAFE\_NOT\_FOUND для неизвестного ID в соответствующем фильтре.

### GET /products/{productId}

#### Пример запроса:

```
GET /products/p-101?cafeId=cafe-7
```

Ожидаемый ответ: **`200 OK`**.

#### Поля ответа: 

Помимо полей ниже, ответ включает общие поля товара из `GET /products`: `productId`, `categoryId`, `name`, `imageUrl`, `price`, `currency` и `availability`.

| Поле | Тип | Описание |
| ----- | ----- | ----- |
| `description` | string | Описание товара |
| `ingredients` | string | Состав в виде текста для карточки |
| `nutritionPer100g` | object или `null` | Пищевая ценность на 100 г. `null`, если данные отсутствуют |
| `nutritionPer100g.energyKcal` | number | Энергетическая ценность в ккал |
| `nutritionPer100g.proteinG`, `fatG`, `carbsG` | number | Белки, жиры и углеводы в граммах |

#### Ошибки 

404 PRODUCT\_NOT\_FOUND для неизвестного товара и 404 CAFE\_NOT\_FOUND для неизвестного кафе.

### GET /cafes

Список кафе, в которых доступен самовывоз

Ожидаемый ответ: **`200 OK`**.
Ответ имеет вид `{"items": [...]}`.

#### Поля ответа

| Поле | Тип | Описание |
| ----- | ----- | ----- |
| `cafeId`, `name`, `address` | string | ID, название и адрес для отображения |
| `timeZone` | string | Часовой пояс кафе, например `Europe/Moscow` |
| `openingHours` | array | Массив рабочих интервалов обычной недели |
| `openingHours[].dayOfWeek` | integer | День недели от `1` (понедельник) до `7` (воскресенье) |
| `openingHours[].opensAt`, `closesAt` | string | Начало и конец работы в формате `HH:mm` |

### Корзина в Redis

Корзина хранит выбранное кафе и позиции заказа без регистрации пользователя. Это черновик: наличие, цены и часы работы проверяются заново при `POST /orders` по данным PostgreSQL. ID сессии следует хранить у клиента; любой, кто знает его, может открыть или изменить корзину. Сессия живёт 24 часа после создания или последнего изменения. Чтение не продлевает срок.

| Метод | Назначение | Ответ |
| --- | --- | --- |
| `POST /cart-sessions` | Создать пустую корзину | `201`, `sessionId`, `cafeId: null`, `items: []`, `expiresInSeconds: 86400` |
| `GET /cart-sessions/{sessionId}` | Получить корзину | `200` или `404 CART_NOT_FOUND` |
| `PUT /cart-sessions/{sessionId}` | Заменить содержимое и продлить срок | `200` или `404 CART_NOT_FOUND` |
| `DELETE /cart-sessions/{sessionId}` | Удалить корзину | `204` или `404 CART_NOT_FOUND` |

Тело `PUT`:

```json
{
  "cafeId": "seed-cafe-01",
  "items": [{"productId": "seed-eclair-01", "quantity": 2}]
}
```

В корзине может быть до 100 разных товаров, количество каждого — от 1. Повтор одного товара даёт `422 INVALID_INPUT`. Если Redis недоступен, методы корзины возвращают `503 REDIS_UNAVAILABLE`. Корзина сама не создаёт заказ: клиент передаёт её позиции и контакты отдельно в `POST /orders`.

### POST /orders

Создаёт заказ с самовывозом. Обязателен заголовок `Idempotency-Key` (8–128 символов: латинские буквы, цифры, `.`, `_`, `:`, `-`; первый символ — буква или цифра), чтобы повтор запроса не создал второй заказ.

#### Поля запроса

| Поле запроса | Тип | Обязательность и правила |
| ----- | ----- | ----- |
| `items` | array | Обязательно. Хотя бы одна позиция, каждый товар встречается один раз |
| `items[].productId` | string | Обязательно. ID товара из каталога |
| `items[].quantity` | integer | Обязательно. Количество от `1` |
| `customer` | object | Обязательно |
| `customer.name` | string | Обязательно. Имя покупателя |
| `customer.phone` | string | Обязательно. `+7` и 10 цифр |
| `fulfillment` | object | Обязательно. Параметры получения |
| `fulfillment.type` | string | Обязательно. Только `pickup` |
| `fulfillment.cafeId` | string | Обязательно. ID кафе самовывоза |
| `fulfillment.requestedAt` | string | Обязательно. Начало интервала с датой и часовым поясом, например `2027-01-15T15:00:00+03:00` |
| `fulfillment.requestedUntil` | string | Обязательно. Конец интервала, например `2027-01-15T16:00:00+03:00` |

Интервал должен начинаться в будущем, быть длиннее нуля, не превышать 60 минут и целиком входить в один рабочий интервал выбранного кафе. Время сравнивается в часовом поясе кафе.

#### Пример запроса

```json
{
  "items": [{"productId": "seed-eclair-01", "quantity": 2}],
  "customer": {"name": "Анна", "phone": "+79990000000"},
  "fulfillment": {
    "type": "pickup",
    "cafeId": "seed-cafe-01",
    "requestedAt": "2027-01-15T15:00:00+03:00",
    "requestedUntil": "2027-01-15T16:00:00+03:00"
  }
}
```

Ответ: **`201 Created`** при первом успешном создании заказа.  
**`200 OK`** с тем же `orderId` и актуальным статусом возвращается при повторе успешной попытки с тем же ключом и телом запроса

#### Поля ответа

| Поле ответа | Тип | Описание |
| ----- | ----- | ----- |
| `orderId`, `orderNumber` | string | Внутренний ID и номер для показа покупателю |
| `status` | string | `confirmed` — заказ подтверждён. Отмена заказа через API пока не реализована |
| `items` | array | Позиции заказа |
| `items[].productId`, `items[].name` | string | ID и название товара на момент оформления |
| `items[].quantity`, `items[].unitPrice`, `items[].lineTotal` | integer | Количество, цена за единицу и сумма позиции на момент оформления |
| `currency` | string | `RUB` |
| `itemsTotal`, `deliveryFee`, `total` | integer | Сумма товаров, стоимость доставки и общий итог. Для самовывоза `deliveryFee` равна `0` |
| `fulfillment.type` | string | `pickup` |
| `fulfillment.requestedAt`, `requestedUntil` | string | Начало и конец интервала самовывоза с местным смещением часового пояса кафе |
| `fulfillment.pickupCafe` | object | Содержит строковые `cafeId`, `name` и `address` |

#### Пример ответа

```json
{
  "orderId": "ord-345",
  "orderNumber": "B-0345",
  "status": "confirmed",
  "items": [
    {
      "productId": "seed-eclair-01",
      "name": "Эклер Ореховое пралине",
      "quantity": 2,
      "unitPrice": 32000,
      "lineTotal": 64000
    }
  ],
  "currency": "RUB",
  "itemsTotal": 64000,
  "deliveryFee": 0,
  "total": 64000,
  "fulfillment": {
    "type": "pickup",
    "pickupCafe": {"cafeId": "seed-cafe-01", "name": "Учебное кафе №1", "address": "Санкт-Петербург, ул. Примерная, 7"},
    "requestedAt": "2027-01-15T15:00:00+03:00",
    "requestedUntil": "2027-01-15T16:00:00+03:00"
  }
}
```

#### Ошибки

| HTTP-статус | Код ошибки | Когда возвращается |
| ----- | ----- | ----- |
| `400` | `INVALID_IDEMPOTENCY_KEY` | Заголовок отсутствует или ключ имеет неверный формат |
| `404` | `CAFE_NOT_FOUND` | Указано неизвестное кафе самовывоза |
| `409` | `INSUFFICIENT_STOCK` | Количество в заказе превышает доступный остаток |
| `409` | `TIME_UNAVAILABLE` | Выбранное время недоступно. Покупатель может выбрать другое время |
| `409` | `IDEMPOTENCY_CONFLICT` | Ключ повторно использован с другим телом |
| `422` | `INVALID_INPUT`, `UNKNOWN_PRODUCT` | Некорректные поля или неизвестный товар |

### POST /b2b/cargo/integration/v2/claims/create

Создание заявки в яндекс.доставке

```
POST /b2b/cargo/integration/v2/claims/create?request_id=<UUID>
Host: b2b.taxi.yandex.net
Authorization: Bearer <OAuth-токен>
Content-Type: application/json
```

`request_id` генерирует сервер Буше и сохраняет UUID перед первой отправкой заявки. После таймаута или ошибки `5xx` повтор отправляется с тем же `request_id`, чтобы избежать второй заявки. `Authorization` содержит токен Яндекс Доставки, который используется на сервере.

#### Пример запроса

| Поле JSON | Тип | Что передаёт сервер «Буше» |
| ----- | ----- | ----- |
| `route_points` | array | Две точки. type `source` для кафе, type `destination` \- адрес покупателя. |
| `route_points[].point_id`, `route_points[].visit_order` | integer | ID заявки и порядок посещения (`1` для кафе и `2` для получателя) |
| `route_points[].type` | string | `source` или `destination`. |
| `route_points[].address.fullname` | string | Город, улица и дом одной строкой. Номер квартиры можно передать отдельной строкой в `address.sflat`. |
| `route_points[].contact` | object | Имя и телефон контактного лица. Для точки отправления указывается рабочий `email` кафе. |
| `items` | array | Товары из сохранённого заказа. Спецификация предусматривает минимум одну позицию. |
| `items[].title`, `items[].quantity` | string, integer | Название товара и количество. |
| `items[].cost_value`, `items[].cost_currency` | string | Цена единицы товара и валюта. Преобразовать `32000` копеек из заказа в `"320.00"` и `"RUB"` |
| `items[].pickup_point`, `items[].dropoff_point` | integer | Ссылки на `point_id` кафе и получателя. |
| `client_requirements.taxi_class` | string | Тариф из настроек интеграции, например `express`. |
| `due` | string, date-time | Если заказ оформлен не на ближайшее время. Время прибытия курьера в кафе, которое сервер определяет с учётом `requestedAt` и ограничений тарифа. |

#### Ответ

При `200 OK` Яндекс создал заявку. Сервер сохраняет в заказе `id` заявки и её `status`. 

#### Фрагмент ответа

```json
{
  "id": "4e9866bca43b4b1f8394100c876516f2",
  "status": "new"
}
```

#### Ошибки

| Результат | Действие сервера «Буше» |
| ----- | ----- |
| `400 Bad Request` | Сохраняет код ошибки и проверяет данные заявки. |
| `403 Forbidden` | Фиксирует ошибку доступа к API Яндекс Доставки. |
| `429 Too Many Requests` | Снижает частоту обращений к API. |
| Таймаут или `5xx` | Повторяет создание той же заявки с сохранённым `request_id`. |

Коды и форматы ответов и ошибок описаны в [Спецификации ответов](https://yandex.ru/support/delivery-profile/ru/api/express/openapi/IntegrationV2ClaimsCreate#responses).

