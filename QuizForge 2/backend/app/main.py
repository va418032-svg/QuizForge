from fastapi import FastAPI
from sqlalchemy import text

from app.db.session import engine
from app.db.base import Base
from app import models  # noqa: F401
from app.api import router
from app.factory_api import router as factory_router

app = FastAPI(
    title="QuizForge API",
    version="0.2.0",
    description="Adaptive quiz platform API. Demo data can be loaded via POST /api/demo/seed.",
)
app.include_router(router)
app.include_router(factory_router)

@app.on_event("startup")
def create_tables_for_development():
    Base.metadata.create_all(bind=engine)

@app.get("/", tags=["System"])
def root():
    return {"name": "QuizForge API", "status": "running", "version": "0.2.0"}

@app.get("/health", tags=["System"])
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
