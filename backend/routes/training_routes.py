from flask import Blueprint, jsonify

try:
    from ..services.training.dataset_builder import save_training_summary
    from ..services.training.model_trainer import train_verified_model
except ImportError:
    from services.training.dataset_builder import save_training_summary
    from services.training.model_trainer import train_verified_model

training_blueprint = Blueprint("training", __name__, url_prefix="/api")


@training_blueprint.get("/training-data/summary")
def training_data_summary():
    return jsonify(save_training_summary())


@training_blueprint.post("/training/prepare")
def prepare_training():
    summary = save_training_summary()
    if not summary.get("available"):
        return jsonify({"status": "BLOCKED", "reason": summary["reason"], "summary": summary}), 409
    return jsonify({"status": "READY_FOR_VALIDATION", "summary": summary})


@training_blueprint.post("/training/current-flood")
def train_current():
    result = train_verified_model("current_flood")
    if not result["ok"]:
        return jsonify({"status": "NOT_TRAINED", **result}), 409
    return jsonify({"status": "TRAINED", **result})


@training_blueprint.post("/training/future-flood")
def train_future():
    result = train_verified_model("future_flood")
    if not result["ok"]:
        return jsonify({"status": "NOT_TRAINED", **result}), 409
    return jsonify({"status": "TRAINED", **result})
