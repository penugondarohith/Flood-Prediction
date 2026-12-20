import os
from dataclasses import dataclass


@dataclass(frozen=True)
class BaseConfig:
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "5000"))
    DEBUG: bool = False
    CORS_ALLOWED_ORIGINS: str = os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )


@dataclass(frozen=True)
class DevelopmentConfig(BaseConfig):
    DEBUG: bool = True


@dataclass(frozen=True)
class ProductionConfig(BaseConfig):
    DEBUG: bool = False


def get_config(config_name=None):
    name = (config_name or os.getenv("FLASK_ENV") or "development").lower()
    return ProductionConfig if name in {"production", "prod"} else DevelopmentConfig
