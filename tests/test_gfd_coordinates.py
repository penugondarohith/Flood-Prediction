import json

import pytest

from backend.services.gfd_data import load_historical_flood_coordinates
from backend.services.gfd_data import select_map_features
from src.data_collection.extract_gfd_flood_pixels import (
    normalize_pixel_features,
    write_coordinate_outputs,
)


def _pixel_feature(longitude=91.7, latitude=26.1, flooded=1, permanent_water=0):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
        "properties": {
            "event_id": "3977",
            "event_date": "2018-08-29",
            "event_end_date": "2018-09-02",
            "event_date_source_field": "system:time_start",
            "duration": 3,
            "clear_views": 2,
            "clear_perc": 50,
            "flooded": flooded,
            "jrc_perm_water": permanent_water,
            "pixel_scale_m": 250,
        },
    }


def test_extractor_keeps_source_pixel_attributes_and_excludes_permanent_water():
    pixels = normalize_pixel_features([
        _pixel_feature(),
        _pixel_feature(longitude=91.8, permanent_water=1),
        _pixel_feature(longitude=91.9, flooded=0),
    ])

    assert len(pixels) == 1
    feature = pixels[0]
    assert feature["geometry"]["coordinates"] == [91.7, 26.1]
    assert feature["properties"]["event_id"] == "3977"
    assert feature["properties"]["event_date"] == "2018-08-29"
    assert feature["properties"]["duration_days"] == 3
    assert feature["properties"]["clear_views_days"] == 2
    assert feature["properties"]["clear_percentage"] == 50
    assert feature["properties"]["source_license"] == "CC BY-NC 4.0"


def test_extractor_does_not_create_empty_placeholder_outputs(tmp_path):
    with pytest.raises(ValueError, match="No verified non-permanent flood pixels"):
        write_coordinate_outputs([], tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_map_subset_is_event_balanced_and_contains_only_source_pixels():
    first_event = normalize_pixel_features([
        _pixel_feature(longitude=91.6 + index / 1000)
        for index in range(10)
    ])
    second_event_features = [_pixel_feature(longitude=92.0 + index / 1000) for index in range(10)]
    for feature in second_event_features:
        feature["properties"]["event_id"] = "5000"
    second_event = normalize_pixel_features(second_event_features)

    selected = select_map_features(first_event + second_event, limit=4)

    assert len(selected) == 4
    assert {feature["properties"]["event_id"] for feature in selected} == {"3977", "5000"}
    assert all(feature["properties"]["flooded"] == 1 for feature in selected)
    assert all(feature["properties"]["jrc_perm_water"] == 0 for feature in selected)


def test_coordinate_outputs_and_api_loader_preserve_pixel_provenance(tmp_path):
    records = normalize_pixel_features([_pixel_feature()])
    outputs = write_coordinate_outputs(records, tmp_path)

    geojson = json.loads(outputs["geojson"].read_text(encoding="utf-8"))
    csv_contents = outputs["csv"].read_text(encoding="utf-8")
    loaded = load_historical_flood_coordinates(outputs["geojson"])

    assert geojson["type"] == "FeatureCollection"
    assert loaded["features"][0]["properties"]["jrc_perm_water"] == 0
    assert loaded["features"][0]["properties"]["event_id"] == "3977"
    assert "clear_percentage" in csv_contents
    assert "CC BY-NC 4.0" in csv_contents


def test_coordinate_api_loader_rejects_permanent_water(tmp_path):
    feature = normalize_pixel_features([_pixel_feature()])[0]
    feature["properties"]["jrc_perm_water"] = 1
    path = tmp_path / "historical_flood_coordinates.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]}), encoding="utf-8")

    with pytest.raises(ValueError, match="failed provenance validation"):
        load_historical_flood_coordinates(path)
