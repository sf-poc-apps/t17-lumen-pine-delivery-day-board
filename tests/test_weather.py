import httpx
import pytest

from app import weather


@pytest.fixture(autouse=True)
def _fresh_cache():
    weather.clear_cache()
    yield
    weather.clear_cache()


SAMPLE = {
    "temperature": {
        "place": "Hong Kong Observatory",
        "data": [
            {"place": "King's Park", "value": 27.9, "unit": "C"},
            {"place": "Hong Kong Observatory", "value": 28.5, "unit": "C", "recordTime": "2024-05-01T14:40:00+08:00"},
        ],
    },
    "humidity": {"data": [{"unit": "percent", "value": 80, "recordTime": "2026-11-29T10:00:00+08:00"}]},
}


def test_parse_weather_picks_hko_station():
    result = weather.parse_weather(SAMPLE)
    assert result == {"temp": 28.5, "humidity": 80, "observed_at": "14:40"}


def test_parse_weather_without_record_time():
    payload = {
        "temperature": {"data": [{"place": "Hong Kong Observatory", "value": 28.5}]},
        "humidity": {"data": [{"value": 80}]},
    }
    assert weather.parse_weather(payload) == {"temp": 28.5, "humidity": 80, "observed_at": ""}


def test_parse_weather_invalid_record_time():
    for bad in ("not-a-date", 12345, None, ""):
        payload = {
            "temperature": {"data": [{"place": "Hong Kong Observatory", "value": 28.5, "recordTime": bad}]},
            "humidity": {"data": [{"value": 80}]},
        }
        assert weather.parse_weather(payload) == {"temp": 28.5, "humidity": 80, "observed_at": ""}


def test_parse_weather_record_time_converted_to_hk_time():
    payload = {
        "temperature": {"data": [{"place": "Hong Kong Observatory", "value": 28.5, "recordTime": "2024-05-01T06:40:00Z"}]},
        "humidity": {"data": [{"value": 80}]},
    }
    assert weather.parse_weather(payload)["observed_at"] == "14:40"


def test_parse_weather_without_hko_station():
    payload = {
        "temperature": {"data": [{"place": "King's Park", "value": 27.9}]},
        "humidity": {"data": [{"value": 80}]},
    }
    assert weather.parse_weather(payload) is None


def test_parse_weather_malformed():
    for bad in ({}, {"temperature": {}}, {"temperature": {"data": []}, "humidity": {"data": [{}]}}, None):
        assert weather.parse_weather(bad) is None


def test_fetch_weather_parses_response(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return SAMPLE

    captured = {}

    def fake_get(url, timeout):
        captured["url"] = url
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(weather.httpx, "get", fake_get)
    result = weather.get_weather(force=True)
    assert result == {"temp": 28.5, "humidity": 80, "observed_at": "14:40"}
    assert captured["url"] == weather.HKO_URL
    assert captured["timeout"] == 3.0


def test_fetch_weather_http_error(monkeypatch):
    class FakeResponse:
        status_code = 503

        def json(self):
            return SAMPLE

    monkeypatch.setattr(weather.httpx, "get", lambda url, timeout: FakeResponse())
    assert weather.get_weather(force=True) is None


def test_fetch_weather_malformed_json(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            raise ValueError("bad json")

    monkeypatch.setattr(weather.httpx, "get", lambda url, timeout: FakeResponse())
    assert weather.get_weather(force=True) is None


def test_fetch_weather_timeout(monkeypatch):
    def fake_get(url, timeout):
        raise httpx.ReadTimeout("too slow")

    monkeypatch.setattr(weather.httpx, "get", fake_get)
    assert weather.get_weather(force=True) is None


def test_cache_window(monkeypatch, monkeypatch_cache=None):
    calls = {"n": 0}

    def fake_fetch():
        calls["n"] += 1
        return {"temp": 1.0, "humidity": 2, "observed_at": "09:30"}

    monkeypatch.setattr(weather, "fetch_weather", fake_fetch)
    weather.clear_cache()
    assert weather.get_weather() == {"temp": 1.0, "humidity": 2, "observed_at": "09:30"}
    assert weather.get_weather() is not None
    assert calls["n"] == 1
    # after the cache expires a new call is made
    weather._cache_time -= weather.CACHE_SECONDS + 1
    weather.get_weather()
    assert calls["n"] == 2


def test_cache_does_not_return_stale_none(monkeypatch):
    calls = {"n": 0}

    def fake_fetch():
        calls["n"] += 1
        return None

    monkeypatch.setattr(weather, "fetch_weather", fake_fetch)
    weather.clear_cache()
    assert weather.get_weather() is None
    assert weather.get_weather() is None
    assert calls["n"] == 2  # failures are not cached