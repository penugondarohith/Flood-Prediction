import json
from pathlib import Path

from flask import Blueprint, jsonify

api_blueprint = Blueprint("api", __name__, url_prefix="/api")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INVENTORY_JSON = PROJECT_ROOT / "data" / "metadata" / "dataset_inventory.json"


def load_dataset_inventory():
    if not INVENTORY_JSON.exists():
        return []
    try:
        with INVENTORY_JSON.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (json.JSONDecodeError, OSError):
        return []
    return payload if isinstance(payload, list) else payload.get("datasets", [])


def safe_dataset_summary(records):
    statuses = [str(record.get("download_status", "")).upper() for record in records]
    return {
        "identified": sum(status in {
            "IDENTIFIED", "ACCESS_REQUIRED", "DOWNLOAD_PENDING", "DOWNLOADED",
            "VERIFIED", "FAILED", "NOT_AVAILABLE",
        } for status in statuses),
        "downloaded": sum(status in {"DOWNLOADED", "VERIFIED"} for status in statuses),
        "verified": sum(status == "VERIFIED" for status in statuses),
        "requiring_authentication": sum(record.get("authentication_required") is True for record in records),
        "requiring_manual_download": sum(record.get("manual_download_required") is True for record in records),
        "failed": sum(status == "FAILED" for status in statuses),
    }


@api_blueprint.get("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "flask-backend",
        "phase": 5,
    })


@api_blueprint.get("/project-info")
def project_info():
    return jsonify({
        "projectName": "Environmental Flood Detection & Geospatial Prediction System",
        "coverage": "Entire India",
        "objectives": [
            "Historical flood detection using satellite observations",
            "Future flood probability prediction using machine learning",
            "Geospatial flood susceptibility mapping",
        ],
        "technologyStack": {
            "frontend": ["React.js", "Vite", "Tailwind CSS", "React Router", "Recharts", "React Leaflet"],
            "backend": ["Python", "Flask", "Flask-CORS"],
            "machineLearning": ["Scikit-learn"],
            "geospatial": ["GeoPandas", "Rasterio", "Shapely"],
            "database": ["SQLite (monitoring)", "PostgreSQL", "PostGIS (planned)"],
        },
        "phase": "Seven-page flood intelligence dashboard",
    })


@api_blueprint.get("/datasets/summary")
def dataset_summary():
    records = load_dataset_inventory()
    return jsonify({
        **safe_dataset_summary(records),
        "count": len(records),
        "note": "Inventory status does not imply a dataset is downloaded or verified.",
    })
