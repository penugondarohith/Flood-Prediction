import time
from datetime import date

import requests


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"


def validate_coordinates(latitude, longitude):
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("Latitude/longitude outside valid WGS84 bounds")


def get_json(url, params, timeout=30, retries=3):
    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=timeout)
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 2 ** attempt))
                time.sleep(retry_after)
                continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Open-Meteo returned a non-object JSON response")
            if "error" in payload:
                raise RuntimeError(payload.get("reason", "Open-Meteo API error"))
            return {"ok": True, "data": payload, "source": url}
        except requests.RequestException as error:
            if attempt == retries - 1:
                return {"ok": False, "error": str(error), "source": url}
            time.sleep(2 ** attempt)
    return {"ok": False, "error": "Request retry limit reached", "source": url}


def collect_current_forecast(latitude, longitude, current=None, hourly=None, daily=None):
    validate_coordinates(latitude, longitude)
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "auto",
    }
    params["current"] = current or "precipitation,relative_humidity_2m,temperature_2m,wind_speed_10m"
    params["hourly"] = hourly or "precipitation,rain,soil_moisture_0_to_7cm"
    params["daily"] = daily or "precipitation_sum,rain_sum"
    params["forecast_days"] = 2
    return get_json(FORECAST_URL, params)


def collect_historical_weather(latitude, longitude, start_date, end_date):
    validate_coordinates(latitude, longitude)
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    if start > end:
        raise ValueError("start_date must not be after end_date")
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": "auto",
        "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min,rain_sum",
    }
    return get_json(ARCHIVE_URL, params)


def collect_river_discharge(latitude, longitude, start_date=None, end_date=None, forecast_days=7):
    validate_coordinates(latitude, longitude)
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": "river_discharge",
        "forecast_days": forecast_days,
    }
    if start_date and end_date:
        params.update({"start_date": start_date, "end_date": end_date})
    return get_json(FLOOD_URL, params)
