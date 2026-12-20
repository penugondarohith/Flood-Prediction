import logging
from datetime import datetime, timedelta, timezone

from flask import current_app

from .data_collection.open_meteo_collector import (
    collect_current_forecast,
    collect_river_discharge,
)
from .monitoring_store import MonitoringStore, utc_now

logger = logging.getLogger(__name__)


def _store():
    return MonitoringStore(current_app.config["MONITORING_DATABASE_PATH"])


def _provider_time(value, utc_offset_seconds=0):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone(timedelta(seconds=utc_offset_seconds)))
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


def _unit(units, key):
    return units.get(key, "") if isinstance(units, dict) else ""


def _number_setting(name):
    raw = current_app.config.get(name, "")
    if raw in (None, ""):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        current_app.logger.error("Invalid numeric monitoring setting: %s", name)
        return None
    return value if value >= 0 else None


def _create_provider_alert(store, location, source_id, error):
    store.create_alert(
        location["id"],
        "provider_failure",
        "warning",
        f"Environmental data provider request failed: {error}",
        f"{source_id}:{error}",
        source_id=source_id,
    )


def _record_forecast_data(result, retrieved_at):
    payload = result["data"]
    offset = int(payload.get("utc_offset_seconds", 0) or 0)
    current = payload.get("current", {})
    current_units = payload.get("current_units", {})
    current_time = _provider_time(current.get("time"), offset)
    records = []
    current_fields = {
        "precipitation": "precipitation_mm",
        "relative_humidity_2m": "relative_humidity_percent",
        "temperature_2m": "temperature_c",
        "wind_speed_10m": "wind_speed_kmh",
    }
    for api_name, variable_name in current_fields.items():
        value = current.get(api_name)
        if value is None:
            continue
        records.append({
            "variable_name": variable_name,
            "value": value,
            "unit": _unit(current_units, api_name),
            "observation_timestamp": current_time or retrieved_at,
            "retrieval_timestamp": retrieved_at,
            "data_kind": "current_model_estimate",
            "data_quality": f"provider_estimate; current_interval_seconds={current.get('interval', '')}",
        })

    hourly = payload.get("hourly", {})
    hourly_units = payload.get("hourly_units", {})
    current_dt = datetime.fromisoformat(current_time) if current_time else datetime.now(timezone.utc)
    hourly_fields = {
        "precipitation": "hourly_precipitation_mm",
        "rain": "hourly_rain_mm",
        "soil_moisture_0_to_7cm": "soil_moisture_0_7cm",
    }
    times = hourly.get("time", [])
    for index, value in enumerate(times):
        timestamp = _provider_time(value, offset)
        if not timestamp or datetime.fromisoformat(timestamp) < current_dt:
            continue
        for api_name, variable_name in hourly_fields.items():
            values = hourly.get(api_name, [])
            if index >= len(values) or values[index] is None:
                continue
            records.append({
                "variable_name": variable_name,
                "value": values[index],
                "unit": _unit(hourly_units, api_name),
                "observation_timestamp": timestamp,
                "retrieval_timestamp": retrieved_at,
                "data_kind": "forecast",
                "data_quality": "provider_forecast",
            })

    daily = payload.get("daily", {})
    daily_units = payload.get("daily_units", {})
    for index, value in enumerate(daily.get("time", [])):
        timestamp = _provider_time(f"{value}T00:00:00", offset)
        for api_name, variable_name in (
            ("rain_sum", "forecast_calendar_day_rain_mm"),
            ("precipitation_sum", "forecast_calendar_day_precipitation_mm"),
        ):
            values = daily.get(api_name, [])
            if index >= len(values) or values[index] is None:
                continue
            records.append({
                "variable_name": variable_name,
                "value": values[index],
                "unit": _unit(daily_units, api_name),
                "observation_timestamp": timestamp,
                "retrieval_timestamp": retrieved_at,
                "data_kind": "forecast_calendar_day",
                "data_quality": "provider_forecast; calendar_day_total_not_rolling_24h",
            })
    return records, current, current_units, current_time


def _record_river_discharge(result, retrieved_at):
    payload = result["data"]
    daily = payload.get("daily", {})
    units = payload.get("daily_units", {})
    offset = int(payload.get("utc_offset_seconds", 0) or 0)
    records = []
    times = daily.get("time", [])
    values = daily.get("river_discharge", [])
    for index, day in enumerate(times):
        if index >= len(values) or values[index] is None:
            continue
        timestamp = _provider_time(f"{day}T00:00:00", offset)
        if not timestamp:
            continue
        records.append({
            "variable_name": "daily_river_discharge_m3s",
            "value": values[index],
            "unit": _unit(units, "river_discharge"),
            "observation_timestamp": timestamp,
            "retrieval_timestamp": retrieved_at,
            "data_kind": "modelled_discharge_forecast",
            "data_quality": "Open-Meteo river discharge model; not a local river gauge observation",
        })
    return records


def _evaluate_estimate_alerts(store, location, records, current, current_units, current_time):
    heavy_threshold = _number_setting("MONITORING_HEAVY_RAINFALL_ALERT_MM_PER_HOUR")
    if heavy_threshold is not None:
        for record in records:
            if record["variable_name"] == "hourly_precipitation_mm" and record["value"] >= heavy_threshold:
                store.create_alert(
                    location["id"],
                    "heavy_rainfall_estimate",
                    "warning",
                    "Forecast precipitation estimate exceeded the operator-configured alert threshold. This is not a flood prediction or official warning.",
                    f"{record['observation_timestamp']}:{record['value']}",
                    "hourly_precipitation_mm",
                    float(record["value"]),
                    record["unit"],
                    "open-meteo-forecast",
                )

    increase_threshold = _number_setting("MONITORING_PRECIPITATION_INCREASE_ALERT_MM")
    current_value = current.get("precipitation")
    if increase_threshold is None or current_value is None:
        return
    previous_records = store.latest_environmental_data(location["id"], limit=500)
    previous = next(
        (
            item for item in previous_records
            if item["variable_name"] == "precipitation_mm"
            and item["data_kind"] == "current_model_estimate"
            and item["observation_timestamp"] != current_time
        ),
        None,
    )
    if previous and float(current_value) - previous["value"] >= increase_threshold:
        store.create_alert(
            location["id"],
            "precipitation_increase_estimate",
            "warning",
            "Current precipitation estimate increased by at least the operator-configured amount between provider intervals; this is not a flood-risk classification.",
            f"{current_time}:{current_value}:{previous['observation_timestamp']}",
            "precipitation_mm",
            float(current_value),
            _unit(current_units, "precipitation"),
            "open-meteo-forecast",
        )


def _create_missing_data_alert(store, location, current=None):
    missing = [
        "elevation_m",
        "slope_degrees",
        "river_distance_m",
        "land_cover_class",
    ]
    if current is not None:
        missing.extend(
            variable for key, variable in (
                ("precipitation", "precipitation_mm"),
                ("relative_humidity_2m", "relative_humidity_percent"),
                ("temperature_2m", "temperature_c"),
                ("wind_speed_10m", "wind_speed_kmh"),
            )
            if current.get(key) is None
        )
    store.create_alert(
        location["id"],
        "missing_environmental_data",
        "info",
        "No verified local dataset is currently available for: " + ", ".join(missing),
        ",".join(missing),
        source_id=None,
    )


def refresh_location(location_id):
    store = _store()
    location = store.get_location(location_id)
    if not location:
        return {"location_id": location_id, "status": "NOT_FOUND"}

    retrieved_at = utc_now()
    forecast_result = collect_current_forecast(location["latitude"], location["longitude"])
    saved_weather = 0
    current_time = None
    current = {}
    current_units = {}
    weather_error = None
    if forecast_result["ok"]:
        weather_records, current, current_units, current_time = _record_forecast_data(
            forecast_result, retrieved_at,
        )
        saved_weather = store.insert_observations(location_id, "open-meteo-forecast", weather_records)
        store.retrieval_log(location_id, "open-meteo-forecast", True, saved_weather)
        _evaluate_estimate_alerts(store, location, weather_records, current, current_units, current_time)
    else:
        weather_error = forecast_result["error"]
        store.retrieval_log(location_id, "open-meteo-forecast", False, error_message=weather_error)
        _create_provider_alert(store, location, "open-meteo-forecast", weather_error)
    _create_missing_data_alert(store, location, current if forecast_result["ok"] else None)

    if current_time:
        try:
            current_dt = datetime.fromisoformat(current_time)
            age_minutes = (datetime.now(timezone.utc) - current_dt).total_seconds() / 60
            max_age = current_app.config["MONITORING_MAX_OBSERVATION_AGE_MINUTES"]
            if age_minutes > max_age:
                store.create_alert(
                    location_id,
                    "outdated_observation",
                    "warning",
                    f"Latest Open-Meteo model estimate is {age_minutes:.0f} minutes old; configured freshness limit is {max_age} minutes.",
                    current_time,
                    source_id="open-meteo-forecast",
                )
        except (TypeError, ValueError):
            logger.warning("Provider returned an invalid current timestamp for location %s", location_id)

    discharge_result = collect_river_discharge(location["latitude"], location["longitude"])
    saved_discharge = 0
    discharge_error = None
    if discharge_result["ok"]:
        discharge_records = _record_river_discharge(discharge_result, retrieved_at)
        saved_discharge = store.insert_observations(location_id, "open-meteo-flood", discharge_records)
        store.retrieval_log(location_id, "open-meteo-flood", True, saved_discharge)
    else:
        discharge_error = discharge_result["error"]
        store.retrieval_log(location_id, "open-meteo-flood", False, error_message=discharge_error)
        _create_provider_alert(store, location, "open-meteo-flood", discharge_error)

    if not forecast_result["ok"] and not discharge_result["ok"]:
        return {
            "location_id": location_id,
            "status": "FAILURE",
            "errors": {
                "open-meteo-forecast": weather_error,
                "open-meteo-flood": discharge_error,
            },
            "records_saved": 0,
        }

    return {
        "location_id": location_id,
        "status": "SUCCESS" if forecast_result["ok"] and discharge_result["ok"] else "PARTIAL_SUCCESS",
        "source": "Open-Meteo",
        "retrieval_timestamp": retrieved_at,
        "records_saved": saved_weather + saved_discharge,
        "weather_records_saved": saved_weather,
        "discharge_records_saved": saved_discharge,
        "errors": {
            key: value for key, value in {
                "open-meteo-forecast": weather_error,
                "open-meteo-flood": discharge_error,
            }.items() if value
        },
        "note": "Current weather values are provider model estimates; river discharge is modelled, not a local gauge measurement.",
    }


def refresh_all_locations():
    store = _store()
    outcomes = [refresh_location(location["id"]) for location in store.list_locations()]
    return {
        "requested": len(outcomes),
        "succeeded": sum(outcome["status"] in {"SUCCESS", "PARTIAL_SUCCESS"} for outcome in outcomes),
        "failed": sum(outcome["status"] in {"PARTIAL_FAILURE", "FAILURE", "NOT_FOUND"} for outcome in outcomes),
        "locations": outcomes,
    }
