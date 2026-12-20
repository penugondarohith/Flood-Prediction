import csv
import json
from pathlib import Path

from flask import Blueprint, jsonify

api_blueprint = Blueprint("api", __name__, url_prefix="/api")


SYSTEM_MODULES = {
    "projectFoundation": "implemented",
    "backendApi": "implemented",
    "frontendDashboard": "implemented",
    "historicalFloodDetection": "pending",
    "futureFloodPrediction": "pending",
    "openMeteoEnvironment": "implemented",
    "persistentEnvironmentalMonitoring": "implemented",
    "monitoringAlerting": "implemented",
    "scheduledMonitoring": "implemented (disabled by default)",
    "trainingPreparation": "implemented",
    "geospatialRiskMapping": "pending",
    "datasetIngestion": "implemented",
    "machineLearningTraining": "pending",
    "postgisIntegration": "pending",
    "productionDeployment": "pending",
}


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INVENTORY_JSON = PROJECT_ROOT / "data" / "metadata" / "dataset_inventory.json"


def load_dataset_inventory():
    if not INVENTORY_JSON.exists():
        return []
    try:
        with INVENTORY_JSON.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload if isinstance(payload, list) else payload.get("datasets", [])
    except (json.JSONDecodeError, OSError):
        return []


def safe_dataset_summary(records):
    statuses = [str(record.get("download_status", "")).upper() for record in records]
    return {
        "identified": sum(status in {"IDENTIFIED", "ACCESS_REQUIRED", "DOWNLOAD_PENDING", "DOWNLOADED", "VERIFIED", "FAILED", "NOT_AVAILABLE"} for status in statuses),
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
            "database": ["SQLite (Phase 5 monitoring)", "PostgreSQL", "PostGIS (planned)"],
        },
        "phase": "Phase 5 - Persistent Environmental Monitoring",
    })


@api_blueprint.get("/datasets")
def datasets():
    records = load_dataset_inventory()
    return jsonify({
        "coverage": "Entire India",
        "count": len(records),
        "datasets": records,
        "note": "Records reflect source identification only; no record is VERIFIED unless a file was checked.",
    })


@api_blueprint.get("/datasets/status")
def dataset_status():
    records = load_dataset_inventory()
    return jsonify({
        "count": len(records),
        "datasets": [
            {
                "dataset_id": record.get("dataset_id"),
                "dataset_name": record.get("dataset_name"),
                "category": record.get("category"),
                "download_status": record.get("download_status"),
                "verification_status": record.get("verification_status", "NOT_VERIFIED"),
            }
            for record in records
        ],
    })


@api_blueprint.get("/datasets/summary")
def dataset_summary():
    records = load_dataset_inventory()
    return jsonify(safe_dataset_summary(records))


@api_blueprint.get("/datasets/<dataset_id>")
def dataset_detail(dataset_id):
    record = next(
        (item for item in load_dataset_inventory() if item.get("dataset_id") == dataset_id),
        None,
    )
    if record is None:
        return jsonify({
            "error": "Dataset Not Found",
            "message": f"No inventory record exists for dataset_id '{dataset_id}'.",
            "status": 404,
        }), 404
    return jsonify(record)


@api_blueprint.get("/system-status")
def system_status():
    return jsonify({
        "phase": 5,
        "phaseName": "Persistent Environmental Monitoring",
        "modules": SYSTEM_MODULES,
    })
