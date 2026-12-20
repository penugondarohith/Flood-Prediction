from flask import Blueprint, jsonify, request

try:
    from ..services.data_collection.open_meteo_collector import (
        collect_current_forecast,
        collect_historical_weather,
        collect_river_discharge,
    )
    from ..services.preprocessing.coordinate_validation import validate_coordinates
except ImportError:
    from services.data_collection.open_meteo_collector import (
        collect_current_forecast,
        collect_historical_weather,
        collect_river_discharge,
    )
    from services.preprocessing.coordinate_validation import validate_coordinates

environment_blueprint = Blueprint("environment", __name__, url_prefix="/api/environment")


def coordinate_from_query_or_json():
    payload = request.get_json(silent=True) or {}
    latitude = request.args.get("latitude", payload.get("latitude"))
    longitude = request.args.get("longitude", payload.get("longitude"))
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return None, None, ("latitude and longitude are required numeric values", 400)
    valid, error = validate_coordinates(latitude, longitude)
    if not valid:
        return None, None, (error, 400)
    return latitude, longitude, None


@environment_blueprint.get("/current")
def current_environment():
    latitude, longitude, error = coordinate_from_query_or_json()
    if error:
        return jsonify({"error": error[0], "status": error[1]}), error[1]
    result = collect_current_forecast(latitude, longitude)
    if not result["ok"]:
        return jsonify({
            "status": "UNAVAILABLE",
            "message": "Current environmental data could not be retrieved.",
            "data": None,
            "source": result["source"],
            "error": result["error"],
        }), 502
    return jsonify({
        "status": "AVAILABLE",
        "measurements": "observed/modelled by Open-Meteo",
        "coordinate": {"latitude": latitude, "longitude": longitude},
        "data": result["data"],
        "source": result["source"],
    })


@environment_blueprint.get("/forecast")
def forecast_environment():
    latitude, longitude, error = coordinate_from_query_or_json()
    if error:
        return jsonify({"error": error[0], "status": error[1]}), error[1]
    result = collect_current_forecast(latitude, longitude)
    if not result["ok"]:
        return jsonify({"status": "UNAVAILABLE", "data": None, "source": result["source"], "error": result["error"]}), 502
    return jsonify({
        "status": "AVAILABLE",
        "measurements": "forecast",
        "coordinate": {"latitude": latitude, "longitude": longitude},
        "data": result["data"],
        "source": result["source"],
    })


@environment_blueprint.get("/historical")
def historical_environment():
    latitude, longitude, error = coordinate_from_query_or_json()
    if error:
        return jsonify({"error": error[0], "status": error[1]}), error[1]
    payload = request.args
    start_date = payload.get("start_date")
    end_date = payload.get("end_date")
    if not start_date or not end_date:
        return jsonify({"error": "start_date and end_date are required (YYYY-MM-DD)", "status": 400}), 400
    try:
        result = collect_historical_weather(latitude, longitude, start_date, end_date)
    except ValueError as request_error:
        return jsonify({"error": str(request_error), "status": 400}), 400
    if not result["ok"]:
        return jsonify({"status": "UNAVAILABLE", "data": None, "source": result["source"], "error": result["error"]}), 502
    return jsonify({
        "status": "AVAILABLE",
        "measurements": "historical_weather_api",
        "coordinate": {"latitude": latitude, "longitude": longitude},
        "data": result["data"],
        "source": result["source"],
    })


@environment_blueprint.get("/river-discharge")
def river_discharge():
    latitude, longitude, error = coordinate_from_query_or_json()
    if error:
        return jsonify({"error": error[0], "status": error[1]}), error[1]
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    result = collect_river_discharge(latitude, longitude, start_date, end_date)
    if not result["ok"]:
        return jsonify({"status": "UNAVAILABLE", "data": None, "source": result["source"], "error": result["error"]}), 502
    return jsonify({
        "status": "AVAILABLE",
        "measurements": "river_discharge",
        "coordinate": {"latitude": latitude, "longitude": longitude},
        "data": result["data"],
        "source": result["source"],
    })
