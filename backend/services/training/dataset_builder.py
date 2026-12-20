import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
TRAINING_CSV = PROJECT_ROOT / "data" / "processed" / "training_observations.csv"
TRAINING_SUMMARY = PROJECT_ROOT / "data" / "metadata" / "training_data_summary.json"

COMMON_COLUMNS = [
    "latitude", "longitude", "observation_timestamp", "rainfall_mm",
    "rainfall_previous_24h_mm", "rainfall_previous_72h_mm",
    "forecast_rainfall_next_24h_mm", "elevation_m", "slope_degrees",
    "river_distance_m", "river_discharge_m3s", "land_cover_class",
    "flood_label", "flood_event_id", "label_source",
    "label_observation_timestamp",
]


def load_training_data():
    if not TRAINING_CSV.exists():
        return None, "Training data file is unavailable: data/processed/training_observations.csv"
    try:
        frame = pd.read_csv(TRAINING_CSV)
    except Exception as error:
        return None, f"Training data could not be read: {error}"
    return frame, None


def prepare_training_summary(workflow="both"):
    frame, error = load_training_data()
    if error:
        result = {
            "available": False,
            "reason": error,
            "total_observations": 0,
            "verified_flood_labels": 0,
            "verified_non_flood_labels": 0,
            "unknown_labels": 0,
            "workflow": workflow,
        }
        return result
    if "flood_label" not in frame.columns:
        result = {"available": False, "reason": "flood_label column is missing", "total_observations": len(frame)}
        return result
    labels = frame["flood_label"].astype(str).str.strip().str.lower()
    result = {
        "available": True,
        "total_observations": len(frame),
        "verified_flood_labels": int(labels.isin(["1", "true", "flood"]).sum()),
        "verified_non_flood_labels": int(labels.isin(["0", "false", "no_flood", "non_flood"]).sum()),
        "unknown_labels": int(labels.isin(["", "unknown", "nan", "none"]).sum()),
        "workflow": workflow,
    }
    return result


def save_training_summary():
    TRAINING_SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    summary = prepare_training_summary()
    TRAINING_SUMMARY.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
