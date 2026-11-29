# Lumen & Pine Delivery-Day Board

A shared, server-rendered board of planned candle deliveries for the (fictional) Lumen & Pine Co. staff, built on the Software Factory `fastapi-crud` template. No login required.

## Features

- Add a delivery (date, area, optional note) with server-side validation: the date must be a valid ISO `YYYY-MM-DD`, the area is required (max 100 chars), the note is optional (max 500 chars).
- The board lists deliveries in ascending date order (earliest first, `created_at` as tie-breaker), with an empty-state message.
- Delete any delivery with a one-click Delete button.
- Weather banner: the current Hong Kong Observatory station temperature and humidity with the HKO observation time (Hong Kong local `HH:MM`), read server-side from the HKO open data API, cached in memory for 5 minutes. If the service is slow, down or returns unexpected data, the banner shows "Weather unavailable right now" and the board keeps working; if only the observation time is missing, the temperature and humidity are shown without it.
- Every page shows the footer line "Built by the software factory POC".
- The Software Factory POC banner is shown on every page.

## Endpoints

| Path | Purpose |
|---|---|
| `GET /` | Board page: weather banner, add form, sorted list of deliveries |
| `POST /deliveries` | Validate and create a delivery, redirect to `/` |
| `POST /deliveries/{id}/delete` | Delete a delivery, redirect to `/` |
| `GET /healthz` | Health endpoint (template, unchanged) |

## Outside host

The app makes read-only GET calls (3-second timeout) to one approved host: `data.weather.gov.hk`
(HKO open data `rhrread`). No API key is used. In memory the store is used locally; in the
cloud it uses Firestore.

## Run locally

```sh
pip install -r requirements-dev.txt
cp sf-banner.js app/static/sf-banner.js
uvicorn app.main:app --reload
```

The app listens on `$PORT` (default 8080 for the container; uvicorn defaults to 8000 locally).

## Tests

```sh
python -m pytest -q
```

Tests use the FastAPI TestClient with an in-memory store and a stubbed weather fetcher; no network access happens in tests. The factory policy scan runs with `python3 .sf/policy_scan.py`.
