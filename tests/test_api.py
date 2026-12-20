import pytest

from backend.app import create_app


@pytest.fixture()
def client():
    app = create_app("production")
    app.config.update(TESTING=True)
    return app.test_client()


@pytest.mark.parametrize("path", [
    "/",
    "/api/health",
    "/api/project-info",
    "/api/datasets",
    "/api/system-status",
    "/api/datasets/status",
    "/api/datasets/summary",
    "/api/training-data/summary",
    "/api/dashboard/overview",
    "/api/flood/historical",
    "/api/flood/model-status",
    "/api/flood/locations",
])
def test_json_endpoints(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.is_json


def test_dataset_catalogue_is_inventory(client):
    response = client.get("/api/datasets")
    payload = response.get_json()
    assert payload["count"] > 0
    assert all("dataset_id" in item for item in payload["datasets"])
    assert all(item["download_status"] in {
        "IDENTIFIED", "ACCESS_REQUIRED", "DOWNLOAD_PENDING",
        "DOWNLOADED", "VERIFIED", "FAILED", "NOT_AVAILABLE",
    } for item in payload["datasets"])


def test_dataset_detail_and_missing_dataset(client):
    detail = client.get("/api/datasets/imd-rainfall")
    assert detail.status_code == 200
    assert detail.get_json()["dataset_id"] == "imd-rainfall"

    missing = client.get("/api/datasets/not-real")
    assert missing.status_code == 404
    assert missing.is_json


def test_dataset_summary_uses_inventory(client):
    response = client.get("/api/datasets/summary")
    payload = response.get_json()
    assert set(payload) == {
        "identified", "downloaded", "verified",
        "requiring_authentication", "requiring_manual_download", "failed",
    }


def test_system_status_marks_future_modules_pending(client):
    response = client.get("/api/system-status")
    modules = response.get_json()["modules"]
    assert modules["historicalFloodDetection"] == "pending"
    assert modules["futureFloodPrediction"] == "pending"
    assert modules["geospatialRiskMapping"] == "pending"


def test_environment_historical_requires_dates(client):
    response = client.get("/api/environment/historical?latitude=28.6139&longitude=77.2090")
    assert response.status_code == 400
    assert response.is_json


def test_environment_rejects_invalid_coordinates(client):
    response = client.get("/api/environment/current?latitude=200&longitude=77")
    assert response.status_code == 400
    assert response.is_json


def test_training_prepare_is_blocked_without_real_data(client):
    response = client.post("/api/training/prepare")
    assert response.status_code == 409
    assert response.get_json()["status"] == "BLOCKED"


def test_training_and_prediction_do_not_train_or_predict_without_data(client):
    for path in ("current-flood", "future-flood"):
        training = client.post(f"/api/training/{path}")
        assert training.status_code == 409
        assert training.get_json()["status"] == "NOT_TRAINED"

        prediction = client.post(
            f"/api/prediction/{path}",
            json={"latitude": 28.6139, "longitude": 77.2090},
        )
        assert prediction.status_code == 400
        assert prediction.is_json


def test_phase4_overview_reports_empty_data_without_fabrication(client):
    response = client.get("/api/dashboard/overview")
    payload = response.get_json()
    assert payload["monitored_locations"] == 0
    assert payload["historical_flood_events"] == 0
    assert payload["current_risk_classifications"] == 0
    assert payload["model_validation_status"] == "UNAVAILABLE"


def test_phase4_prediction_validates_before_model_unavailable(client):
    invalid = client.post("/api/flood/predict", json={
        "latitude": 150,
        "longitude": 77,
    })
    assert invalid.status_code == 400
    assert "missing_features" in invalid.get_json()

    payload = {
        "latitude": 28.6,
        "longitude": 77.2,
        "rainfall_mm": 1,
        "rainfall_previous_24h_mm": 1,
        "rainfall_previous_72h_mm": 3,
        "forecast_rainfall_next_24h_mm": 1,
        "elevation_m": 200,
        "slope_degrees": 3,
        "river_distance_m": 100,
        "river_discharge_m3s": 10,
        "land_cover_class": "unknown-not-verified",
    }
    valid_but_model_missing = client.post("/api/flood/predict", json=payload)
    assert valid_but_model_missing.status_code == 409
    assert valid_but_model_missing.get_json()["status"] == "MODEL_UNAVAILABLE"

    payload["latitude"] = 91
    invalid_coordinates = client.post("/api/flood/predict", json=payload)
    assert invalid_coordinates.status_code == 400
    assert "WGS84" in invalid_coordinates.get_json()["error"]


def test_historical_api_empty_and_date_filter_validation(client):
    empty = client.get("/api/flood/historical")
    assert empty.status_code == 200
    assert empty.get_json()["count"] == 0
    assert empty.get_json()["available"] is False

    invalid_date = client.get("/api/flood/historical?start_date=not-a-date")
    assert invalid_date.status_code == 400


def test_model_status_explains_missing_artifacts(client):
    response = client.get("/api/flood/model-status")
    assert response.status_code == 200
    status = response.get_json()["current_flood"]
    assert status["available"] is False
    assert "Trained model artifact is missing." in status["missing_requirements"]
    assert status["prediction_message"] == (
        "Flood prediction is currently unavailable. A verified Phase 3 model and validated training data are required."
    )


def test_environmental_data_requires_coordinates(client):
    response = client.get("/api/environmental-data")
    assert response.status_code == 400
    assert response.is_json


def test_environmental_api_failure_is_reported(client, monkeypatch):
    from backend.services.data_collection import open_meteo_collector
    import requests

    def raise_timeout(*args, **kwargs):
        raise requests.Timeout("simulated source timeout")

    monkeypatch.setattr(open_meteo_collector.requests, "get", raise_timeout)
    monkeypatch.setattr(open_meteo_collector.time, "sleep", lambda _seconds: None)
    response = client.get("/api/environment/current?latitude=28.6&longitude=77.2")
    assert response.status_code == 502
    assert response.get_json()["status"] == "UNAVAILABLE"


def test_environmental_outbound_rate_limit_is_reported(client, monkeypatch):
    from backend.services.data_collection import open_meteo_collector

    monkeypatch.setattr(open_meteo_collector, "_MAX_OUTBOUND_REQUESTS_PER_MINUTE", 0)
    response = client.get("/api/environment/current?latitude=35.6171&longitude=88.2234")
    assert response.status_code == 429
    assert response.get_json()["status"] == "UNAVAILABLE"
