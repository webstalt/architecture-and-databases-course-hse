# Буше API

Python API для каталога и заказов с самовывозом. Работают `GET /health`, `GET /categories`, `GET /products`, `GET /products/{productId}`, `GET /cafes` и `POST /orders`. Таблицы PostgreSQL описаны обычным SQL в `db/schema.sql`.

Текущий статус и следующие шаги: [PLAN.md](PLAN.md).

## Первоначальная настройка

Нужны Python 3.11+ и Docker с Compose.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
cp .env.example .env
docker compose up -d --wait db
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U bushe -d bushe < db/schema.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U bushe -d bushe < db/seed.sql
```

Этот блок выполняется один раз после скачивания проекта. `schema.sql` создаёт таблицы, а `seed.sql` добавляет пробные данные; при обычном запуске повторять их не нужно. Если таблицы уже созданы, для загрузки данных достаточно выполнить только команду с `seed.sql`.

Если база создана по старой версии `schema.sql`, один раз добавьте колонку конца интервала:

```bash
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U bushe -d bushe < db/upgrade_pickup_window.sql
```

## Последующие запуски

Из папки проекта:

```bash
docker compose up -d --wait db
source .venv/bin/activate
python -m uvicorn app.main:app --reload
```

Команда `uvicorn` занимает терминал, пока API работает. Для остановки API нажмите `Ctrl+C`. Базу можно остановить командой `docker compose stop db`; данные при этом сохраняются в Docker-томе.

Проверка: <http://127.0.0.1:8000/health>. Документация API: <http://127.0.0.1:8000/docs>.

Примеры запросов к каталогу после запуска сервера:

```text
http://127.0.0.1:8000/categories
http://127.0.0.1:8000/products?categoryId=cat-seed-eclairs
http://127.0.0.1:8000/products?cafeId=seed-cafe-01&inStock=true
http://127.0.0.1:8000/products/seed-eclair-01?cafeId=seed-cafe-01
http://127.0.0.1:8000/cafes
```

Для заказа откройте `/docs` → `POST /orders` → **Try it out**. Укажите `Idempotency-Key` (например, `pickup-001`) и тело запроса из [спецификации](docs/api/rest-api.md), выбрав будущий интервал самовывоза в пределах часа.

## Проверка API

Когда API запущен, в другом терминале из папки проекта выполните:

```bash
source .venv/bin/activate
python -m scripts.check_local
```

Скрипт проверяет `/docs`, каталог, ошибки и заказы, включая два одновременных заказа на последний товар. Он создаёт временное кафе с собственными остатками и удаляет тестовые записи после проверки; данные учебных кафе не меняются. Нужны запущенные API и локальная PostgreSQL.

`DATABASE_URL` задаёт подключение к PostgreSQL. Значения из `.env.example` предназначены только для локального Docker Compose. Для размещённой базы задайте её адрес в переменной окружения сервера. Файл `.env` не добавляйте в Git.

Подробнее о создании таблиц: [структура базы данных](docs/database.md).

Документация проекта собрана в [docs/README.md](docs/README.md). В первой версии реализуется только самовывоз; доставка и интеграция с Яндексом не входят в её объём.
