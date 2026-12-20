import json
import hashlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from .dataset_builder import load_training_data
from .model_registry import model_path


FEATURE_COLUMNS = [
    "latitude", "longitude", "rainfall_mm", "rainfall_previous_24h_mm",
    "rainfall_previous_72h_mm", "forecast_rainfall_next_24h_mm",
    "elevation_m", "slope_degrees", "river_distance_m",
    "river_discharge_m3s", "land_cover_class",
]


def train_verified_model(workflow):
    frame, error = load_training_data()
    if error:
        return {"ok": False, "error": error}
    if "flood_label" not in frame.columns:
        return {"ok": False, "error": "flood_label column is missing"}
    required_provenance = {
        "observation_timestamp",
        "label_source",
        "label_observation_timestamp",
        "latitude",
        "longitude",
    }
    missing_provenance = sorted(required_provenance - set(frame.columns))
    if missing_provenance:
        return {
            "ok": False,
            "error": "Training data is missing required provenance columns",
            "missing_columns": missing_provenance,
        }
    provenance_missing = frame[list(required_provenance)].isna().any(axis=1)
    if provenance_missing.any():
        return {
            "ok": False,
            "error": "Training observations contain missing provenance",
            "invalid_observation_count": int(provenance_missing.sum()),
        }

    labels = frame["flood_label"].astype(str).str.strip().str.lower()
    mapping = {
        "1": 1, "true": 1, "flood": 1,
        "0": 0, "false": 0, "no_flood": 0, "non_flood": 0,
    }
    y = labels.map(mapping)
    known = y.notna()
    frame = frame.loc[known].copy()
    y = y.loc[known].astype(int)
    if len(frame) < 20 or y.nunique() < 2:
        return {
            "ok": False,
            "error": "Insufficient verified training observations",
            "total_verified_observations": len(frame),
            "verified_flood_labels": int(y.eq(1).sum()),
            "verified_non_flood_labels": int(y.eq(0).sum()),
        }
    if y.eq(1).sum() < 5 or y.eq(0).sum() < 5:
        return {
            "ok": False,
            "error": "At least five verified observations in each label class are required",
            "verified_flood_labels": int(y.eq(1).sum()),
            "verified_non_flood_labels": int(y.eq(0).sum()),
        }

    available_features = [column for column in FEATURE_COLUMNS if column in frame.columns]
    X = frame[available_features]
    numeric = [column for column in available_features if pd.api.types.is_numeric_dtype(X[column])]
    categorical = [column for column in available_features if column not in numeric]
    transformers = []
    if numeric:
        transformers.append(("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]), numeric))
    if categorical:
        transformers.append(("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]), categorical))

    preprocessor = ColumnTransformer(transformers)
    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", RandomForestClassifier(
            n_estimators=300,
            random_state=42,
            class_weight="balanced",
        )),
    ])
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y,
    )
    model.fit(X_train, y_train)
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    cm = confusion_matrix(y_test, predictions).tolist()

    model_path(workflow).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path(workflow))
    feature_schema_path = model_path(workflow).parent / "feature_schema.json"
    feature_schema_path.write_text(json.dumps({
        "feature_names": available_features,
        "target": "flood_label",
        "workflow": workflow,
        "spatial_crs": "EPSG:4326",
    }, indent=2) + "\n")
    joblib.dump(model.named_steps["preprocessor"], model_path(workflow).parent / "feature_scaler.joblib")

    xgb_model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="binary:logistic",
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        )),
    ])
    xgb_model.fit(X_train, y_train)
    xgb_probabilities = xgb_model.predict_proba(X_test)[:, 1]
    xgb_predictions = (xgb_probabilities >= 0.5).astype(int)
    xgb_path = model_path(workflow).with_name(f"{workflow}_xgboost.joblib")
    joblib.dump(xgb_model, xgb_path)

    xgb_evaluation = {
        "accuracy": float(accuracy_score(y_test, xgb_predictions)),
        "precision": float(precision_score(y_test, xgb_predictions, zero_division=0)),
        "recall": float(recall_score(y_test, xgb_predictions, zero_division=0)),
        "f1": float(f1_score(y_test, xgb_predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, xgb_probabilities)) if len(np.unique(y_test)) == 2 else None,
        "confusion_matrix": confusion_matrix(y_test, xgb_predictions).tolist(),
    }
    evaluation = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1": float(f1_score(y_test, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)) if len(np.unique(y_test)) == 2 else None,
        "confusion_matrix": cm,
    }
    artifact_hash = hashlib.sha256(model_path(workflow).read_bytes()).hexdigest()
    metadata = {
        "model_version": f"{workflow}-unvalidated-random-split",
        "verified_binary_labels": True,
        "verified_flood_labels": int(y.eq(1).sum()),
        "verified_non_flood_labels": int(y.eq(0).sum()),
        "label_definition": (
            "flood within next 24 hours after prediction timestamp"
            if workflow == "future_flood"
            else "verified flood at observation timestamp"
        ),
        "spatial_temporal_validation": {
            "spatial_split": False,
            "temporal_split": False,
        },
        "validation_metrics": evaluation,
        "feature_names": available_features,
        "sha256": artifact_hash,
        "risk_thresholds": None,
    }
    (model_path(workflow).parent / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n"
    )
    return {
        "ok": True,
        "workflow": workflow,
        "model": str(model_path(workflow)),
        "evaluation": {
            "accuracy": float(accuracy_score(y_test, predictions)),
            "precision": float(precision_score(y_test, predictions, zero_division=0)),
            "recall": float(recall_score(y_test, predictions, zero_division=0)),
            "f1": float(f1_score(y_test, predictions, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, probabilities)) if len(np.unique(y_test)) == 2 else None,
            "confusion_matrix": cm,
        },
        "xgboost_evaluation": xgb_evaluation,
        "xgboost_model": str(xgb_path),
        "verified_observations": len(frame),
        "verified_flood_labels": int(y.eq(1).sum()),
        "verified_non_flood_labels": int(y.eq(0).sum()),
    }
