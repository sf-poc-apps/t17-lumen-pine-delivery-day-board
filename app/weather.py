"""Read the current Hong Kong weather from the HKO open data API.

Only the approved host data.weather.gov.hk is called, GET only, with a short
timeout and an in-memory cache. Any failure returns None so callers can show
a friendly "Weather unavailable" message.
"""
from __future__ import annotations

import time

import httpx

HKO_URL = "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=en"
HKO_STATION = "Hong Kong Observatory"
TIMEOUT_SECONDS = 3.0
CACHE_SECONDS = 300  # about 5 minutes

_cache_value: dict | None = None
_cache_time: float = 0.0


def parse_weather(payload: dict) -> dict | None:
    """Return {temp, humidity} from an HKO rhrread payload, or None."""
    try:
        temp = None
        for entry in payload["temperature"]["data"]:
            if entry.get("place") == HKO_STATION:
                temp = entry["value"]
                break
        humidity = payload["humidity"]["data"][0]["value"]
        if temp is None or humidity is None:
            return None
        temp = float(temp)
        humidity = float(humidity)
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    return {"temp": temp, "humidity": humidity}


def fetch_weather() -> dict | None:
    """GET the HKO endpoint. Returns parsed weather or None on any failure."""
    try:
        response = httpx.get(HKO_URL, timeout=TIMEOUT_SECONDS)
        if response.status_code != 200:
            return None
        return parse_weather(response.json())
    except (httpx.HTTPError, ValueError):
        return None


def get_weather(force: bool = False) -> dict | None:
    """Cached weather reading. Within the cache window no new call is made."""
    global _cache_value, _cache_time
    now = time.monotonic()
    if not force and _cache_value is not None and now - _cache_time < CACHE_SECONDS:
        return _cache_value
    value = fetch_weather()
    _cache_value = value
    _cache_time = now
    return value


def clear_cache() -> None:
    global _cache_value, _cache_time
    _cache_value = None
    _cache_time = 0.0