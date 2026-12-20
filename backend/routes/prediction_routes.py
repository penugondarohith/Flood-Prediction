import logging
import math

import pandas as pd
from flask import Blueprint, jsonify, request

try:
    from ..services.dashboard_data import REQUIRED_FEATURES, get_model_status
    from ..services.preprocessing.coordinate_validation import validate_coordinates
    from ..services.training.model_registry import load_model
except ImportError:
    from services.dashboard_data import REQUIRED_FEATURES, get_model_status
    from services.preprocessing.coordinate_validation import validate_coordinates
    from services.training.model_registry import load_model

logger = logging.getLogger(__name__)
prediction_blueprint = Blueprint("prediction", __name__, url_prefix="/api/prediction")


def _predict(workflow):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON request body is required.", "status": 400}), 400
    missing = sorted(REQUIRED_FEATURES - set(payload))
    if missing:
        return jsonify({"error": "Required prediction features are missing.", "missing_features": missing, "status": 400}), 400

    try:
        latitude = float(payload["latitude"])
        longitude = float(payload["longitude"])
    except (TypeError, ValueError):
        return jsonify({"error": "Latitude and longitude must be numeric.", "status": 400}), 400
    valid, error = validate_coordinates(latitude, longitude)
    if not valid:
        return jsonify({"error": error, "status": 400}), 400

    row = {}
    nonnegative = {
        "rainfall_mm", "rainfall_previous_24h_mm", "rainfall_previous_72h_mm",
        "forecast_rainfall_next_24h_mm", "slope_degrees", "river_distance_m",
        "river_discharge_m3s",
    }
    for feature in REQUIRED_FEATURES:
        value = payload[feature]
        if value is None or value == "":
            return jsonify({"error": f"{feature} cannot be empty.", "status": 400}), 400
        if feature == "land_cover_class":
            row[feature] = value
            continue
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            return jsonify({"error": f"{feature} must be numeric.", "status": 400}), 400
        if not math.isfinite(numeric_value):
            return jsonify({"error": f"{feature} must be finite.", "status": 400}), 400
        if feature in nonnegative and numeric_value < 0:
            return jsonify({"error": f"{feature} must not be negative.", "status": 400}), 400
        row[feature] = numeric_value

    status = get_model_status(workflow)
    if not status["available"]:
        return jsonify({
            "status": "MODEL_UNAVAILABLE",
            "prediction": None,
            "message": status["prediction_message"],
            "missing_requirements": status["missing_requirements"],
        }), 409

    try:
        model, load_error = load_model(workflow)
        if load_error:
            raise RuntimeError(load_error)
        feature_order = list(model.named_steps["preprocessor"].feature_names_in_)
        prediction_input = pd.DataFrame(
            [{name: row[name] for name in feature_order}],
            columns=feature_order,
        )
        probabilities = model.predict_proba(prediction_input)[0]
        classes = list(model.classes_)
        flood_probability = float(probabilities[classes.index(1)])
        classification = int(model.predict(prediction_input)[0])
    except Exception:
        logger.exception("Verified %s prediction failed", workflow)
        return jsonify({
            "status": "PREDICTION_FAILED",
            "prediction": None,
            "error": "The verified model could not process this feature schema.",
        }), 500

    result = {
        "status": "PREDICTION_AVAILABLE",
        "classification": classification,
        "risk_category": "model-predicted flood class" if classification == 1 else "model-predicted non-flood class",
        "flood_probability": flood_probability,
        "location": {"latitude": latitude, "longitude": longitude},
        "input_features": row,
        "prediction_timestamp": pd.Timestamp.now(tz="UTC").isoformat(),
        "model_version": status["model_version"],
        "interpretation": "Model output, not a confirmed flood observation.",
    }
    if workflow == "future_flood":
        result["prediction_horizon"] = "24_hours"
    return jsonify(result)


@prediction_blueprint.post("/current-flood")
def current_prediction():
    return _predict("current_flood")


@prediction_blueprint.post("/future-flood")
def future_prediction():
    return _predict("future_flood")
