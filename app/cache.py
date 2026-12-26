import json
from functools import lru_cache

import redis

from app.config import get_settings


CACHE_TTL_SECONDS = 60
CART_TTL_SECONDS = 24 * 60 * 60


@lru_cache
def redis_client() -> redis.Redis:
    return redis.Redis.from_url(get_settings().redis_url, decode_responses=True, socket_timeout=2)


def read_cache(key: str) -> dict | None:
    try:
        value = redis_client().get("catalog:" + key)
    except redis.RedisError:
        return None  # Каталог доступен из PostgreSQL, даже если Redis остановлен.
    return json.loads(value) if value is not None else None


def write_cache(key: str, value: dict) -> None:
    try:
        redis_client().setex("catalog:" + key, CACHE_TTL_SECONDS, json.dumps(value, ensure_ascii=False))
    except redis.RedisError:
        pass


def clear_catalog_cache() -> int:
    """Вызывать после изменения каталога или кафе через SQL/API."""
    client = redis_client()
    keys = list(client.scan_iter(match="catalog:*"))
    return client.delete(*keys) if keys else 0
