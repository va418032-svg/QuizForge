from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db.base import Base
from app.db.migrate import ensure_runtime_schema
from app.db.session import engine
from app import models  # noqa: F401
from app.api import router
from app.factory_api import router as factory_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_runtime_schema(engine)
    yield


app = FastAPI(
    title="QuizForge API",
    version="0.4.0",
    description=(
        "Adaptive quiz platform with an editorial factory. "
        "Popularity comes from Wikimedia Pageviews; demo mode is explicit."
    ),
    lifespan=lifespan,
)
app.include_router(router)
app.include_router(factory_router)


def _validation_message(error: dict[str, Any]) -> str:
    kind = error.get("type")
    context = error.get("ctx") or {}
    translations = {
        "missing": "обязательное поле не заполнено",
        "string_too_short": "строка короче допустимой длины",
        "string_too_long": "строка длиннее допустимой длины",
        "int_parsing": "ожидалось целое число",
        "float_parsing": "ожидалось число",
        "bool_parsing": "ожидалось логическое значение",
        "greater_than_equal": "значение меньше допустимого",
        "less_than_equal": "значение больше допустимого",
        "value_error": "некорректное значение",
    }
    message = translations.get(str(kind))
    if message and context.get("ge") is not None:
        message += f" (минимум {context['ge']})"
    if message and context.get("le") is not None:
        message += f" (максимум {context['le']})"
    if message:
        return message
    return str(error.get("msg") or "некорректное значение")


@app.exception_handler(RequestValidationError)
async def request_validation_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    problems = []
    for error in exc.errors():
        location = ".".join(
            str(part) for part in error.get("loc", []) if part != "body"
        )
        problems.append(
            f"{location or 'запрос'}: {_validation_message(error)}"
        )
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "message": "Проверьте параметры запроса.",
                "problems": problems,
            }
        },
    )


@app.get("/", tags=["System"])
def root():
    return {"name": "QuizForge API", "status": "running", "version": "0.4.0"}


@app.get("/health", tags=["System"])
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
