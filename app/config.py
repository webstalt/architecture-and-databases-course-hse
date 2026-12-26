from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    read_requests_per_minute: int = 120
    cart_writes_per_minute: int = 30
    order_requests_per_minute: int = 20
    max_request_body_bytes: int = 64 * 1024

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()

