from backend.services.data_collection import open_meteo_collector


def test_successful_provider_response_is_cached(monkeypatch):
    calls = []

    class Response:
        status_code = 200
        headers = {}

        def raise_for_status(self):
            return None

        def json(self):
            return {"current": {"temperature_2m": 10}}

    def fake_get(url, params, timeout):
        calls.append((url, params, timeout))
        return Response()

    monkeypatch.setattr(open_meteo_collector, "_CACHE", {})
    monkeypatch.setattr(open_meteo_collector.requests, "get", fake_get)
    params = {"latitude": 12.9, "longitude": 77.5}

    first = open_meteo_collector.get_json(open_meteo_collector.FORECAST_URL, params)
    second = open_meteo_collector.get_json(open_meteo_collector.FORECAST_URL, params)

    assert first["ok"] is True
    assert second == first
    assert len(calls) == 1
