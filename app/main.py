from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse

from app.api import cafes, cart, catalog, orders
from app.errors import APIError, api_error_handler
from app.protection import ProtectionMiddleware


app = FastAPI(title="Буше API", version="0.1.0")
app.add_middleware(ProtectionMiddleware)
app.add_exception_handler(APIError, api_error_handler)


@app.exception_handler(RequestValidationError)
async def invalid_query_handler(request: Request, error: RequestValidationError) -> JSONResponse:
    if request.method == "GET" and request.url.path.startswith("/products"):
        return JSONResponse(
            status_code=400,
            content={"code": "INVALID_QUERY", "message": "Некорректные параметры запроса"},
        )
    if request.method == "POST" and request.url.path == "/orders":
        return JSONResponse(
            status_code=422,
            content={"code": "INVALID_INPUT", "message": "Некорректные поля заказа"},
        )
    return await request_validation_exception_handler(request, error)

app.include_router(catalog.router)
app.include_router(cafes.router)
app.include_router(cart.router)
app.include_router(orders.router)


@app.get("/health", tags=["Служебное"])
def health() -> dict[str, str]:
    return {"status": "ok"}

