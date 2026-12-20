from functools import lru_cache

import requests
from shapely.geometry import Point, shape


GEOBOUNDARY_API = "https://www.geoboundaries.org/api/current/gbOpen/IND"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "Environmental-Flood-Detection-System/1.0"


def _get_json(url, timeout=30):
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    response.raise_for_status()
    return response.json()


def _boundary_metadata(admin_level):
    return _get_json(f"{GEOBOUNDARY_API}/ADM{admin_level}/")


def _download_url(metadata):
    return (
        metadata.get("simplifiedGeometryGeoJSON")
        or metadata.get("gjDownloadURL")
        or metadata.get("downloadURL")
    )


@lru_cache(maxsize=2)
def _boundaries(admin_level):
    metadata = _boundary_metadata(admin_level)
    download_url = _download_url(metadata)
    if not download_url:
        raise ValueError("Administrative boundary metadata did not provide a GeoJSON download URL.")
    response = requests.get(download_url, headers={"User-Agent": USER_AGENT}, timeout=45)
    response.raise_for_status()
    payload = response.json()
    if payload.get("type") != "FeatureCollection":
        raise ValueError("Administrative boundary source did not return a GeoJSON FeatureCollection.")
    return payload


def _property(feature, names):
    properties = feature.get("properties") or {}
    for name in names:
        value = properties.get(name)
        if value not in (None, ""):
            return str(value)
    return ""


def _feature_name(feature):
    return _property(feature, (
        "shapeName", "NAME_1", "NAME_2", "name", "district", "state",
    ))


def _feature_center(feature):
    geometry = shape(feature["geometry"])
    point = geometry.representative_point()
    return point.y, point.x


def states():
    features = _boundaries(1).get("features", [])
    return [
        {
            "name": _feature_name(feature),
            "geographic_id": _property(feature, ("shapeID", "shapeName", "GID_1")),
            "latitude": _feature_center(feature)[0],
            "longitude": _feature_center(feature)[1],
            "geometry": feature["geometry"],
        }
        for feature in features
        if _feature_name(feature) and feature.get("geometry")
    ]


def districts(state_name):
    state_name = (state_name or "").strip()
    if not state_name:
        return []
    state_features = {
        _feature_name(feature).casefold(): feature
        for feature in _boundaries(1).get("features", [])
        if _feature_name(feature)
    }
    state_feature = state_features.get(state_name.casefold())
    if not state_feature:
        return []
    state_polygon = shape(state_feature["geometry"])

    districts_found = []
    for feature in _boundaries(2).get("features", []):
        name = _feature_name(feature)
        if not name:
            continue
        district_polygon = shape(feature["geometry"])
        center = district_polygon.representative_point()
        if not state_polygon.contains(center):
            continue
        districts_found.append({
            "name": name,
            "state": state_name,
            "geographic_id": _property(feature, ("shapeID", "shapeName", "GID_2")),
            "latitude": center.y,
            "longitude": center.x,
            "geometry": feature["geometry"],
        })
    return sorted(districts_found, key=lambda item: item["name"].casefold())


def get_feature(state_name, district_name=None):
    if district_name:
        for district in districts(state_name):
            if district["name"].casefold() == district_name.strip().casefold():
                return district
        return None
    for state in states():
        if state["name"].casefold() == state_name.strip().casefold():
            return state
    return None


def geocode(query, state_name="", district_name="", limit=8):
    parts = [query.strip(), district_name.strip(), state_name.strip(), "India"]
    search_text = ", ".join(part for part in parts if part)
    response = requests.get(
        NOMINATIM_URL,
        params={
            "q": search_text,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": max(1, min(limit, 10)),
            "countrycodes": "in",
        },
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    results = []
    seen = set()
    for item in response.json():
        latitude = float(item["lat"])
        longitude = float(item["lon"])
        key = (round(latitude, 5), round(longitude, 5))
        if key in seen:
            continue
        seen.add(key)
        address = item.get("address") or {}
        results.append({
            "name": item.get("display_name", ""),
            "short_name": item.get("name") or item.get("display_name", ""),
            "latitude": latitude,
            "longitude": longitude,
            "type": item.get("type", ""),
            "state": address.get("state") or state_name,
            "district": (
                address.get("county")
                or address.get("state_district")
                or district_name
            ),
            "city": (
                address.get("city")
                or address.get("town")
                or address.get("village")
                or address.get("municipality")
                or ""
            ),
            "source": "OpenStreetMap Nominatim",
        })
    return results
