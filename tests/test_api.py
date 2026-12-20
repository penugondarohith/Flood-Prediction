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
