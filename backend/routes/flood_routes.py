import logging
import pandas as pd
from flask import Blueprint, jsonify, request

try:
    from ..services.dashboard_data import (
        get_dashboard_overview,
        get_historical_events,
        get_model_status,
        REQUIRED_FEATURES,
    )
except ImportError:
    from services.dashboard_data import (
        get_dashboard_overview,
        get_historical_events,
        get_model_status,
        REQUIRED_FEATURES,
    )

logger = logging.getLogger(__name__)
flood_blueprint = Blueprint("flood", __name__, url_prefix="/api")


@flood_blueprint.get("/dashboard/overview")
def dashboard_overview():
    return jsonify(get_dashboard_overview())


@flood_blueprint.get("/flood/historical")
def historical_floods():
    for key in ("start_date", "end_date"):
        value = request.args.get(key)
        if value:
            try:
                pd.Timestamp(value)
            except (TypeError, ValueError):
                return jsonify({"error": f"{key} must be a valid ISO date.", "status": 400}), 400
    events = get_historical_events(
        request.args.get("start_date"),
        request.args.get("end_date"),
        request.args.get("state"),
    )
    return jsonify({
        "available": bool(events),
        "count": len(events),
        "events": events,
        "source_file": "data/processed/flood_events.csv",
        "note": None if events else "No verified historical flood records match this query.",
    })


@flood_blueprint.get("/flood/locations")
def flood_locations():
    events = get_historical_events(
        request.args.get("start_date"),
        request.args.get("end_date"),
        request.args.get("state"),
    )
    return jsonify({
        "available": bool(events),
        "locations": events,
        "count": len(events),
        "note": None if events else "No verified event locations are available.",
    })


@flood_blueprint.get("/flood/model-status")
def flood_model_status():
    return jsonify({
        "current_flood": get_model_status("current_flood"),
        "future_flood": get_model_status("future_flood"),
    })


@flood_blueprint.get("/environmental-data")
def environmental_data():
    try:
        from .environment_routes import coordinate_from_query_or_json
        from ..services.data_collection.open_meteo_collector import collect_current_forecast
    except ImportError:
        from routes.environment_routes import coordinate_from_query_or_json
        from services.data_collection.open_meteo_collector import collect_current_forecast

    latitude, longitude, error = coordinate_from_query_or_json()
    if error:
        return jsonify({"error": error[0], "status": error[1]}), error[1]
    result = collect_current_forecast(latitude, longitude)
    if not result["ok"]:
        return jsonify({
            "status": "UNAVAILABLE",
            "data": None,
            "source": result["source"],
            "error": result["error"],
        }), 429 if result.get("rate_limited") else 502
    return jsonify({
        "status": "AVAILABLE",
        "data_type": "Open-Meteo model estimate; not a direct ground-station observation",
        "coordinate": {"latitude": latitude, "longitude": longitude},
        "source": result["source"],
        "data": result["data"],
    })


@flood_blueprint.post("/flood/predict")
def predict_flood():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON request body is required.", "status": 400}), 400

    missing = sorted(REQUIRED_FEATURES - set(payload))
    if missing:
        return jsonify({"error": "Required prediction features are missing.", "missing_features": missing, "status": 400}), 400

    from .prediction_routes import _predict
    return _predict("current_flood")
