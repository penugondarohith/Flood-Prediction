import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

try:
    from .dashboard_data import REQUIRED_FEATURES
    from .risk_categories import RISK_THRESHOLDS, classify_probability
    from .training.model_registry import load_model
except ImportError:
    from services.dashboard_data import REQUIRED_FEATURES
    from services.risk_categories import RISK_THRESHOLDS, classify_probability
    from services.training.model_registry import load_model


NONNEGATIVE_FEATURES = {
    "rainfall_mm",
    "rainfall_previous_24h_mm",
    "rainfall_previous_72h_mm",
    "forecast_rainfall_next_24h_mm",
    "slope_degrees",
    "river_distance_m",
    "river_discharge_m3s",
}
MAX_FEATURE_GRID_AGE_HOURS = 24


class RiskSurfaceDataError(ValueError):
    pass


def _valid_geometry(geometry):
    if not isinstance(geometry, dict) or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
        return False
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or not coordinates:
        return False

    def valid_position_tree(value):
        if (
            isinstance(value, list)
            and len(value) >= 2
            and all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in value[:2])
        ):
            longitude, latitude = value[:2]
            return (
                math.isfinite(longitude)
                and math.isfinite(latitude)
                and 68 <= longitude <= 98
                and 6 <= latitude <= 38
            )
        return isinstance(value, list) and bool(value) and all(valid_position_tree(item) for item in value)

    return valid_position_tree(coordinates)


def _valid_feature_row(properties):
    if not isinstance(properties, dict):
        return None
    if any(
        not isinstance(properties.get(name), str) or not properties[name].strip()
        for name in ("cell_id", "state", "district")
    ):
        return None
    row = {}
    for name in REQUIRED_FEATURES:
        value = properties.get(name)
        if value is None or value == "":
            return None
        if name == "land_cover_class":
            if isinstance(value, bool):
                return None
            row[name] = value
            continue
        if isinstance(value, bool):
            return None
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(numeric_value):
            return None
        if name in NONNEGATIVE_FEATURES and numeric_value < 0:
            return None
        row[name] = numeric_value
    if not 6 <= row["latitude"] <= 38 or not 68 <= row["longitude"] <= 98:
        return None
    return row


def _parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _unknown_feature(feature, reason):
    properties = feature.get("properties")
    properties = dict(properties) if isinstance(properties, dict) else {}
    properties.update({
        "risk_category": "unknown",
        "flood_probability": None,
        "missing_data_status": reason,
    })
    return {**feature, "properties": properties}


def build_risk_surface(feature_grid_path, model_status, prediction_timestamp=None):
    path = Path(feature_grid_path)
    try:
        feature_grid = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {
            "status": "FEATURE_GRID_UNAVAILABLE",
            "message": "No verified India-wide environmental feature grid is installed.",
            "features": [],
            "summary": {**{name: 0 for name in RISK_THRESHOLDS}, "unknown": 0},
            "data_coverage": 0,
            "data_source": None,
            "data_timestamp": None,
        }
    except (OSError, json.JSONDecodeError) as error:
        raise RiskSurfaceDataError("The configured environmental feature grid could not be read.") from error

    if (
        not isinstance(feature_grid, dict)
        or feature_grid.get("type") != "FeatureCollection"
        or not isinstance(feature_grid.get("features"), list)
    ):
        raise RiskSurfaceDataError("The environmental feature grid must be a GeoJSON FeatureCollection.")
    metadata = feature_grid.get("metadata")
    if not isinstance(metadata, dict):
        raise RiskSurfaceDataError("The environmental feature grid metadata is missing.")
    if metadata.get("spatial_crs") != "EPSG:4326":
        raise RiskSurfaceDataError("The environmental feature grid must use EPSG:4326.")
    if not isinstance(metadata.get("data_source"), str) or not metadata["data_source"].strip():
        raise RiskSurfaceDataError("The environmental feature grid must identify its data source.")
    data_timestamp = _parse_timestamp(metadata.get("data_timestamp"))
    if not data_timestamp:
        raise RiskSurfaceDataError("The environmental feature grid must include a timezone-aware data timestamp.")
    age = datetime.now(timezone.utc) - data_timestamp
    if age.total_seconds() < -300 or age.total_seconds() > MAX_FEATURE_GRID_AGE_HOURS * 3600:
        raise RiskSurfaceDataError("The environmental feature grid data timestamp is stale or in the future.")
    sources = metadata.get("feature_sources")
    if not isinstance(sources, dict) or any(
        not isinstance(sources.get(name), str) or not sources[name].strip()
        for name in REQUIRED_FEATURES
    ):
        raise RiskSurfaceDataError("The environmental feature grid must document the source of every model feature.")

    valid_features = []
    output_features = []
    valid_rows = []
    for index, feature in enumerate(feature_grid["features"]):
        if (
            not isinstance(feature, dict)
            or feature.get("type") != "Feature"
            or not _valid_geometry(feature.get("geometry"))
        ):
            raise RiskSurfaceDataError(
                f"Environmental feature grid cell {index} has an invalid India-bounded polygon geometry."
            )
        properties = feature.get("properties")
        row = _valid_feature_row(properties)
        if row is None:
            output_features.append(_unknown_feature(feature, "One or more required environmental inputs are missing or invalid."))
            continue
        valid_features.append(feature)
        valid_rows.append(row)

    reason = None
    model = None
    if not model_status.get("available"):
        reason = "A trained and validated current-flood model is unavailable."
    elif valid_rows:
        model, load_error = load_model("current_flood")
        if load_error or model is None:
            reason = "The validated model artifact could not be loaded."

    if reason:
        output_features.extend(_unknown_feature(feature, reason) for feature in valid_features)
    elif valid_rows:
        preprocessor = model.named_steps.get("preprocessor")
        feature_order = list(getattr(preprocessor, "feature_names_in_", []))
        if not REQUIRED_FEATURES.issubset(feature_order):
            raise RiskSurfaceDataError("The validated model feature schema does not match the environmental grid.")
        frame = pd.DataFrame(
            [{name: row[name] for name in feature_order} for row in valid_rows],
            columns=feature_order,
        )
        probabilities = model.predict_proba(frame)
        if len(probabilities) != len(valid_features):
            raise RiskSurfaceDataError("The model returned a different number of predictions than input grid cells.")
        classes = list(model.classes_)
        if 1 not in classes:
            raise RiskSurfaceDataError("The validated model does not expose a flood probability class.")
        class_index = classes.index(1)
        generated_at = prediction_timestamp or datetime.now(timezone.utc).isoformat(timespec="seconds")
        for feature, prediction in zip(valid_features, probabilities):
            probability = float(prediction[class_index])
            category = classify_probability(probability)
            if category == "unknown":
                output_features.append(_unknown_feature(feature, "The model returned an invalid probability."))
                continue
            properties = dict(feature["properties"])
            properties.update({
                "risk_category": category,
                "flood_probability": probability,
                "missing_data_status": None,
                "prediction_timestamp": generated_at,
                "model_version": model_status.get("model_version"),
                "thresholds_status": "PROVISIONAL_REQUIRES_CALIBRATION",
            })
            output_features.append({**feature, "properties": properties})

    category_counts = {name: 0 for name in RISK_THRESHOLDS}
    category_counts["unknown"] = 0
    for feature in output_features:
        category = feature["properties"].get("risk_category", "unknown")
        category_counts[category if category in category_counts else "unknown"] += 1

    total_features = len(output_features)
    prediction_count = total_features - category_counts["unknown"]
    status = "AVAILABLE" if prediction_count else (
        "MODEL_UNAVAILABLE" if not model_status.get("available") else "NO_VALID_FEATURES"
    )
    return {
        "type": "FeatureCollection",
        "status": status,
        "message": (
            None if prediction_count else
            "Current flood prediction is unavailable; areas without verified model output remain unknown."
        ),
        "features": output_features,
        "summary": category_counts,
        "total_units": total_features,
        "assessed_units": prediction_count,
        "data_coverage": prediction_count / total_features if total_features else 0,
        "data_source": metadata["data_source"],
        "data_timestamp": metadata["data_timestamp"],
        "feature_sources": sources,
        "spatial_crs": "EPSG:4326",
        "model_status": model_status,
        "model_version": model_status.get("model_version"),
        "prediction_timestamp": (
            prediction_timestamp or datetime.now(timezone.utc).isoformat(timespec="seconds")
        ) if prediction_count else None,
        "risk_thresholds": RISK_THRESHOLDS,
        "thresholds_status": "PROVISIONAL_REQUIRES_CALIBRATION",
        "operational_use": False,
    }
