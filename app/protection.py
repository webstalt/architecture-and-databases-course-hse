import asyncio
import json
from functools import lru_cache

import redis.asyncio as redis_async
from redis.exceptions import RedisError

from app.config import get_settings


WINDOW_SECONDS = 60
INCREMENT_WITH_EXPIRY = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {count, redis.call('TTL', KEYS[1])}
"""


@lru_cache
def limiter_client() -> redis_async.Redis:
    return redis_async.Redis.from_url(get_settings().redis_url, socket_timeout=2)


async def _reply(send, status: int, code: str, message: str, retry_after: int | None = None) -> None:
    body = json.dumps({"code": code, "message": message}, ensure_ascii=False).encode()
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    if retry_after is not None:
        headers.append((b"retry-after", str(retry_after).encode()))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


class ProtectionMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method, path = scope["method"], scope["path"]
        settings = get_settings()
        if path != "/health":
            if method == "POST" and path == "/orders":
                group, limit = "orders", settings.order_requests_per_minute
            elif method in {"POST", "PUT", "DELETE"} and path.startswith("/cart-sessions"):
                group, limit = "cart-write", settings.cart_writes_per_minute
            else:
                group, limit = "read", settings.read_requests_per_minute
            # Используем адрес TCP-клиента. Заголовки X-Forwarded-For без доверенного прокси игнорируем.
            client_ip = scope["client"][0] if scope.get("client") else "unknown"
            key = f"rate:{group}:{client_ip}"
            try:
                count, ttl = await limiter_client().eval(INCREMENT_WITH_EXPIRY, 1, key, WINDOW_SECONDS)
            except RedisError:
                await _reply(send, 503, "REDIS_UNAVAILABLE", "Ограничитель запросов недоступен")
                return
            if count > limit:
                await _reply(send, 429, "RATE_LIMITED", "Слишком много запросов", max(int(ttl), 1))
                return

        if method not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return

        max_bytes = settings.max_request_body_bytes
        headers = dict(scope["headers"])
        content_length = headers.get(b"content-length")
        if content_length is not None:
            try:
                size = int(content_length)
            except ValueError:
                await _reply(send, 400, "INVALID_CONTENT_LENGTH", "Некорректный Content-Length")
                return
            if size > max_bytes:
                await _reply(send, 413, "BODY_TOO_LARGE", "Тело запроса слишком большое")
                return

        chunks = []
        size = 0
        while True:
            try:
                message = await asyncio.wait_for(receive(), timeout=10)
            except TimeoutError:
                await _reply(send, 408, "REQUEST_TIMEOUT", "Слишком долгая отправка запроса")
                return
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > max_bytes:
                await _reply(send, 413, "BODY_TOO_LARGE", "Тело запроса слишком большое")
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break

        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
