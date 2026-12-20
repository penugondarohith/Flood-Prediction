from flask import Blueprint, jsonify, request

try:
    from ..services.training.model_registry import load_model
    from ..services.preprocessing.coordinate_validation import validate_coordinates
except ImportError:
    from services.training.model_registry import load_model
    from services.preprocessing.coordinate_validation import validate_coordinates

prediction_blueprint = Blueprint("prediction", __name__, url_prefix="/api/prediction")


def predict_request(workflow):
    payload = request.get_json(silent=True) or {}
    try:
        latitude = float(payload.get("latitude"))
        longitude = float(payload.get("longitude"))
    except (TypeError, ValueError):
        return None, ({"error": "latitude and longitude are required numeric values", "status": 400}, 400)
    valid, error = validate_coordinates(latitude, longitude)
    if not valid:
        return None, ({"error": error, "status": 400}, 400)

    model, model_error = load_model(workflow)
    if model_error:
        return None, ({"status": "MODEL_UNAVAILABLE", "error": model_error, "prediction": None}, 409)

    feature_names = [
        "latitude", "longitude", "rainfall_mm", "rainfall_previous_24h_mm",
        "rainfall_previous_72h_mm", "forecast_rainfall_next_24h_mm",
        "elevation_m", "slope_degrees", "river_distance_m",
        "river_discharge_m3s", "land_cover_class",
    ]
    values = {name: payload.get(name) for name in feature_names}
    try:
        import pandas as pd
        probability = float(model.predict_proba(pd.DataFrame([values]))[0][1])
    except Exception as error:
        return None, ({"status": "PREDICTION_FAILED", "error": str(error), "prediction": None}, 422)
    return ({"status": "PREDICTION_AVAILABLE", "workflow": workflow, "probability": probability}, 200)


@prediction_blueprint.post("/current-flood")
def current_prediction():
    result, status = predict_request("current_flood")
    if result is None:
        return jsonify(status[0]), status[1]
    return jsonify(result)


@prediction_blueprint.post("/future-flood")
def future_prediction():
    result, status = predict_request("future_flood")
    if result is None:
        return jsonify(status[0]), status[1]
    return jsonify({**result, "prediction_horizon": "24_hours"})
