from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models  # noqa: F401
from app.api.routes import accesses, alerts, demo, health, stats
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    if settings.auto_create_schema:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description=(
        "Protótipo acadêmico para registrar acessos RFID, aplicar regras determinísticas "
        "e detectar anomalias com modelos não supervisionados."
    ),
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(demo.router, prefix=settings.api_prefix)
app.include_router(accesses.router, prefix=settings.api_prefix)
app.include_router(alerts.router, prefix=settings.api_prefix)
app.include_router(stats.router, prefix=settings.api_prefix)
