from collections.abc import Iterator

import psycopg
from psycopg import Connection

from app.config import get_settings


def get_db() -> Iterator[Connection]:
    """Одна транзакция на HTTP-запрос; при ошибке изменения откатываются."""
    with psycopg.connect(get_settings().database_url) as connection:
        yield connection
