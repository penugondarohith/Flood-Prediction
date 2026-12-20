import json
import math
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_COORDINATES_PATH = (
    PROJECT_ROOT / "data" / "processed" / "historical_flood_coordinates.geojson"
)


def load_historical_flood_coordinates(path=DEFAULT_COORDINATES_PATH):
    source_path = Path(path)
    if not source_path.is_file():
        return {"type": "FeatureCollection", "features": []}
    stat = source_path.stat()
    return _load_coordinate_file(str(source_path), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=4)
def _load_coordinate_file(path, modified_ns, file_size):
    source_path = Path(path)
    current_stat = source_path.stat()
    if current_stat.st_mtime_ns != modified_ns or current_stat.st_size != file_size:
        raise ValueError("Historical flood coordinate data changed while being read.")
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("The historical flood coordinate GeoJSON could not be read.") from error

    if payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
        raise ValueError("Historical flood coordinate data must be a GeoJSON FeatureCollection.")

    features = payload["features"]
    for index, feature in enumerate(features):
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        coordinates = geometry.get("coordinates") or []
        if geometry.get("type") != "Point" or len(coordinates) < 2:
            raise ValueError(f"Historical flood coordinate feature {index} is not a Point.")
        try:
            longitude, latitude = float(coordinates[0]), float(coordinates[1])
        except (TypeError, ValueError) as error:
            raise ValueError(f"Historical flood coordinate feature {index} has invalid coordinates.") from error
        if not math.isfinite(longitude) or not math.isfinite(latitude) or not (
            68 <= longitude <= 99 and 5 <= latitude <= 39
        ):
            raise ValueError(f"Historical flood coordinate feature {index} is outside the India extent.")
        if (
            str(properties.get("event_id", "")).strip() == ""
            or str(properties.get("event_date", "")).strip() == ""
            or properties.get("flooded") != 1
            or properties.get("jrc_perm_water") != 0
            or properties.get("source_dataset") != "GLOBAL_FLOOD_DB/MODIS_EVENTS/V1"
            or properties.get("source_license") != "CC BY-NC 4.0"
            or properties.get("clip_boundary_source") != "geoBoundaries gbOpen India ADM1"
        ):
            raise ValueError(f"Historical flood coordinate feature {index} failed provenance validation.")

    return payload


def select_map_features(features, limit=6000):
    if len(features) <= limit:
        return list(features)

    by_event = {}
    for feature in features:
        event_id = str(feature["properties"]["event_id"])
        by_event.setdefault(event_id, []).append(feature)

    event_groups = list(by_event.values())
    base_quota, remainder = divmod(limit, len(event_groups))
    selected = []
    for group_index, group in enumerate(event_groups):
        quota = base_quota + (1 if group_index < remainder else 0)
        if quota <= 0:
            break
        if len(group) <= quota:
            selected.extend(group)
            continue
        if quota == 1:
            selected.append(group[len(group) // 2])
            continue
        selected.extend(
            group[round(index * (len(group) - 1) / (quota - 1))]
            for index in range(quota)
        )
    return selected
