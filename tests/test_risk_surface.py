import json
from datetime import datetime, timezone

import numpy as np
import pytest

from backend.services.dashboard_data import REQUIRED_FEATURES
from backend.services.risk_categories import classify_probability
from backend.services import risk_surface


def _feature(index):
    properties = {
        "cell_id": f"cell-{index}",
        "state": "Delhi",
        "district": "New Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "rainfall_mm": 1.0,
        "rainfall_previous_24h_mm": 2.0,
        "rainfall_previous_72h_mm": 3.0,
        "forecast_rainfall_next_24h_mm": 4.0,
        "elevation_m": 200.0,
        "slope_degrees": 3.0,
        "river_distance_m": 100.0,
        "river_discharge_m3s": 10.0,
        "land_cover_class": "built-up",
    }
    return {
        "type": "Feature",
        "id": f"cell-{index}",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[77, 28], [77.1, 28], [77.1, 28.1], [77, 28.1], [77, 28]]],
        },
        "properties": properties,
    }


def _write_grid(path, feature_count=1):
    path.write_text(json.dumps({
        "type": "FeatureCollection",
        "metadata": {
            "spatial_crs": "EPSG:4326",
            "data_source": "Verified environmental input sources",
            "data_timestamp": datetime.now(timezone.utc).isoformat(),
            "feature_sources": {name: "verified test fixture source" for name in REQUIRED_FEATURES},
        },
        "features": [_feature(index) for index in range(feature_count)],
    }), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("probability", "category"),
    [
        (1.0, "high"),
        (0.75, "high"),
        (0.749, "medium"),
        (0.5, "medium"),
        (0.499, "low"),
        (0.25, "low"),
        (0.249, "no_significant_risk"),
        (0.0, "no_significant_risk"),
        (float("nan"), "unknown"),
        (-0.1, "unknown"),
        (1.1, "unknown"),
    ],
)
def test_probability_thresholds(probability, category):
    assert classify_probability(probability) == category


def test_risk_surface_keeps_complete_cells_unknown_without_a_validated_model(tmp_path, monkeypatch):
    path = _write_grid(tmp_path / "features.geojson")
    monkeypatch.setattr(
        risk_surface,
        "load_model",
        lambda _workflow: pytest.fail("Model loader must not run when model validation fails."),
    )

    result = risk_surface.build_risk_surface(
        path,
        {"available": False, "model_version": None},
    )

    assert result["status"] == "MODEL_UNAVAILABLE"
    assert result["summary"]["unknown"] == 1
    assert result["features"][0]["properties"]["risk_category"] == "unknown"
    assert result["features"][0]["properties"]["flood_probability"] is None


def test_risk_surface_uses_validated_model_probabilities_and_thresholds(tmp_path, monkeypatch):
    path = _write_grid(tmp_path / "features.geojson", feature_count=4)
    feature_names = sorted(REQUIRED_FEATURES)

    class Preprocessor:
        feature_names_in_ = np.array(feature_names)

    class Model:
        named_steps = {"preprocessor": Preprocessor()}
        classes_ = np.array([0, 1])

        def predict_proba(self, frame):
            assert list(frame.columns) == feature_names
            return np.array([[1 - probability, probability] for probability in (0.75, 0.5, 0.25, 0.249)])

    monkeypatch.setattr(risk_surface, "load_model", lambda _workflow: (Model(), None))

    result = risk_surface.build_risk_surface(
        path,
        {"available": True, "model_version": "validated-model"},
        prediction_timestamp="2025-01-02T00:00:00Z",
    )

    assert result["status"] == "AVAILABLE"
    assert result["summary"] == {
        "high": 1,
        "medium": 1,
        "low": 1,
        "no_significant_risk": 1,
        "unknown": 0,
    }
    assert [feature["properties"]["risk_category"] for feature in result["features"]] == [
        "high", "medium", "low", "no_significant_risk",
    ]
    assert result["thresholds_status"] == "PROVISIONAL_REQUIRES_CALIBRATION"
    assert result["operational_use"] is False


def test_missing_environmental_inputs_remain_unknown(tmp_path, monkeypatch):
    path = _write_grid(tmp_path / "features.geojson")
    collection = json.loads(path.read_text(encoding="utf-8"))
    del collection["features"][0]["properties"]["rainfall_mm"]
    path.write_text(json.dumps(collection), encoding="utf-8")
    monkeypatch.setattr(
        risk_surface,
        "load_model",
        lambda _workflow: pytest.fail("Incomplete cells must not be sent to the model."),
    )

    result = risk_surface.build_risk_surface(path, {"available": True, "model_version": "validated-model"})

    assert result["status"] == "NO_VALID_FEATURES"
    assert result["data_coverage"] == 0
    assert result["features"][0]["properties"]["risk_category"] == "unknown"
    assert result["features"][0]["properties"]["flood_probability"] is None


def test_feature_grid_requires_source_timestamp_and_wgs84(tmp_path):
    path = _write_grid(tmp_path / "features.geojson")
    collection = json.loads(path.read_text(encoding="utf-8"))
    collection["metadata"]["spatial_crs"] = "EPSG:3857"
    path.write_text(json.dumps(collection), encoding="utf-8")

    with pytest.raises(risk_surface.RiskSurfaceDataError, match="EPSG:4326"):
        risk_surface.build_risk_surface(path, {"available": False})


def test_stale_feature_grid_is_rejected(tmp_path):
    path = _write_grid(tmp_path / "features.geojson")
    collection = json.loads(path.read_text(encoding="utf-8"))
    collection["metadata"]["data_timestamp"] = "2020-01-01T00:00:00Z"
    path.write_text(json.dumps(collection), encoding="utf-8")

    with pytest.raises(risk_surface.RiskSurfaceDataError, match="stale or in the future"):
        risk_surface.build_risk_surface(path, {"available": False})


def test_invalid_polygon_is_reported_instead_of_silently_dropped(tmp_path):
    path = _write_grid(tmp_path / "features.geojson")
    collection = json.loads(path.read_text(encoding="utf-8"))
    collection["features"][0]["geometry"] = {"type": "Point", "coordinates": [77.2, 28.6]}
    path.write_text(json.dumps(collection), encoding="utf-8")

    with pytest.raises(risk_surface.RiskSurfaceDataError, match="invalid India-bounded polygon geometry"):
        risk_surface.build_risk_surface(path, {"available": False})


def test_missing_feature_grid_reports_unavailable(tmp_path):
    result = risk_surface.build_risk_surface(
        tmp_path / "missing.geojson",
        {"available": False, "model_version": None},
    )

    assert result["status"] == "FEATURE_GRID_UNAVAILABLE"
    assert result["features"] == []
