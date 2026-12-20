from pathlib import Path

import joblib


PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_DIR = PROJECT_ROOT / "backend" / "models"
LEGACY_MODEL_DIR = PROJECT_ROOT / "models"


def model_path(workflow):
    return MODEL_DIR / f"{workflow}_model.joblib"


def load_model(workflow):
    path = model_path(workflow)
    if not path.exists():
        legacy_path = LEGACY_MODEL_DIR / f"{workflow}_model.joblib"
        if legacy_path.exists():
            path = legacy_path
    if not path.exists():
        return None, f"No trained {workflow} model is available"
    try:
        return joblib.load(path), None
    except Exception as error:
        return None, f"Model could not be loaded: {error}"
