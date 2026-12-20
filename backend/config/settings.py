import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BaseConfig:
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "5000"))
    DEBUG: bool = False
    CORS_ALLOWED_ORIGINS: str = os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    MONITORING_DATABASE_PATH: str = os.getenv(
        "MONITORING_DATABASE_PATH",
        str(Path(__file__).resolve().parents[2] / "data" / "monitoring.sqlite3"),
    )
    HISTORICAL_FLOOD_GEOJSON_PATH: str = os.getenv(
        "HISTORICAL_FLOOD_GEOJSON_PATH",
        str(
            Path(__file__).resolve().parents[2]
            / "data"
            / "processed"
            / "historical_flood_coordinates.geojson"
        ),
    )
    FLOOD_RISK_FEATURE_GRID_GEOJSON_PATH: str = os.getenv(
        "FLOOD_RISK_FEATURE_GRID_GEOJSON_PATH",
        str(
            Path(__file__).resolve().parents[2]
            / "data"
            / "processed"
            / "current_flood_feature_grid.geojson"
        ),
    )
    MONITORING_ENABLE_SCHEDULER: bool = os.getenv(
        "MONITORING_ENABLE_SCHEDULER", "false"
    ).strip().lower() == "true"
    MONITORING_COLLECTION_INTERVAL_SECONDS: int = max(
        60, int(os.getenv("MONITORING_COLLECTION_INTERVAL_SECONDS", "900"))
    )
    MONITORING_MAX_OBSERVATION_AGE_MINUTES: int = max(
        1, int(os.getenv("MONITORING_MAX_OBSERVATION_AGE_MINUTES", "120"))
    )
    MONITORING_API_TOKEN: str = os.getenv("MONITORING_API_TOKEN", "")
    MONITORING_HEAVY_RAINFALL_ALERT_MM_PER_HOUR: str = os.getenv(
        "MONITORING_HEAVY_RAINFALL_ALERT_MM_PER_HOUR", ""
    )
    MONITORING_PRECIPITATION_INCREASE_ALERT_MM: str = os.getenv(
        "MONITORING_PRECIPITATION_INCREASE_ALERT_MM", ""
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
