import hashlib
import json
import math
from pathlib import Path

import joblib
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
EVENTS_CSV = PROJECT_ROOT / "data" / "processed" / "flood_events.csv"
INVENTORY_JSON = PROJECT_ROOT / "data" / "metadata" / "dataset_inventory.json"
TRAINING_CSV = PROJECT_ROOT / "data" / "processed" / "training_observations.csv"
MODEL_DIR = PROJECT_ROOT / "backend" / "models"
LEGACY_MODEL_DIR = PROJECT_ROOT / "models"
REQUIRED_FEATURES = {
    "latitude", "longitude", "rainfall_mm", "rainfall_previous_24h_mm",
    "rainfall_previous_72h_mm", "forecast_rainfall_next_24h_mm",
    "elevation_m", "slope_degrees", "river_distance_m",
    "river_discharge_m3s", "land_cover_class",
}


def _read_events():
    if not EVENTS_CSV.exists():
        return []
    try:
        frame = pd.read_csv(EVENTS_CSV)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        return []
    required = {"latitude", "longitude", "event_date", "label_source"}
    if not required.issubset(frame.columns):
        return []
    frame = frame.dropna(subset=list(required))
    records = []
    for row in frame.to_dict(orient="records"):
        try:
            latitude = float(row["latitude"])
            longitude = float(row["longitude"])
        except (TypeError, ValueError):
            continue
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            continue
        def as_text(value):
            return "" if pd.isna(value) else str(value)

        records.append({
            "latitude": latitude,
            "longitude": longitude,
            "event_date": as_text(row["event_date"]),
            "event_id": as_text(row.get("event_id", "")),
            "state": as_text(row.get("state", "")),
            "district": as_text(row.get("district", "")),
            "label_source": as_text(row["label_source"]),
            "observation_date": as_text(row.get("observation_date", "")),
        })
    return records


def _read_inventory():
    try:
        payload = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return payload if isinstance(payload, list) else payload.get("datasets", [])


def get_model_status(workflow="current_flood"):
    model_path = MODEL_DIR / f"{workflow}_model.joblib"
    if not model_path.is_file():
        legacy_model_path = LEGACY_MODEL_DIR / f"{workflow}_model.joblib"
        if legacy_model_path.is_file():
            model_path = legacy_model_path
    metadata_path = MODEL_DIR / "model_metadata.json"
    if not metadata_path.is_file() and MODEL_DIR != LEGACY_MODEL_DIR:
        legacy_metadata_path = LEGACY_MODEL_DIR / f"{workflow}_model_metadata.json"
        if legacy_metadata_path.is_file():
            metadata_path = legacy_metadata_path
    missing = []

    if not model_path.is_file():
        missing.append("Trained model artifact is missing.")
    if not metadata_path.is_file():
        missing.append("Model metadata and validation report are missing.")
    if not TRAINING_CSV.is_file():
        missing.append("Training observations with verified labels are missing.")
        missing.append("Training data feature and label-provenance schema is unavailable.")
    else:
        try:
            training = pd.read_csv(TRAINING_CSV)
            required_columns = REQUIRED_FEATURES | {
                "observation_timestamp", "flood_label", "label_source",
                "label_observation_timestamp",
            }
            if not required_columns.issubset(training.columns):
                missing.append("Training data does not contain the full feature and label-provenance schema.")
            else:
                labels = training["flood_label"].astype(str).str.strip().str.lower()
                supported = {"1", "0", "true", "false", "flood", "non_flood", "no_flood"}
                if not labels.isin(supported).all():
                    missing.append("Training data contains unknown or unsupported labels.")
                sources = training["label_source"].fillna("").astype(str).str.strip()
                label_dates = training["label_observation_timestamp"].fillna("").astype(str).str.strip()
                if sources.eq("").any() or label_dates.eq("").any():
                    missing.append("Training labels are missing source or observation timestamp provenance.")
                observation_times = pd.to_datetime(training["observation_timestamp"], errors="coerce", utc=True)
                outcome_times = pd.to_datetime(training["label_observation_timestamp"], errors="coerce", utc=True)
                if observation_times.isna().any() or outcome_times.isna().any():
                    missing.append("Training observation or label timestamps are invalid.")
                positives = labels.isin({"1", "true", "flood"}).sum()
                negatives = labels.isin({"0", "false", "non_flood", "no_flood"}).sum()
                if positives < 1 or negatives < 1:
                    missing.append("Training data must include both verified flood and confirmed non-flood labels.")
                if workflow == "future_flood":
                    if "outcome_window_complete" not in training.columns:
                        missing.append("Future non-flood labels lack complete 24-hour outcome-window evidence.")
                    else:
                        complete = training["outcome_window_complete"].astype(str).str.strip().str.lower().isin({"true", "1"})
                        negative = labels.isin({"0", "false", "non_flood", "no_flood"})
                        if not complete[negative].all():
                            missing.append("Future non-flood labels do not establish a complete 24-hour outcome window.")
                    if not observation_times.isna().any() and not outcome_times.isna().any():
                        positive = labels.isin({"1", "true", "flood"})
                        within_window = outcome_times.gt(observation_times) & outcome_times.le(
                            observation_times + pd.Timedelta(hours=24)
                        )
                        if not within_window[positive].all():
                            missing.append("Future flood labels fall outside the 24-hour prediction window.")
                        negative = labels.isin({"0", "false", "non_flood", "no_flood"})
                        complete_time_window = outcome_times.ge(
                            observation_times + pd.Timedelta(hours=24)
                        )
                        if not complete_time_window[negative].all():
                            missing.append("Future non-flood labels do not span the complete 24-hour prediction window.")
        except (OSError, pd.errors.ParserError, UnicodeDecodeError):
            missing.append("Training data could not be validated.")

    metadata = {}
    if metadata_path.is_file():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if not isinstance(metadata, dict):
                metadata = {}
                missing.append("Model metadata must be a JSON object.")
        except (OSError, json.JSONDecodeError):
            missing.append("Model metadata is not valid JSON.")
    if not metadata:
        missing.extend([
            "Verified binary flood/non-flood label provenance is not confirmed.",
            "Model label definition is not documented for this workflow.",
            "Spatial and temporal validation evidence is missing.",
            "Documented validation metrics are missing.",
            "Model feature schema is not documented.",
            "Model version is not documented.",
            "Model artifact checksum is not documented.",
        ])

    training_counts = None
    if TRAINING_CSV.is_file():
        try:
            training = pd.read_csv(TRAINING_CSV)
            if "flood_label" in training.columns:
                labels = training["flood_label"].astype(str).str.strip().str.lower()
                training_counts = {
                    "flood": int(labels.isin({"1", "true", "flood"}).sum()),
                    "non_flood": int(labels.isin({"0", "false", "non_flood", "no_flood"}).sum()),
                }
        except (OSError, pd.errors.ParserError, UnicodeDecodeError):
            training_counts = None

    if metadata:
        if metadata.get("verified_binary_labels") is not True:
            missing.append("Verified binary flood/non-flood label provenance is not confirmed.")
        expected_label_definition = (
            "flood within next 24 hours after prediction timestamp"
            if workflow == "future_flood"
            else "verified flood at observation timestamp"
        )
        if metadata.get("label_definition") != expected_label_definition:
            missing.append("Model label definition does not match the requested workflow.")
        validation = metadata.get("spatial_temporal_validation")
        if not isinstance(validation, dict) or not validation.get("spatial_split") or not validation.get("temporal_split"):
            missing.append("Spatial and temporal validation evidence is missing.")
        metrics = metadata.get("validation_metrics")
        required_metrics = ("accuracy", "precision", "recall", "f1")
        if not isinstance(metrics, dict) or any(
            not isinstance(metrics.get(name), (int, float))
            or not math.isfinite(metrics[name])
            or not 0 <= metrics[name] <= 1
            for name in required_metrics
        ):
            missing.append("Documented validation metrics are missing.")
        feature_names = metadata.get("feature_names")
        features = set(feature_names) if isinstance(feature_names, list) else set()
        if not REQUIRED_FEATURES.issubset(features):
            missing.append("Model feature schema does not include all required flood features.")
        if not metadata.get("model_version"):
            missing.append("Model version is not documented.")
        if training_counts and (
            metadata.get("verified_flood_labels") != training_counts["flood"]
            or metadata.get("verified_non_flood_labels") != training_counts["non_flood"]
        ):
            missing.append("Model label counts do not match the current training dataset.")
        expected_hash = metadata.get("sha256")
        if model_path.is_file():
            digest = hashlib.sha256()
            with model_path.open("rb") as model_file:
                for chunk in iter(lambda: model_file.read(1024 * 1024), b""):
                    digest.update(chunk)
            actual_hash = digest.hexdigest()
            if not expected_hash or actual_hash != expected_hash:
                missing.append("Model artifact checksum is missing or does not match metadata.")

    if not missing and model_path.is_file():
        try:
            model = joblib.load(model_path)
            preprocessor = model.named_steps["preprocessor"]
            model_features = set(preprocessor.feature_names_in_)
            if not REQUIRED_FEATURES.issubset(model_features):
                missing.append("Serialized model preprocessing schema does not contain all required features.")
            if not hasattr(model, "predict_proba") or not {0, 1}.issubset(set(model.classes_)):
                missing.append("Serialized model does not support verified binary flood probabilities.")
        except Exception:
            missing.append("Model artifact could not be loaded or does not match the expected pipeline.")

    return {
        "workflow": workflow,
        "available": not missing,
        "model_version": metadata.get("model_version"),
        "model_path": str(model_path.name) if model_path.is_file() else None,
        "validation_metrics": metadata.get("validation_metrics"),
        "verified_flood_labels": metadata.get("verified_flood_labels"),
        "verified_non_flood_labels": metadata.get("verified_non_flood_labels"),
        "missing_requirements": missing,
        "prediction_message": (
            None if not missing else
            "Flood prediction is currently unavailable. A verified Phase 3 model and validated training data are required."
        ),
    }


def get_dashboard_overview():
    events = _read_events()
    inventory = _read_inventory()
    training_status = get_model_status("current_flood")
    try:
        training = pd.read_csv(TRAINING_CSV) if TRAINING_CSV.is_file() else pd.DataFrame()
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        training = pd.DataFrame()
    return {
        "monitored_locations": int(
            training[["latitude", "longitude"]].drop_duplicates().shape[0]
            if {"latitude", "longitude"}.issubset(training.columns) else 0
        ),
        "historical_flood_events": len({event["event_id"] for event in events if event["event_id"]}) or len(events),
        "current_risk_classifications": 0,
        "high_risk_regions": [],
        "latest_environmental_observations": [],
        "model_validation_status": "VALIDATED" if training_status["available"] else "UNAVAILABLE",
        "historical_data_available": bool(events),
        "dataset_sources_identified": len(inventory),
        "historical_events_note": None if events else "No verified historical flood-event records are available.",
        "risk_note": "No current risk classifications are generated without a verified model and validated inputs.",
        "model_status": training_status,
    }


def get_historical_events(start_date=None, end_date=None, state=None, district=None):
    events = _read_events()
    if start_date:
        events = [event for event in events if event["event_date"] >= start_date]
    if end_date:
        events = [event for event in events if event["event_date"] <= end_date]
    if state:
        events = [event for event in events if event.get("state", "").casefold() == state.casefold()]
    if district:
        events = [event for event in events if event.get("district", "").casefold() == district.casefold()]
    return events
