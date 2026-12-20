import hmac
import math
import sqlite3
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

try:
    from ..services.dashboard_data import get_model_status
    from ..services.monitoring_collector import refresh_location
    from ..services.monitoring_scheduler import scheduler_status
    from ..services.monitoring_store import MonitoringStore, utc_now
    from ..services.preprocessing.coordinate_validation import validate_coordinates
except ImportError:
    from services.dashboard_data import get_model_status
    from services.monitoring_collector import refresh_location
    from services.monitoring_scheduler import scheduler_status
    from services.monitoring_store import MonitoringStore, utc_now
    from services.preprocessing.coordinate_validation import validate_coordinates

monitoring_blueprint = Blueprint("monitoring", __name__, url_prefix="/api/monitoring")
flood_risk_blueprint = Blueprint("monitoring_flood_risk", __name__, url_prefix="/api/flood")

INDIA_BOUNDS = {"latitude": (6.0, 38.0), "longitude": (68.0, 98.0)}


def _store():
    return MonitoringStore(current_app.config["MONITORING_DATABASE_PATH"])


def _write_authorized():
    token = current_app.config.get("MONITORING_API_TOKEN", "")
    if not token:
        if not current_app.config.get("DEBUG") and not current_app.testing:
            return False, (
                jsonify({
                    "error": "Monitoring write operations are disabled until MONITORING_API_TOKEN is configured.",
                    "status": 503,
                }),
                503,
            )
        return True, None
    supplied = request.headers.get("X-Monitoring-Token", "")
    if not hmac.compare_digest(supplied, token):
        return False, (jsonify({"error": "A valid monitoring operator token is required.", "status": 401}), 401)
    return True, None


def _location_payload(payload):
    if not isinstance(payload, dict):
        return None, "A JSON request body is required."
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
        return None, "name must be a non-empty string of at most 120 characters."
    try:
        latitude = float(payload.get("latitude"))
        longitude = float(payload.get("longitude"))
    except (TypeError, ValueError):
        return None, "latitude and longitude must be numeric."
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        return None, "latitude and longitude must be finite."
    valid, error = validate_coordinates(latitude, longitude)
    if not valid:
        return None, error
    if not (
        INDIA_BOUNDS["latitude"][0] <= latitude <= INDIA_BOUNDS["latitude"][1]
        and INDIA_BOUNDS["longitude"][0] <= longitude <= INDIA_BOUNDS["longitude"][1]
    ):
        return None, "Monitoring coordinates must fall within the project's approximate India bounding box."
    state = payload.get("state", "")
    district = payload.get("district", "")
    if not isinstance(state, str) or len(state) > 120:
        return None, "state must be a string of at most 120 characters."
    if not isinstance(district, str) or len(district) > 120:
        return None, "district must be a string of at most 120 characters."
    return {
        "name": name.strip(),
        "latitude": latitude,
        "longitude": longitude,
        "state": state.strip(),
        "district": district.strip(),
    }, None


def _valid_date(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


def _integer_query(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if minimum <= value <= maximum else None


@monitoring_blueprint.get("/locations")
def locations():
    store = _store()
    now = datetime.now(timezone.utc)
    stale_after = current_app.config["MONITORING_MAX_OBSERVATION_AGE_MINUTES"]
    result = []
    for location in store.list_locations():
        latest = store.latest_environmental_data(location["id"], limit=500)
        current_estimate = next(
            (
                item for item in latest
                if item["data_kind"] == "current_model_estimate"
            ),
            None,
        )
        observation_time = current_estimate["observation_timestamp"] if current_estimate else None
        age_minutes = None
        if observation_time:
            try:
                parsed = datetime.fromisoformat(observation_time.replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                age_minutes = max(0, (now - parsed.astimezone(timezone.utc)).total_seconds() / 60)
            except ValueError:
                age_minutes = None
        result.append({
            **location,
            "latest_observation_timestamp": observation_time,
            "observation_age_minutes": age_minutes,
            "is_stale": age_minutes is None or age_minutes > stale_after,
            "latest_measurements": latest[:30],
        })
    return jsonify({"count": len(result), "locations": result})


@monitoring_blueprint.post("/locations")
def add_location():
    allowed, error = _write_authorized()
    if not allowed:
        return error
    payload, error = _location_payload(request.get_json(silent=True))
    if error:
        return jsonify({"error": error, "status": 400}), 400
    try:
        location = _store().add_location(**payload)
    except sqlite3.IntegrityError as database_error:
        if "UNIQUE constraint failed" in str(database_error):
            return jsonify({
                "error": "A monitoring location already exists at these rounded coordinates.",
                "status": 409,
            }), 409
        raise
    return jsonify({"location": location, "status": "CREATED"}), 201


@monitoring_blueprint.delete("/locations/<int:location_id>")
def remove_location(location_id):
    allowed, error = _write_authorized()
    if not allowed:
        return error
    if not _store().remove_location(location_id):
        return jsonify({"error": "Monitoring location not found.", "status": 404}), 404
    return jsonify({"status": "REMOVED", "location_id": location_id})


@monitoring_blueprint.post("/locations/<int:location_id>/refresh")
def refresh_monitoring_location(location_id):
    allowed, error = _write_authorized()
    if not allowed:
        return error
    result = refresh_location(location_id)
    if result["status"] == "NOT_FOUND":
        return jsonify({"error": "Monitoring location not found.", "status": 404}), 404
    status_code = 502 if result["status"] in {"PARTIAL_FAILURE", "FAILURE"} else (
        207 if result["status"] == "PARTIAL_SUCCESS" else 200
    )
    return jsonify(result), status_code


@monitoring_blueprint.post("/refresh")
def refresh_all_monitoring_locations():
    allowed, error = _write_authorized()
    if not allowed:
        return error
    locations = _store().list_locations()
    if not locations:
        return jsonify({"error": "Add at least one monitoring location before refreshing.", "status": 409}), 409
    outcomes = [refresh_location(location["id"]) for location in locations]
    failed = sum(outcome["status"] in {"PARTIAL_FAILURE", "FAILURE", "NOT_FOUND"} for outcome in outcomes)
    partial = sum(outcome["status"] == "PARTIAL_SUCCESS" for outcome in outcomes)
    result = {
        "requested": len(outcomes),
        "succeeded": len(outcomes) - failed,
        "failed": failed,
        "partial": partial,
        "locations": outcomes,
    }
    return jsonify(result), 207 if failed or partial else 200


@monitoring_blueprint.get("/locations/<int:location_id>/history")
def location_history(location_id):
    store = _store()
    location = store.get_location(location_id, active_only=False)
    if not location:
        return jsonify({"error": "Monitoring location not found.", "status": 404}), 404
    start = _valid_date(request.args.get("start"))
    end = _valid_date(request.args.get("end"))
    if start is False or end is False:
        return jsonify({"error": "start and end must be valid ISO date/time values.", "status": 400}), 400
    if start and end and start > end:
        return jsonify({"error": "start must not be after end.", "status": 400}), 400
    limit = _integer_query("limit", 2000, 1, 10000)
    if limit is None:
        return jsonify({"error": "limit must be an integer from 1 to 10000.", "status": 400}), 400
    records = store.history(
        location_id,
        start=start,
        end=end,
        variable=request.args.get("variable"),
        data_kind=request.args.get("data_kind"),
        limit=limit,
    )
    return jsonify({
        "location_id": location_id,
        "location_active": bool(location["is_active"]),
        "count": len(records),
        "records": records,
        "note": "Provider model estimates and forecasts are labelled separately from direct observations.",
    })


@monitoring_blueprint.get("/data")
def latest_data():
    location_id = request.args.get("location_id", type=int)
    if request.args.get("location_id") and location_id is None:
        return jsonify({"error": "location_id must be an integer.", "status": 400}), 400
    limit = _integer_query("limit", 500, 1, 5000)
    if limit is None:
        return jsonify({"error": "limit must be an integer from 1 to 5000.", "status": 400}), 400
    records = _store().latest_environmental_data(location_id, limit=limit)
    return jsonify({"count": len(records), "records": records})


@monitoring_blueprint.get("/status")
def monitoring_status():
    store = _store()
    stale_after = current_app.config["MONITORING_MAX_OBSERVATION_AGE_MINUTES"]
    return jsonify({
        "status": store.monitoring_status(stale_after),
        "scheduler": scheduler_status(),
        "collection_interval_seconds": current_app.config["MONITORING_COLLECTION_INTERVAL_SECONDS"],
        "stale_after_minutes": stale_after,
        "data_sources": store.list_sources(),
        "server_time": utc_now(),
    })


@monitoring_blueprint.get("/sources")
def monitoring_sources():
    return jsonify({"sources": _store().list_sources()})


@monitoring_blueprint.get("/alerts")
def monitoring_alerts():
    severity = request.args.get("severity")
    state = request.args.get("state")
    status = request.args.get("status", "active")
    if severity and severity not in {"info", "warning", "critical"}:
        return jsonify({"error": "severity must be info, warning, or critical.", "status": 400}), 400
    if status not in {"active", "acknowledged"}:
        return jsonify({"error": "status must be active or acknowledged.", "status": 400}), 400
    limit = _integer_query("limit", 200, 1, 1000)
    if limit is None:
        return jsonify({"error": "limit must be an integer from 1 to 1000.", "status": 400}), 400
    alerts = _store().alerts(state=state, severity=severity, status=status, limit=limit)
    return jsonify({
        "count": len(alerts),
        "alerts": alerts,
        "advisory_only": True,
        "disclaimer": "Monitoring alerts are not official emergency warnings or model-generated flood-risk classifications.",
    })


@monitoring_blueprint.post("/alerts/<int:alert_id>/acknowledge")
def acknowledge_alert(alert_id):
    allowed, error = _write_authorized()
    if not allowed:
        return error
    if not _store().acknowledge_alert(alert_id):
        return jsonify({"error": "Active alert not found.", "status": 404}), 404
    return jsonify({"status": "ACKNOWLEDGED", "alert_id": alert_id})


@monitoring_blueprint.get("/risk-assessments")
def risk_assessments():
    location_id = request.args.get("location_id", type=int)
    if request.args.get("location_id") and location_id is None:
        return jsonify({"error": "location_id must be an integer.", "status": 400}), 400
    return jsonify({"risk_assessments": _store().risk_assessments(location_id)})


def _risk_assessment_response():
    status = get_model_status("current_flood")
    if not status["available"]:
        return jsonify({
            "status": "MODEL_UNAVAILABLE",
            "risk_assessment": None,
            "message": status["prediction_message"],
            "missing_requirements": status["missing_requirements"],
        }), 409

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON request body is required.", "status": 400}), 400
    location_id = payload.get("location_id")
    if isinstance(location_id, bool) or not isinstance(location_id, int):
        return jsonify({"error": "location_id must identify a monitored location.", "status": 400}), 400
    location = _store().get_location(location_id)
    if not location:
        return jsonify({"error": "Monitoring location not found.", "status": 404}), 404
    try:
        prediction_latitude = float(payload["latitude"])
        prediction_longitude = float(payload["longitude"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Prediction coordinates must match the selected monitoring location.", "status": 400}), 400
    if (
        not math.isclose(prediction_latitude, location["latitude"], abs_tol=0.000001)
        or not math.isclose(prediction_longitude, location["longitude"], abs_tol=0.000001)
    ):
        return jsonify({"error": "Prediction coordinates must match the selected monitoring location.", "status": 400}), 400
    allowed, error = _write_authorized()
    if not allowed:
        return error

    try:
        from .prediction_routes import _predict
    except ImportError:
        from routes.prediction_routes import _predict
    prediction_result = _predict("current_flood")
    if isinstance(prediction_result, tuple):
        prediction_response, status_code = prediction_result
    else:
        prediction_response = prediction_result
        status_code = prediction_response.status_code
    if status_code != 200:
        return prediction_response, status_code
    prediction = prediction_response.get_json()
    risk_id = _store().save_risk_assessment(
        location_id,
        prediction["model_version"],
        prediction["classification"],
        prediction["flood_probability"],
        prediction["risk_category"],
        {
            "prediction_timestamp": prediction["prediction_timestamp"],
            "input_features": prediction["input_features"],
            "interpretation": prediction["interpretation"],
        },
    )
    prediction["risk_assessment_id"] = risk_id
    return jsonify(prediction)


@monitoring_blueprint.post("/risk-assessment")
def monitoring_risk_assessment():
    return _risk_assessment_response()


@flood_risk_blueprint.post("/risk-assessment")
def flood_risk_assessment():
    return _risk_assessment_response()
