import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app import weather


@pytest.fixture()
def client():
    weather.clear_cache()
    main.store._data.clear()
    original = weather.fetch_weather
    weather.fetch_weather = lambda: None
    yield TestClient(app)
    weather.fetch_weather = original
    weather.clear_cache()


def test_healthz():
    with TestClient(app) as c:
        assert c.get("/healthz").text == "ok"


def test_banner_on_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "sf-banner.js" in r.text
    assert "password" not in r.text.lower()


def test_create_valid_delivery(client):
    r = client.post(
        "/deliveries",
        data={"date": "2026-12-24", "area": "Central", "note": "Soy wax batch"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"] == "/"
    page = client.get("/").text
    assert "Central" in page
    assert "2026-12-24" in page
    assert "Soy wax batch" in page


def test_missing_area_rejected(client):
    r = client.post("/deliveries", data={"date": "2026-12-24", "area": "   "}, follow_redirects=False)
    assert r.status_code == 200
    assert "Please enter an area." in r.text
    assert "No deliveries planned yet" in client.get("/").text  # nothing stored


def test_missing_date_rejected(client):
    r = client.post("/deliveries", data={"area": "Central"}, follow_redirects=False)
    assert r.status_code == 200
    assert "valid date" in r.text
    assert "Central" not in client.get("/").text


def test_invalid_date_format_rejected(client):
    r = client.post("/deliveries", data={"date": "24/12/2026", "area": "Central"}, follow_redirects=False)
    assert r.status_code == 200
    assert "valid date" in r.text


def test_list_sorted_by_date(client):
    for date, area in [("2026-12-30", "Tsim Sha Tsui"), ("2026-12-01", "Central"), ("2026-12-15", "Mong Kok")]:
        client.post("/deliveries", data={"date": date, "area": area}, follow_redirects=False)
    page = client.get("/").text
    assert page.index("2026-12-01") < page.index("2026-12-15") < page.index("2026-12-30")


def test_delete_delivery(client):
    client.post("/deliveries", data={"date": "2026-12-24", "area": "Central"}, follow_redirects=False)
    board = client.get("/").text
    import re

    m = re.search(r'action="/deliveries/([a-f0-9]{1,12})/delete"', board)
    assert m, board
    doc_id = m.group(1)
    r = client.post(f"/deliveries/{doc_id}/delete", follow_redirects=False)
    assert r.status_code == 303
    assert "Central" not in client.get("/").text


def test_delete_unknown_id_is_safe(client):
    r = client.post("/deliveries/nope123/delete", follow_redirects=False)
    assert r.status_code == 303
    assert client.get("/").status_code == 200


def test_empty_state_message(client):
    assert "No deliveries planned yet" in client.get("/").text


def test_weather_success_shown(client, monkeypatch):
    monkeypatch.setattr(weather, "fetch_weather", lambda: {"temp": 28.5, "humidity": 80, "observed_at": "14:40"})
    weather.clear_cache()
    page = client.get("/").text
    assert "28.5 °C" in page
    assert "humidity 80%" in page
    assert "(as of 14:40)" in page
    assert "Weather unavailable" not in page


def test_weather_without_time_still_shown(client, monkeypatch):
    monkeypatch.setattr(weather, "fetch_weather", lambda: {"temp": 28.5, "humidity": 80, "observed_at": ""})
    weather.clear_cache()
    r = client.get("/")
    assert r.status_code == 200
    assert "28.5 °C" in r.text
    assert "humidity 80%" in r.text
    assert "as of" not in r.text


def test_footer_present(client):
    page = client.get("/").text
    assert "Built by the software factory POC" in page


def test_weather_failure_shows_fallback(client, monkeypatch):
    monkeypatch.setattr(weather, "fetch_weather", lambda: None)
    weather.clear_cache()
    r = client.get("/")
    assert r.status_code == 200
    assert "Weather unavailable" in r.text
    # board still works
    client.post("/deliveries", data={"date": "2026-12-24", "area": "Central"}, follow_redirects=False)
    assert "Central" in client.get("/").text


def test_weather_cached_no_second_call(client, monkeypatch):
    calls = {"n": 0}

    def fake_fetch():
        calls["n"] += 1
        return {"temp": 30.0, "humidity": 70, "observed_at": "12:00"}

    monkeypatch.setattr(weather, "fetch_weather", fake_fetch)
    weather.clear_cache()
    client.get("/")
    client.get("/")
    client.get("/")
    assert calls["n"] == 1


def test_board_still_lists_when_weather_down(client, monkeypatch):
    monkeypatch.setattr(weather, "fetch_weather", lambda: None)
    weather.clear_cache()
    client.post("/deliveries", data={"date": "2026-12-24", "area": "Central"}, follow_redirects=False)
    page = client.get("/").text
    assert "Weather unavailable" in page
    assert "Central" in page