from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "sim", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    api_prefix: str
    database_url: str
    auto_create_schema: bool
    model_dir: Path
    repetition_window_seconds: int


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "Sistema RFID - TCC2"),
        app_env=os.getenv("APP_ENV", "development"),
        api_prefix=os.getenv("API_PREFIX", "/api/v1"),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://tcc_rfid_user:tcc_rfid_local@127.0.0.1:55432/tcc_rfid",
        ),
        auto_create_schema=_as_bool(os.getenv("AUTO_CREATE_SCHEMA"), False),
        model_dir=Path(os.getenv("MODEL_DIR", "artifacts/models")),
        repetition_window_seconds=int(os.getenv("REPETITION_WINDOW_SECONDS", "60")),
    )
