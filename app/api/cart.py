import json
from uuid import UUID, uuid4

import redis
from fastapi import APIRouter, Response

from app.cache import CART_TTL_SECONDS, redis_client
from app.errors import APIError
from app.schemas.cart import CartOut, CartUpdate


router = APIRouter(tags=["Корзина"])


def _key(session_id: str) -> str:
    try:
        return "cart:" + str(UUID(session_id))
    except ValueError:
        raise APIError(404, "CART_NOT_FOUND", "Корзина не найдена") from None


def _client() -> redis.Redis:
    return redis_client()


def _check_items(cart: CartUpdate) -> None:
    if len({item.product_id for item in cart.items}) != len(cart.items):
        raise APIError(422, "INVALID_INPUT", "Товар не должен повторяться в корзине")


@router.post("/cart-sessions", response_model=CartOut, status_code=201)
def create_cart() -> CartOut:
    session_id = str(uuid4())
    data = CartUpdate(items=[])
    try:
        _client().set(_key(session_id), data.model_dump_json(by_alias=True), ex=CART_TTL_SECONDS)
    except redis.RedisError:
        raise APIError(503, "REDIS_UNAVAILABLE", "Хранилище корзин недоступно") from None
    return CartOut(session_id=session_id, expires_in_seconds=CART_TTL_SECONDS, **data.model_dump())


@router.get("/cart-sessions/{session_id}", response_model=CartOut)
def get_cart(session_id: str) -> CartOut:
    key = _key(session_id)
    try:
        value = _client().get(key)
        ttl = _client().ttl(key)
    except redis.RedisError:
        raise APIError(503, "REDIS_UNAVAILABLE", "Хранилище корзин недоступно") from None
    if value is None:
        raise APIError(404, "CART_NOT_FOUND", "Корзина не найдена")
    return CartOut(session_id=session_id, expires_in_seconds=max(ttl, 0), **json.loads(value))


@router.put("/cart-sessions/{session_id}", response_model=CartOut)
def update_cart(session_id: str, cart: CartUpdate) -> CartOut:
    _check_items(cart)
    key = _key(session_id)
    try:
        updated = _client().set(key, cart.model_dump_json(by_alias=True), ex=CART_TTL_SECONDS, xx=True)
    except redis.RedisError:
        raise APIError(503, "REDIS_UNAVAILABLE", "Хранилище корзин недоступно") from None
    if not updated:
        raise APIError(404, "CART_NOT_FOUND", "Корзина не найдена")
    return CartOut(session_id=session_id, expires_in_seconds=CART_TTL_SECONDS, **cart.model_dump())


@router.delete("/cart-sessions/{session_id}", status_code=204)
def delete_cart(session_id: str) -> Response:
    try:
        deleted = _client().delete(_key(session_id))
    except redis.RedisError:
        raise APIError(503, "REDIS_UNAVAILABLE", "Хранилище корзин недоступно") from None
    if not deleted:
        raise APIError(404, "CART_NOT_FOUND", "Корзина не найдена")
    return Response(status_code=204)
