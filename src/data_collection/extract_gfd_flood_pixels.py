"""Extract verified India flood pixels from the Global Flood Database."""

import argparse
from datetime import datetime, timezone
from importlib import import_module
import json
import math
import os
from pathlib import Path
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
COLLECTION_ID = "GLOBAL_FLOOD_DB/MODIS_EVENTS/V1"
SOURCE_LICENSE = "CC BY-NC 4.0"
SOURCE_URL = "https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1"
BOUNDARY_SOURCE = "geoBoundaries gbOpen India ADM1"
REQUIRED_BANDS = ("flooded", "duration", "clear_views", "clear_perc", "jrc_perm_water")
INDIA_BOUNDS = {"west": 68.0, "south": 5.0, "east": 99.0, "north": 39.0}


def _number(value, name, allow_none=False):
    if value is None and allow_none:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be numeric.") from error
    if not math.isfinite(parsed):
        raise ValueError(f"{name} must be finite.")
    return parsed


def normalize_pixel_features(features):
    """Keep only real flooded, non-permanent-water pixel samples."""
    records = []
    for feature in features:
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        coordinates = geometry.get("coordinates") or []
        if geometry.get("type") != "Point" or len(coordinates) < 2:
            continue

        longitude = _number(coordinates[0], "longitude")
        latitude = _number(coordinates[1], "latitude")
        if not (
            INDIA_BOUNDS["west"] <= longitude <= INDIA_BOUNDS["east"]
            and INDIA_BOUNDS["south"] <= latitude <= INDIA_BOUNDS["north"]
        ):
            continue
        if _number(properties.get("flooded"), "flooded", allow_none=True) != 1:
            continue
        if _number(properties.get("jrc_perm_water"), "jrc_perm_water", allow_none=True) != 0:
            continue

        event_id = properties.get("event_id")
        event_date = properties.get("event_date")
        if event_id in (None, "") or event_date in (None, ""):
            raise ValueError("A valid flood pixel is missing its event ID or event date.")

        records.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
            "properties": {
                "event_id": str(event_id),
                "event_date": str(event_date),
                "event_end_date": properties.get("event_end_date") or None,
                "event_date_source_field": properties.get("event_date_source_field"),
                "duration_days": _number(properties.get("duration"), "duration", allow_none=True),
                "clear_views_days": _number(properties.get("clear_views"), "clear_views", allow_none=True),
                "clear_percentage": _number(properties.get("clear_perc"), "clear_perc", allow_none=True),
                "flooded": 1,
                "jrc_perm_water": 0,
                "pixel_scale_m": _number(properties.get("pixel_scale_m"), "pixel_scale_m", allow_none=True),
                "latitude": latitude,
                "longitude": longitude,
                "source_dataset": COLLECTION_ID,
                "source_url": SOURCE_URL,
                "source_license": SOURCE_LICENSE,
                "clip_boundary_source": BOUNDARY_SOURCE,
            },
        })
    return records


def write_coordinate_outputs(records, output_dir=DEFAULT_OUTPUT_DIR):
    if not records:
        raise ValueError("No verified non-permanent flood pixels were returned; output files were not created.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    geojson_path = output_dir / "historical_flood_coordinates.geojson"
    csv_path = output_dir / "historical_flood_coordinates.csv"
    metadata_path = output_dir / "historical_flood_coordinates_metadata.json"
    properties = [record["properties"] for record in records]
    event_ids = sorted({row["event_id"] for row in properties})
    metadata = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "AVAILABLE",
        "feature_count": len(records),
        "event_count": len(event_ids),
        "event_ids": event_ids,
        "source_dataset": COLLECTION_ID,
        "source_url": SOURCE_URL,
        "source_license": SOURCE_LICENSE,
        "clip_boundary_source": BOUNDARY_SOURCE,
        "coordinate_method": "Earth Engine sample geometries at the source flooded-band native projection.",
        "pixel_filter": "flooded == 1 and jrc_perm_water == 0; permanent-water and non-flood pixels excluded.",
        "quality_fields": ["duration_days", "clear_views_days", "clear_percentage"],
        "crs": "EPSG:4326",
        "limitations": [
            "The Global Flood Database covers mapped events from 2000 through 2018 only.",
            "A missing event end date remains null when the source image has no end-date property.",
            "No coordinate is created from an event centroid or district centroid.",
        ],
        "attribution": (
            "Global Flood Database v1, Cloud to Street / Dartmouth Flood Observatory; "
            "Tellman et al. (2021), https://doi.org/10.1038/s41586-021-03695-w."
        ),
        "india_event_reference": {
            "title": "India Flood Inventory-Impacts (IFI-Impacts) [1967-2023]",
            "url": "https://zenodo.org/records/16994648",
            "doi": "10.5281/zenodo.16994648",
            "license": "CC BY-NC 4.0",
            "role": "Event-reference catalogue only; its coordinates are not used to create flood-pixel geometries.",
        },
    }

    csv_fields = list(properties[0])
    csv_fields = list(dict.fromkeys([
        "event_id", "event_date", "event_end_date", "latitude", "longitude",
        "duration_days", "clear_views_days", "clear_percentage", "flooded",
        "jrc_perm_water", "pixel_scale_m", "source_dataset", "source_url",
        "source_license", "event_date_source_field",
    ] + csv_fields))

    import csv

    with tempfile.TemporaryDirectory(dir=output_dir) as temporary_dir:
        temp_dir = Path(temporary_dir)
        temp_geojson = temp_dir / geojson_path.name
        temp_csv = temp_dir / csv_path.name
        temp_metadata = temp_dir / metadata_path.name

        temp_geojson.write_text(
            json.dumps({"type": "FeatureCollection", "features": records}, separators=(",", ":")),
            encoding="utf-8",
        )
        with temp_csv.open("w", newline="", encoding="utf-8") as output_file:
            writer = csv.DictWriter(output_file, fieldnames=csv_fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(properties)
        temp_metadata.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

        temp_geojson.replace(geojson_path)
        temp_csv.replace(csv_path)
        temp_metadata.replace(metadata_path)

    return {
        "geojson": geojson_path,
        "csv": csv_path,
        "metadata": metadata_path,
        "feature_count": len(records),
        "event_count": len(event_ids),
    }


def _date_field(property_names, candidates, required=False):
    for name in candidates:
        if name in property_names:
            return name
    if required:
        raise ValueError("The Earth Engine event images have no supported event-date property.")
    return None


def extract_from_earth_engine(project, output_dir=DEFAULT_OUTPUT_DIR):
    try:
        ee = import_module("ee")
        google_auth_exceptions = import_module("google.auth.exceptions")
        GoogleAuthError = google_auth_exceptions.GoogleAuthError
    except ImportError as error:
        raise RuntimeError(
            "Earth Engine API is not installed. Install src/data_collection/requirements-gfd.txt."
        ) from error

    try:
        ee.Initialize(project=project)
    except (ee.EEException, GoogleAuthError, OSError) as error:
        raise RuntimeError(
            "Earth Engine authentication/project access is unavailable. Run `earthengine authenticate`, "
            "set EARTHENGINE_PROJECT, and retry. No output files were created."
        ) from error

    try:
        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        from backend.services.geospatial_locations import states
    except ImportError as error:
        raise RuntimeError("Run this script from the project root so India boundaries can be loaded.") from error

    state_features = states()
    if not state_features:
        raise RuntimeError("Verified geoBoundaries India state geometries could not be loaded.")

    india_geometry = ee.FeatureCollection([
        ee.Feature(ee.Geometry(item["geometry"]))
        for item in state_features
    ]).geometry(10)
    collection = ee.ImageCollection(COLLECTION_ID).filterBounds(india_geometry)
    event_count = int(collection.size().getInfo())
    if event_count == 0:
        raise RuntimeError("Earth Engine returned no Global Flood Database events intersecting India.")

    first_image = ee.Image(collection.first())
    property_names = first_image.propertyNames().getInfo()
    missing_bands = set(REQUIRED_BANDS) - set(first_image.bandNames().getInfo())
    if missing_bands:
        raise RuntimeError(f"Global Flood Database image is missing required bands: {sorted(missing_bands)}")
    if "id" not in property_names:
        raise RuntimeError("Global Flood Database image metadata is missing the documented event ID.")

    date_field = _date_field(
        property_names,
        ("dfo_start", "event_start", "start_date", "event_date", "system:time_start"),
        required=True,
    )
    end_date_field = _date_field(
        property_names,
        ("dfo_end", "event_end", "end_date", "event_end_date"),
    )
    event_images = collection.toList(event_count)

    def samples_for_event(image_object):
        image = ee.Image(image_object)
        flooded = image.select("flooded")
        permanent_water = image.select("jrc_perm_water")
        valid_flood = flooded.eq(1).And(permanent_water.eq(0))
        sample_image = flooded.updateMask(valid_flood).addBands(
            image.select(["duration", "clear_views", "clear_perc", "jrc_perm_water"])
        )
        sampled = sample_image.sample({
            "region": india_geometry,
            "projection": flooded.projection(),
            "geometries": True,
            "dropNulls": False,
            "tileScale": 4,
        })
        event_date = ee.Date(image.get(date_field)).format("YYYY-MM-dd")
        event_end_date = (
            ee.Date(image.get(end_date_field)).format("YYYY-MM-dd")
            if end_date_field else ee.String("")
        )
        pixel_scale = flooded.projection().nominalScale()
        return sampled.map(lambda feature: ee.Feature(feature).set({
            "event_id": image.get("id"),
            "event_date": event_date,
            "event_end_date": event_end_date,
            "event_date_source_field": date_field,
            "pixel_scale_m": pixel_scale,
        }))

    event_samples = ee.FeatureCollection(
        ee.List(event_images).map(samples_for_event)
    ).flatten()
    result = ee.data.computeFeatures({
        "expression": event_samples,
        "pageSize": 1000,
        "fileFormat": "GEOPANDAS_GEODATAFRAME",
    })
    if hasattr(result, "iterfeatures"):
        features = list(result.iterfeatures())
    elif isinstance(result, dict):
        if result.get("nextPageToken"):
            raise RuntimeError("Earth Engine returned a partial feature page; refusing to write incomplete files.")
        features = result.get("features", [])
    else:
        raise RuntimeError("Earth Engine returned an unsupported feature-table response.")
    records = normalize_pixel_features(features)
    return write_coordinate_outputs(records, output_dir)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        default=os.getenv("EARTHENGINE_PROJECT"),
        help="Google Cloud project registered for Earth Engine; defaults to EARTHENGINE_PROJECT.",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args(argv)
    if not args.project:
        parser.error("Pass --project or set EARTHENGINE_PROJECT to an authorized Earth Engine project.")

    outputs = extract_from_earth_engine(args.project, args.output_dir)
    print(
        f"Created {outputs['feature_count']} verified flood-pixel points across "
        f"{outputs['event_count']} events:"
    )
    print(outputs["geojson"])
    print(outputs["csv"])
    print(outputs["metadata"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
