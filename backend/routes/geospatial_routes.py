from datetime import datetime, timezone

import requests
from flask import Blueprint, current_app, jsonify, request

try:
    from ..services.dashboard_data import get_historical_events, get_model_status
    from ..services.gfd_data import load_historical_flood_coordinates, select_map_features
    from ..services.geospatial_locations import districts, geocode, get_feature, states
    from ..services.monitoring_store import MonitoringStore
    from ..services.risk_categories import classify_probability
    from ..services.risk_surface import RiskSurfaceDataError, build_risk_surface
except ImportError:
    from services.dashboard_data import get_historical_events, get_model_status
    from services.gfd_data import load_historical_flood_coordinates, select_map_features
    from services.geospatial_locations import districts, geocode, get_feature, states
    from services.monitoring_store import MonitoringStore
    from services.risk_categories import classify_probability
    from services.risk_surface import RiskSurfaceDataError, build_risk_surface


locations_blueprint = Blueprint("locations", __name__, url_prefix="/api/locations")
flood_risk_blueprint = Blueprint("flood-risk", __name__, url_prefix="/api/flood-risk")


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def source_error(error):
    return jsonify({
        "status": "UNAVAILABLE",
        "message": "Verified administrative or environmental data could not be retrieved.",
        "error": str(error),
        "timestamp": utc_timestamp(),
    }), 502


@locations_blueprint.get("/states")
def available_states():
    try:
        return jsonify({
            "status": "AVAILABLE",
            "states": [
                {
                    "name": item["name"],
                    "geographic_id": item["geographic_id"],
                    "latitude": item["latitude"],
                    "longitude": item["longitude"],
                    "geometry": item["geometry"],
                }
                for item in states()
            ],
            "data_source": "geoBoundaries gbOpen India ADM1",
            "spatial_crs": "EPSG:4326",
            "timestamp": utc_timestamp(),
        })
    except (requests.RequestException, ValueError, KeyError) as error:
        return source_error(error)


@locations_blueprint.get("/districts")
def available_districts():
    state_name = (request.args.get("state") or "").strip()
    if not state_name:
        return jsonify({"error": "state is required", "status": 400}), 400
    try:
        return jsonify({
            "status": "AVAILABLE",
            "state": state_name,
            "districts": [
                {
                    "name": item["name"],
                    "geographic_id": item["geographic_id"],
                    "latitude": item["latitude"],
                    "longitude": item["longitude"],
                    "geometry": item["geometry"],
                }
                for item in districts(state_name)
            ],
            "data_source": "geoBoundaries gbOpen India ADM2 spatially associated with ADM1",
            "spatial_crs": "EPSG:4326",
            "timestamp": utc_timestamp(),
        })
    except (requests.RequestException, ValueError, KeyError) as error:
        return source_error(error)


@locations_blueprint.get("/geocode")
def location_geocode():
    query = (request.args.get("q") or "").strip()
    if not query:
        return jsonify({"error": "q is required", "status": 400}), 400
    try:
        results = geocode(
            query,
            request.args.get("state", ""),
            request.args.get("district", ""),
        )
        return jsonify({
            "status": "AVAILABLE" if results else "NO_RESULTS",
            "results": results,
            "data_source": "OpenStreetMap Nominatim",
            "timestamp": utc_timestamp(),
        })
    except (requests.RequestException, ValueError) as error:
        return source_error(error)


def _historical_events(state_name, district_name):
    return get_historical_events(
        state=state_name or None,
        district=district_name or None,
    )


@flood_risk_blueprint.get("/map")
def flood_risk_map():
    state_name = (request.args.get("state") or "").strip()
    district_name = (request.args.get("district") or "").strip()
    if not state_name:
        return jsonify({"error": "state is required", "status": 400}), 400

    try:
        feature = get_feature(state_name, district_name)
        if not feature:
            return jsonify({
                "status": "UNKNOWN",
                "message": "The requested state or district boundary could not be verified.",
                "units": [],
                "historical_events": [],
                "summary": {
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                    "no_significant_risk": 0,
                    "historical": 0,
                    "unknown": 0,
                },
                "data_source": "geoBoundaries gbOpen",
                "timestamp": utc_timestamp(),
            }), 404

        events = _historical_events(state_name, district_name)
        model_status = get_model_status("current_flood")
        environmental = None
        rainfall_measurements = None

        unit_id = feature["geographic_id"] or f"{state_name}:{district_name or 'state'}"
        district_risk = "unknown"
        probability = None
        latest_assessment = None
        coverage = 0
        missing_status = "insufficient validated coverage"
        if model_status["available"]:
            store = MonitoringStore(current_app.config["MONITORING_DATABASE_PATH"])
            matching_locations = [
                location for location in store.list_locations()
                if location.get("state", "").casefold() == state_name.casefold()
                and (
                    not district_name
                    or location.get("district", "").casefold() == district_name.casefold()
                )
            ]
            if len(matching_locations) >= 3:
                latest_by_location = {}
                latest_assessment_times = []
                for location in matching_locations:
                    assessments = store.risk_assessments(location["id"])
                    if assessments:
                        latest = assessments[0]
                        category = classify_probability(latest.get("probability"))
                        if (
                            category != "unknown"
                            and latest.get("model_version") == model_status.get("model_version")
                        ):
                            latest_by_location[location["id"]] = {
                                **latest,
                                "resolved_risk_category": category,
                            }
                            latest_assessment_times.append(latest["created_at"])
                coverage = (
                    len(latest_by_location) / len(matching_locations)
                    if matching_locations else 0
                )
                if len(latest_by_location) >= 3 and coverage >= 0.60:
                    category_counts = {
                        "high": 0,
                        "medium": 0,
                        "low": 0,
                        "no_significant_risk": 0,
                    }
                    probabilities = []
                    for assessment in latest_by_location.values():
                        category_counts[assessment["resolved_risk_category"]] += 1
                        if assessment.get("probability") is not None:
                            probabilities.append(float(assessment["probability"]))
                    district_risk = max(category_counts, key=category_counts.get)
                    probability = sum(probabilities) / len(probabilities) if probabilities else None
                    latest_assessment = max(latest_assessment_times)
                    missing_status = None
                else:
                    missing_status = "minimum 3 validated location assessments and 60 percent coverage required"
            else:
                missing_status = "minimum 3 monitored locations with saved validated assessments required"
        else:
            missing_status = "verified model unavailable"

        unit = {
            "geographic_id": unit_id,
            "name": district_name or state_name,
            "state": state_name,
            "district": district_name,
            "latitude": feature["latitude"],
            "longitude": feature["longitude"],
            "geometry": feature["geometry"],
            "risk_category": district_risk,
            "probability": probability,
            "confidence": None,
            "rainfall": rainfall_measurements,
            "environmental_source": (
                environmental.get("source") if environmental else "Open-Meteo current/forecast (not retrieved)"
            ),
            "environmental_status": "AVAILABLE" if environmental else "UNAVAILABLE",
            "historical_event_count": len(events),
            "assessment_timestamp": latest_assessment,
            "data_coverage": coverage,
            "missing_data_status": missing_status,
            "model_status": model_status,
        }

        summary_counts = {
            "high": 1 if district_risk == "high" else 0,
            "medium": 1 if district_risk == "medium" else 0,
            "low": 1 if district_risk == "low" else 0,
            "no_significant_risk": 1 if district_risk == "no_significant_risk" else 0,
            "historical": len(events),
            "unknown": 1 if district_risk == "unknown" else 0,
        }
        data_sources = ["geoBoundaries gbOpen"]
        if environmental:
            data_sources.append(environmental["source"])
        if events:
            data_sources.append("source-attributed event catalogue")
        return jsonify({
            "status": "AVAILABLE",
            "units": [unit],
            "historical_events": [
                {
                    **event,
                    "risk_category": "historical",
                    "source": event["label_source"],
                }
                for event in events
            ],
            "summary": summary_counts,
            "selected": {
                "state": state_name,
                "district": district_name,
                "name": district_name or state_name,
                "latitude": feature["latitude"],
                "longitude": feature["longitude"],
            },
            "overall_district_risk": district_risk,
            "data_coverage": coverage,
            "latest_assessment": latest_assessment,
            "data_source": "; ".join(data_sources),
            "spatial_crs": "EPSG:4326",
            "timestamp": utc_timestamp(),
        })
    except (requests.RequestException, ValueError, KeyError) as error:
        return source_error(error)


@flood_risk_blueprint.get("/predictions")
def flood_risk_predictions():
    model_status = get_model_status("current_flood")
    try:
        result = build_risk_surface(
            current_app.config["FLOOD_RISK_FEATURE_GRID_GEOJSON_PATH"],
            model_status,
        )
    except RiskSurfaceDataError as error:
        return jsonify({
            "status": "INVALID_FEATURE_GRID",
            "message": str(error),
            "features": [],
            "timestamp": utc_timestamp(),
        }), 422
    if result["status"] == "MODEL_UNAVAILABLE":
        result["message"] = model_status["prediction_message"]
        result["missing_requirements"] = model_status["missing_requirements"]
    elif result["status"] == "FEATURE_GRID_UNAVAILABLE":
        result["model_status"] = model_status
    result["timestamp"] = utc_timestamp()
    return jsonify(result)


@flood_risk_blueprint.get("/summary")
def flood_risk_summary():
    response = flood_risk_map()
    if isinstance(response, tuple):
        return response
    payload = response.get_json()
    return jsonify({
        "status": payload["status"],
        "selected": payload["selected"],
        "summary": payload["summary"],
        "overall_district_risk": payload["overall_district_risk"],
        "data_coverage": payload["data_coverage"],
        "latest_assessment": payload["latest_assessment"],
        "data_source": payload["data_source"],
        "timestamp": payload["timestamp"],
    })


@flood_risk_blueprint.get("/historical")
def flood_risk_historical():
    state_name = (request.args.get("state") or "").strip()
    district_name = (request.args.get("district") or "").strip()
    events = _historical_events(state_name or None, district_name or None)
    return jsonify({
        "status": "AVAILABLE" if events else "NO_RESULTS",
        "historical_events": [
            {**event, "risk_category": "historical", "source": event["label_source"]}
            for event in events
        ],
        "count": len(events),
        "data_source": "data/processed/flood_events.csv",
        "timestamp": utc_timestamp(),
    })


@flood_risk_blueprint.get("/historical/coordinates")
def flood_risk_historical_coordinates():
    feature_collection = load_historical_flood_coordinates(
        current_app.config["HISTORICAL_FLOOD_GEOJSON_PATH"]
    )
    all_features = feature_collection["features"]
    features = select_map_features(all_features)
    return jsonify({
        **feature_collection,
        "features": features,
        "status": "AVAILABLE" if features else "NO_DATA",
        "count": len(features),
        "total_count": len(all_features),
        "truncated": len(features) < len(all_features),
        "map_limit": 6000,
        "data_source": "Global Flood Database v1 / GLOBAL_FLOOD_DB/MODIS_EVENTS/V1",
        "source_url": "https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1",
        "license": "CC BY-NC 4.0",
        "message": (
            None if features else
            "Verified flood-pixel coordinates are not installed. No historical markers are shown."
        ),
        "limitations": [
            "The Global Flood Database contains mapped events from 2000 through 2018.",
            "Markers are source pixel centers where flooded=1 and permanent water=0; they are not current predictions.",
            "The map returns an event-balanced subset of up to 6000 actual pixel centers for rendering; the generated CSV and GeoJSON retain all extracted pixels.",
        ],
        "timestamp": utc_timestamp(),
    })
