"""После ручного изменения каталога/кафе в SQL: python -m scripts.clear_cache."""

from app.cache import clear_catalog_cache


if __name__ == "__main__":
    print(f"Удалено записей кэша: {clear_catalog_cache()}")
