import os
from dataclasses import dataclass
from functools import lru_cache

DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


@dataclass(frozen=True)
class Settings:
    """Runtime settings with local development defaults."""

    app_title: str
    app_version: str
    log_level: str
    cors_allowed_origins: tuple[str, ...]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Read supported settings from the process environment."""
    origins_value = os.getenv("CORS_ALLOWED_ORIGINS")
    if origins_value is None:
        origins = DEFAULT_CORS_ORIGINS
    else:
        origins = tuple(
            origin.strip()
            for origin in origins_value.split(",")
            if origin.strip()
        )

    return Settings(
        app_title=os.getenv("APP_TITLE", "Document RAG API"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        cors_allowed_origins=origins,
    )
