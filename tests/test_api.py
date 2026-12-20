import json

import pytest

from backend.app import create_app


@pytest.fixture()
def client(tmp_path):
    app = create_app("production", {
        "TESTING": True,
        "MONITORING_DATABASE_PATH": str(tmp_path / "monitoring.sqlite3"),
        "CORS_ALLOWED_ORIGINS": "http://localhost:5173,https://frontend.example.vercel.app",
    })
    return app.test_client()


@pytest.mark.parametrize("path", [
    "/",
    "/api/health",
    "/api/project-info",
    "/api/datasets/summary",
    "/api/dashboard/overview",
    "/api/flood/historical",
    "/api/flood-risk/predictions",
    "/api/flood/model-status",
    "/api/monitoring/locations",
    "/api/monitoring/status",
    "/api/monitoring/sources",
    "/api/monitoring/alerts",
    "/api/monitoring/risk-assessments",
])
def test_retained_json_endpoints(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.is_json


def test_dataset_summary_reports_inventory_without_claiming_verification(client):
    response = client.get("/api/datasets/summary")
    payload = response.get_json()
    assert payload["count"] >= 0
    assert payload["verified"] >= 0
    assert "does not imply" in payload["note"]


def test_removed_duplicate_and_training_routes_are_not_registered(client):
    assert client.get("/api/flood/locations").status_code == 404
    assert client.post("/api/flood/predict", json={}).status_code == 404
    assert client.post("/api/flood/risk-assessment", json={}).status_code == 404
    assert client.get("/api/system-status").status_code == 404
    assert client.post("/api/training/prepare").status_code == 404


def test_environmental_endpoints_validate_coordinates_and_date_range(client):
    invalid_coordinates = client.get("/api/environmental-data?latitude=200&longitude=77")
    assert invalid_coordinates.status_code == 400
    assert invalid_coordinates.is_json

    missing_dates = client.get("/api/environment/historical?latitude=28.6&longitude=77.2")
    assert missing_dates.status_code == 400
    assert missing_dates.is_json


def test_history_filter_applies_verified_district(tmp_path, client, monkeypatch):
    from backend.services import dashboard_data

    event_file = tmp_path / "flood_events.csv"
    event_file.write_text(
        "latitude,longitude,event_date,label_source,state,district\n"
        "28.6,77.2,2024-07-01,official,Delhi,New Delhi\n"
        "26.1,91.7,2024-07-02,official,Assam,Kamrup\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(dashboard_data, "EVENTS_CSV", event_file)

    response = client.get("/api/flood/historical?district=Kamrup")
    assert response.status_code == 200
    assert response.get_json()["count"] == 1
    assert response.get_json()["events"][0]["district"] == "Kamrup"


def test_historical_pixel_endpoint_is_empty_without_generated_data(client, tmp_path):
    client.application.config["HISTORICAL_FLOOD_GEOJSON_PATH"] = str(
        tmp_path / "historical_flood_coordinates.geojson"
    )

    response = client.get("/api/flood-risk/historical/coordinates")

    assert response.status_code == 200
    assert response.get_json()["status"] == "NO_DATA"
    assert response.get_json()["features"] == []
    assert "No historical markers are shown" in response.get_json()["message"]


def test_current_risk_surface_reports_unavailable_without_feature_grid(client, tmp_path):
    client.application.config["FLOOD_RISK_FEATURE_GRID_GEOJSON_PATH"] = str(
        tmp_path / "current_flood_feature_grid.geojson"
    )

    response = client.get("/api/flood-risk/predictions")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "FEATURE_GRID_UNAVAILABLE"
    assert payload["features"] == []
    assert payload["data_coverage"] == 0
    assert payload["model_status"]["available"] is False


def test_historical_pixel_endpoint_returns_verified_geojson(client, tmp_path):
    feature = {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [91.7, 26.1]},
        "properties": {
            "event_id": "3977",
            "event_date": "2018-08-29",
            "event_end_date": None,
            "event_date_source_field": "system:time_start",
            "duration_days": 3,
            "clear_views_days": 2,
            "clear_percentage": 50,
            "flooded": 1,
            "jrc_perm_water": 0,
            "pixel_scale_m": 250,
            "latitude": 26.1,
            "longitude": 91.7,
            "source_dataset": "GLOBAL_FLOOD_DB/MODIS_EVENTS/V1",
            "source_url": "https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1",
            "source_license": "CC BY-NC 4.0",
            "clip_boundary_source": "geoBoundaries gbOpen India ADM1",
        },
    }
    path = tmp_path / "historical_flood_coordinates.geojson"
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": [feature]}),
        encoding="utf-8",
    )
    client.application.config["HISTORICAL_FLOOD_GEOJSON_PATH"] = str(path)

    response = client.get("/api/flood-risk/historical/coordinates")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "AVAILABLE"
    assert payload["count"] == 1
    assert payload["features"][0]["properties"]["event_id"] == "3977"
    assert payload["license"] == "CC BY-NC 4.0"


def test_prediction_validates_inputs_and_stays_gated_without_model(client):
    invalid = client.post("/api/prediction/current-flood", json={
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
    valid_but_model_missing = client.post("/api/prediction/current-flood", json=payload)
    assert valid_but_model_missing.status_code == 409
    assert valid_but_model_missing.get_json()["status"] == "MODEL_UNAVAILABLE"

    payload["latitude"] = 91
    invalid_coordinates = client.post("/api/prediction/current-flood", json=payload)
    assert invalid_coordinates.status_code == 400
    assert "WGS84" in invalid_coordinates.get_json()["error"]


def test_model_status_explains_missing_artifacts(client):
    response = client.get("/api/flood/model-status")
    assert response.status_code == 200
    status = response.get_json()["current_flood"]
    assert status["available"] is False
    assert "Trained model artifact is missing." in status["missing_requirements"]
    assert status["prediction_message"] == (
        "Flood prediction is currently unavailable. A verified Phase 3 model and validated training data are required."
    )


def test_environmental_api_failure_is_reported(client, monkeypatch):
    from backend.services.data_collection import open_meteo_collector
    import requests

    def raise_timeout(*args, **kwargs):
        raise requests.Timeout("simulated source timeout")

    monkeypatch.setattr(open_meteo_collector.requests, "get", raise_timeout)
    monkeypatch.setattr(open_meteo_collector.time, "sleep", lambda _seconds: None)
    response = client.get("/api/environmental-data?latitude=28.6&longitude=77.2")
    assert response.status_code == 502
    assert response.get_json()["status"] == "UNAVAILABLE"


def test_environmental_outbound_rate_limit_is_reported(client, monkeypatch):
    from backend.services.data_collection import open_meteo_collector

    monkeypatch.setattr(open_meteo_collector, "_MAX_OUTBOUND_REQUESTS_PER_MINUTE", 0)
    response = client.get("/api/environmental-data?latitude=35.6171&longitude=88.2234")
    assert response.status_code == 429
    assert response.get_json()["status"] == "UNAVAILABLE"


def test_cors_allows_configured_frontend_origin(client):
    response = client.get("/api/health", headers={
        "Origin": "https://frontend.example.vercel.app",
    })
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == "https://frontend.example.vercel.app"


def test_dynamic_location_routes_require_state_and_validate_missing_boundaries(client, monkeypatch):
    missing_state = client.get("/api/locations/districts")
    assert missing_state.status_code == 400

    missing_geocode = client.get("/api/locations/geocode")
    assert missing_geocode.status_code == 400

    missing_map = client.get("/api/flood-risk/map")
    assert missing_map.status_code == 400


def test_location_states_return_geometry_and_district_filtering(client, monkeypatch):
    from backend.routes import geospatial_routes

    state_features = [{
        "name": "Delhi",
        "geographic_id": "IND-ADM1-Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[77, 28], [77.5, 28], [77.5, 28.7], [77, 28.7], [77, 28]]],
        },
    }]
    districts = [{
        "name": "New Delhi",
        "state": "Delhi",
        "geographic_id": "IND-ADM2-New-Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[77.1, 28.5], [77.3, 28.5], [77.3, 28.7], [77.1, 28.7], [77.1, 28.5]]],
        },
    }]
    monkeypatch.setattr(geospatial_routes, "states", lambda: state_features)
    monkeypatch.setattr(geospatial_routes, "districts", lambda state: districts if state == "Delhi" else [])

    states_response = client.get("/api/locations/states")
    assert states_response.status_code == 200
    assert states_response.get_json()["states"][0]["geometry"]["type"] == "Polygon"

    districts_response = client.get("/api/locations/districts?state=Delhi")
    assert districts_response.status_code == 200
    assert districts_response.get_json()["districts"][0]["name"] == "New Delhi"


def test_flood_risk_map_never_fabricates_model_risk(client, monkeypatch):
    from backend.routes import geospatial_routes
    from backend.services import dashboard_data

    monkeypatch.setattr(geospatial_routes, "get_feature", lambda state, district=None: {
        "geographic_id": "IND-ADM2-New-Delhi",
        "name": district or state,
        "state": state,
        "district": district,
        "latitude": 28.6139,
        "longitude": 77.2090,
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[77.1, 28.5], [77.3, 28.5], [77.3, 28.7], [77.1, 28.7], [77.1, 28.5]]],
        },
    })
    monkeypatch.setattr(
        dashboard_data,
        "_read_events",
        lambda: [],
    )
    response = client.get("/api/flood-risk/map?state=Delhi&district=New%20Delhi")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["units"][0]["risk_category"] == "unknown"
    assert payload["overall_district_risk"] == "unknown"
    assert payload["units"][0]["probability"] is None
    assert "Open-Meteo" not in payload["data_source"]
    assert payload["units"][0]["environmental_status"] == "UNAVAILABLE"
    assert payload["summary"] == {
        "high": 0,
        "medium": 0,
        "low": 0,
        "no_significant_risk": 0,
        "historical": 0,
        "unknown": 1,
    }
