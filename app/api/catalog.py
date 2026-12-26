import hashlib
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from psycopg import Connection
from psycopg.rows import dict_row

from app.cache import read_cache, write_cache
from app.db.connection import get_db
from app.errors import APIError
from app.schemas.catalog import (
    AvailabilityOut,
    CategoriesOut,
    CategoryOut,
    NutritionOut,
    ProductDetailOut,
    ProductOut,
    ProductsOut,
)


router = APIRouter(tags=["Каталог"])


def _ensure_single_value(request: Request, name: str) -> None:
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise APIError(400, "INVALID_QUERY", f"Параметр {name} указан несколько раз")


def _availability(row: dict[str, Any], cafe_id: str | None) -> AvailabilityOut | None:
    if cafe_id is None:
        return None
    quantity = row["available_quantity"]
    return AvailabilityOut(cafe_id=cafe_id, available_quantity=quantity, is_available=quantity > 0)


def _product(row: dict[str, Any], cafe_id: str | None) -> ProductOut:
    return ProductOut(
        product_id=row["id"],
        category_id=row["category_id"],
        name=row["name"],
        image_url=row["image_url"],
        price=row["price"],
        availability=_availability(row, cafe_id),
    )


@router.get("/categories", response_model=CategoriesOut)
def get_categories(db: Annotated[Connection, Depends(get_db)]) -> CategoriesOut:
    cached = read_cache("categories")
    if cached is not None:
        return CategoriesOut.model_validate(cached)
    with db.cursor(row_factory=dict_row) as cursor:
        cursor.execute("SELECT id, name FROM categories ORDER BY name, id")
        rows = cursor.fetchall()
    result = CategoriesOut(items=[CategoryOut(category_id=row["id"], name=row["name"]) for row in rows])
    write_cache("categories", result.model_dump(mode="json", by_alias=True))
    return result


@router.get("/products", response_model=ProductsOut)
def get_products(
    request: Request,
    db: Annotated[Connection, Depends(get_db)],
    category_id: Annotated[str | None, Query(alias="categoryId")] = None,
    q: str | None = None,
    cafe_id: Annotated[str | None, Query(alias="cafeId")] = None,
    min_price: Annotated[int, Query(alias="minPrice", ge=0)] = 0,
    max_price: Annotated[int | None, Query(alias="maxPrice", ge=0)] = None,
    in_stock: Annotated[bool | None, Query(alias="inStock")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> ProductsOut:
    allowed = {"categoryId", "q", "cafeId", "minPrice", "maxPrice", "inStock", "page", "pageSize"}
    unknown = set(request.query_params) - allowed
    if unknown:
        raise APIError(400, "INVALID_QUERY", f"Неизвестный параметр: {sorted(unknown)[0]}")
    for name in allowed:
        _ensure_single_value(request, name)

    if max_price is not None and min_price > max_price:
        raise APIError(400, "INVALID_QUERY", "minPrice не может быть больше maxPrice")
    if in_stock is not None and cafe_id is None:
        raise APIError(400, "INVALID_QUERY", "Для inStock требуется cafeId")

    # Остаток зависит от заказов, поэтому запросы с cafeId всегда читают PostgreSQL.
    cache_key = None
    if cafe_id is None:
        fingerprint = json.dumps([category_id, q, min_price, max_price, page, page_size], ensure_ascii=False)
        cache_key = "products:" + hashlib.sha256(fingerprint.encode()).hexdigest()
        cached = read_cache(cache_key)
        if cached is not None:
            return ProductsOut.model_validate(cached)

    params: dict[str, Any] = {"cafe_id": cafe_id, "limit": page_size, "offset": (page - 1) * page_size}
    where = ["p.price >= %(min_price)s"]
    params["min_price"] = min_price
    if category_id is not None:
        where.append("p.category_id = %(category_id)s")
        params["category_id"] = category_id
    if q:
        where.append("POSITION(LOWER(%(query)s) IN LOWER(p.name)) > 0")
        params["query"] = q
    if max_price is not None:
        where.append("p.price <= %(max_price)s")
        params["max_price"] = max_price
    if in_stock:
        where.append("COALESCE(s.quantity, 0) > 0")

    from_sql = "FROM products AS p LEFT JOIN stock AS s ON s.product_id = p.id AND s.cafe_id = %(cafe_id)s"
    where_sql = " WHERE " + " AND ".join(where)
    with db.cursor(row_factory=dict_row) as cursor:
        if category_id is not None:
            cursor.execute("SELECT 1 FROM categories WHERE id = %s", (category_id,))
            if cursor.fetchone() is None:
                raise APIError(404, "CATEGORY_NOT_FOUND", "Категория не найдена")
        if cafe_id is not None:
            cursor.execute("SELECT 1 FROM cafes WHERE id = %s", (cafe_id,))
            if cursor.fetchone() is None:
                raise APIError(404, "CAFE_NOT_FOUND", "Кафе не найдено")

        cursor.execute("SELECT COUNT(*) AS total " + from_sql + where_sql, params)
        total = cursor.fetchone()["total"]
        cursor.execute(
            "SELECT p.id, p.category_id, p.name, p.image_url, p.price, "
            "COALESCE(s.quantity, 0) AS available_quantity "
            + from_sql + where_sql + " ORDER BY p.name, p.id LIMIT %(limit)s OFFSET %(offset)s",
            params,
        )
        rows = cursor.fetchall()

    result = ProductsOut(items=[_product(row, cafe_id) for row in rows], page=page, page_size=page_size, total_items=total)
    if cache_key is not None:
        write_cache(cache_key, result.model_dump(mode="json", by_alias=True))
    return result


@router.get("/products/{productId}", response_model=ProductDetailOut)
def get_product(
    productId: str,
    request: Request,
    db: Annotated[Connection, Depends(get_db)],
    cafe_id: Annotated[str | None, Query(alias="cafeId")] = None,
) -> ProductDetailOut:
    unknown = set(request.query_params) - {"cafeId"}
    if unknown:
        raise APIError(400, "INVALID_QUERY", f"Неизвестный параметр: {sorted(unknown)[0]}")
    _ensure_single_value(request, "cafeId")

    if cafe_id is None:
        cached = read_cache("product:" + productId)
        if cached is not None:
            return ProductDetailOut.model_validate(cached)

    with db.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            "SELECT p.id, p.category_id, p.name, p.image_url, p.price, "
            "p.description, p.ingredients, p.energy_kcal, p.protein_g, p.fat_g, p.carbs_g, "
            "COALESCE(s.quantity, 0) AS available_quantity "
            "FROM products AS p "
            "LEFT JOIN stock AS s ON s.product_id = p.id AND s.cafe_id = %s "
            "WHERE p.id = %s",
            (cafe_id, productId),
        )
        row = cursor.fetchone()
        if row is None:
            raise APIError(404, "PRODUCT_NOT_FOUND", "Товар не найден")
        if cafe_id is not None:
            cursor.execute("SELECT 1 FROM cafes WHERE id = %s", (cafe_id,))
            if cursor.fetchone() is None:
                raise APIError(404, "CAFE_NOT_FOUND", "Кафе не найдено")

    nutrition_fields = ("energy_kcal", "protein_g", "fat_g", "carbs_g")
    nutrition = NutritionOut(**{field: row[field] for field in nutrition_fields}) if all(row[field] is not None for field in nutrition_fields) else None
    product = _product(row, cafe_id)
    result = ProductDetailOut(
        **product.model_dump(),
        description=row["description"],
        ingredients=row["ingredients"],
        nutrition_per_100g=nutrition,
    )
    if cafe_id is None:
        write_cache("product:" + productId, result.model_dump(mode="json", by_alias=True))
    return result

