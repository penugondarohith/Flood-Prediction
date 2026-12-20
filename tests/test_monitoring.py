from datetime import datetime, timezone

import pytest

from backend.app import create_app
from backend.services.monitoring_store import MonitoringStore


@pytest.fixture()
def app(tmp_path):
    return create_app("production", {
        "TESTING": True,
        "MONITORING_DATABASE_PATH": str(tmp_path / "monitoring.sqlite3"),
        "MONITORING_API_TOKEN": "test-monitor-token",
        "MONITORING_ENABLE_SCHEDULER": False,
    })


@pytest.fixture()
def client(app):
    return app.test_client()


def _headers():
    return {"X-Monitoring-Token": "test-monitor-token"}


def _create_location(client, **changes):
    payload = {
        "name": "Test station",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "state": "Delhi",
        "district": "New Delhi",
    }
    payload.update(changes)
    return client.post("/api/monitoring/locations", json=payload, headers=_headers())


def test_location_management_requires_token_and_rejects_duplicate_coordinates(client):
    unauthorized = client.post("/api/monitoring/locations", json={
        "name": "No auth",
        "latitude": 28.6,
        "longitude": 77.2,
    })
    assert unauthorized.status_code == 401

    created = _create_location(client)
    assert created.status_code == 201
    duplicate = _create_location(client, name="Same rounded point", latitude=28.6139001)
    assert duplicate.status_code == 409


def test_production_write_actions_require_configured_operator_token(tmp_path):
    app = create_app("production", {
        "MONITORING_DATABASE_PATH": str(tmp_path / "production.sqlite3"),
        "MONITORING_API_TOKEN": "",
        "TESTING": False,
    })
    response = app.test_client().post("/api/monitoring/locations", json={
        "name": "Blocked write",
        "latitude": 28.6,
        "longitude": 77.2,
    })
    assert response.status_code == 503
    assert "MONITORING_API_TOKEN" in response.get_json()["error"]


@pytest.mark.parametrize("latitude,longitude", [(45, 80), (20, 120), (float("nan"), 80)])
def test_location_management_rejects_out_of_scope_coordinates(client, latitude, longitude):
    response = _create_location(client, latitude=latitude, longitude=longitude)
    assert response.status_code == 400


def test_monitoring_status_and_history_validate_empty_database(client):
    status = client.get("/api/monitoring/status")
    assert status.status_code == 200
    assert status.get_json()["status"]["active_locations"] == 0
    assert status.get_json()["scheduler"]["enabled"] is False
    phase_status = client.get("/api/system-status").get_json()
    assert phase_status["phase"] == 5
    assert phase_status["modules"]["persistentEnvironmentalMonitoring"] == "implemented"

    location_id = _create_location(client).get_json()["location"]["id"]
    invalid_history = client.get(f"/api/monitoring/locations/{location_id}/history?start=not-a-date")
    assert invalid_history.status_code == 400
    invalid_limit = client.get(f"/api/monitoring/locations/{location_id}/history?limit=invalid")
    assert invalid_limit.status_code == 400


def test_removed_location_can_be_reactivated_and_history_is_retained(client, app):
    location_id = _create_location(client).get_json()["location"]["id"]
    store = MonitoringStore(app.config["MONITORING_DATABASE_PATH"])
    store.insert_observations(location_id, "open-meteo-forecast", [{
        "variable_name": "precipitation_mm",
        "value": 2.5,
        "unit": "mm",
        "observation_timestamp": "2025-01-01T00:00:00+00:00",
        "retrieval_timestamp": "2025-01-01T00:05:00+00:00",
        "data_kind": "current_model_estimate",
        "data_quality": "provider estimate",
    }])

    removed = client.delete(f"/api/monitoring/locations/{location_id}", headers=_headers())
    assert removed.status_code == 200
    history = client.get(f"/api/monitoring/locations/{location_id}/history")
    assert history.status_code == 200
    assert history.get_json()["location_active"] is False
    assert len(history.get_json()["records"]) == 1

    reactivated = _create_location(client, name="Reactivated station")
    assert reactivated.status_code == 201
    assert reactivated.get_json()["location"]["id"] == location_id
    assert len(client.get(f"/api/monitoring/locations/{location_id}/history").get_json()["records"]) == 1


def test_refresh_persists_provider_values_and_keeps_model_risk_unavailable(app, client, monkeypatch):
    location_response = _create_location(client)
    location_id = location_response.get_json()["location"]["id"]
    current_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    day = datetime.now(timezone.utc).date().isoformat()

    def fake_weather(*_):
        return {
            "ok": True,
            "source": "https://api.open-meteo.com/v1/forecast",
            "data": {
                "utc_offset_seconds": 0,
                "current": {
                    "time": current_time,
                    "interval": 900,
                    "precipitation": 1.2,
                    "relative_humidity_2m": 75,
                    "temperature_2m": 28,
                    "wind_speed_10m": 10,
                },
                "current_units": {
                    "precipitation": "mm",
                    "relative_humidity_2m": "%",
                    "temperature_2m": "°C",
                    "wind_speed_10m": "km/h",
                },
                "hourly": {
                    "time": [current_time],
                    "precipitation": [0.2],
                    "rain": [0.1],
                    "soil_moisture_0_to_7cm": [0.25],
                },
                "hourly_units": {
                    "precipitation": "mm",
                    "rain": "mm",
                    "soil_moisture_0_to_7cm": "m³/m³",
                },
                "daily": {
                    "time": [day],
                    "rain_sum": [4.5],
                    "precipitation_sum": [5.0],
                },
                "daily_units": {"rain_sum": "mm", "precipitation_sum": "mm"},
            },
        }

    def fake_discharge(*_):
        return {
            "ok": True,
            "source": "https://flood-api.open-meteo.com/v1/flood",
            "data": {
                "utc_offset_seconds": 0,
                "daily": {"time": [day], "river_discharge": [12.4]},
                "daily_units": {"river_discharge": "m³/s"},
            },
        }

    from backend.services import monitoring_collector

    monkeypatch.setattr(monitoring_collector, "collect_current_forecast", fake_weather)
    monkeypatch.setattr(monitoring_collector, "collect_river_discharge", fake_discharge)
    refresh = client.post(
        f"/api/monitoring/locations/{location_id}/refresh",
        headers=_headers(),
    )
    assert refresh.status_code == 200
    assert refresh.get_json()["records_saved"] >= 5

    history = client.get(f"/api/monitoring/locations/{location_id}/history")
    records = history.get_json()["records"]
    assert any(row["variable_name"] == "precipitation_mm" for row in records)
    assert any(row["data_kind"] == "forecast_calendar_day" for row in records)
    assert any(row["data_kind"] == "modelled_discharge_forecast" for row in records)
    assert all(row["source_id"] for row in records)

    unavailable = client.post(
        "/api/monitoring/risk-assessment",
        json={"location_id": location_id},
        headers=_headers(),
    )
    assert unavailable.status_code == 409
    assert unavailable.get_json()["risk_assessment"] is None
    assert unavailable.get_json()["missing_requirements"]
    assert MonitoringStore(app.config["MONITORING_DATABASE_PATH"]).risk_assessments() == []


def test_refresh_provider_failure_is_reported_and_alerted(client, monkeypatch):
    location_id = _create_location(client).get_json()["location"]["id"]

    from backend.services import monitoring_collector

    monkeypatch.setattr(
        monitoring_collector,
        "collect_current_forecast",
        lambda *_: {"ok": False, "error": "provider unavailable", "source": "forecast"},
    )
    monkeypatch.setattr(
        monitoring_collector,
        "collect_river_discharge",
        lambda *_: {"ok": False, "error": "provider unavailable", "source": "flood"},
    )
    response = client.post(
        f"/api/monitoring/locations/{location_id}/refresh",
        headers=_headers(),
    )
    assert response.status_code == 502
    assert response.get_json()["status"] == "FAILURE"

    alerts = client.get("/api/monitoring/alerts")
    assert any(alert["alert_category"] == "provider_failure" for alert in alerts.get_json()["alerts"])


def test_risk_endpoint_requires_valid_model_before_accepting_prediction(client):
    for path in ("/api/monitoring/risk-assessment", "/api/flood/risk-assessment"):
        response = client.post(path, json={"location_id": 1})
        assert response.status_code == 409
        assert response.get_json()["status"] == "MODEL_UNAVAILABLE"


def test_configured_rainfall_estimate_alert_is_labelled_advisory(app, client, monkeypatch):
    location_id = _create_location(client).get_json()["location"]["id"]
    app.config["MONITORING_HEAVY_RAINFALL_ALERT_MM_PER_HOUR"] = "0.1"
    current_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    from backend.services import monitoring_collector

    monkeypatch.setattr(monitoring_collector, "collect_current_forecast", lambda *_: {
        "ok": True,
        "source": "forecast",
        "data": {
            "utc_offset_seconds": 0,
            "current": {"time": current_time, "precipitation": 0, "interval": 900},
            "current_units": {"precipitation": "mm"},
            "hourly": {
                "time": [current_time],
                "precipitation": [0.2],
                "rain": [0.2],
                "soil_moisture_0_to_7cm": [0.3],
            },
            "hourly_units": {"precipitation": "mm", "rain": "mm", "soil_moisture_0_to_7cm": "m³/m³"},
            "daily": {"time": [], "rain_sum": [], "precipitation_sum": []},
            "daily_units": {},
        },
    })
    monkeypatch.setattr(monitoring_collector, "collect_river_discharge", lambda *_: {
        "ok": True,
        "source": "flood",
        "data": {"utc_offset_seconds": 0, "daily": {"time": [], "river_discharge": []}, "daily_units": {}},
    })

    response = client.post(
        f"/api/monitoring/locations/{location_id}/refresh",
        headers=_headers(),
    )
    assert response.status_code == 200
    alerts = client.get("/api/monitoring/alerts").get_json()["alerts"]
    rainfall_alert = next(alert for alert in alerts if alert["alert_category"] == "heavy_rainfall_estimate")
    assert "not a flood prediction or official warning" in rainfall_alert["explanation"]
    assert rainfall_alert["source_id"] == "open-meteo-forecast"


def test_monitoring_store_rejects_nonfinite_values_and_scheduler_leases_are_exclusive(app):
    store = MonitoringStore(app.config["MONITORING_DATABASE_PATH"])
    location = store.add_location("Lease test", 28.6, 77.2)
    with pytest.raises(ValueError, match="finite"):
        store.insert_observations(location["id"], "test-source", [{
            "variable_name": "rainfall_mm",
            "value": float("nan"),
            "observation_timestamp": "2025-01-01T00:00:00+00:00",
            "data_kind": "test",
        }])

    now = "2025-01-01T00:00:00+00:00"
    lease_until = "2025-01-01T00:05:00+00:00"
    assert store.claim_scheduled_run(now, lease_until)
    assert not store.claim_scheduled_run(now, lease_until)
    store.finish_scheduled_run("2025-01-01T00:15:00+00:00")
    assert not store.claim_scheduled_run("2025-01-01T00:14:00+00:00", lease_until)
    assert store.claim_scheduled_run("2025-01-01T00:15:00+00:00", lease_until)
