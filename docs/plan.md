# Lumen & Pine Delivery-Day Board

## Summary
Lumen & Pine Co. staff (a made-up candle shop) need a shared board of planned deliveries. They also need the current Hong Kong temperature and humidity, so they can judge whether candles might soften in transit. The app is a small server-rendered FastAPI and Firestore CRUD board. A banner at the top shows live weather read server-side from the HKO open data API.

## Similar initiatives
None were provided by the knowledge graph. This plan is built from the `fastapi-crud` template alone.

## Scope
1. **Add a delivery**
   - Story: As a staff member, I want to add a planned delivery with a date, area and note so that the team knows what is planned.
   - Given the board page, When I submit a valid date, area and note, Then the delivery is saved and appears in the list.
   - Given a missing date or area, When I submit the form, Then the delivery is not saved and I see a friendly validation message.
2. **List deliveries sorted by date**
   - Story: As a staff member, I want to see deliveries in date order so that I can see what is coming next.
   - Given several deliveries with different dates, When I open the board, Then they are listed with the earliest date first.
3. **Delete a delivery**
   - Story: As a staff member, I want to delete a delivery so that cancelled plans disappear.
   - Given a listed delivery, When I click Delete, Then it is removed and no longer appears in the list.
4. **Weather banner**
   - Story: As a staff member, I want to see the current Hong Kong temperature and humidity at the top of the page so that I know whether candles may soften.
   - Given the HKO API responds, When I load the page, Then the banner shows the temperature (°C) from the Hong Kong Observatory station and the humidity (%).
   - Given the HKO API is slow, down or returns unexpected data, When I load the page, Then the page still loads, the banner says "Weather unavailable", and the board works normally.
5. **POC banner and no login**
   - Story: As a staff member, I want to use the board without signing in.
   - Given any page, When it loads, Then the template's POC banner is shown and no login is requested.

## Out of scope
- Editing deliveries
- Login or user accounts
- Notifications (email or SMS)
- Weather forecasts
- Soften warning thresholds
- Any outside host other than `data.weather.gov.hk`

## Data model
**deliveries** (Firestore collection)

| Field | Type | Notes |
|---|---|---|
| id | string | Firestore document ID, generated |
| date | string (ISO `YYYY-MM-DD`) | Required. Sorting by this field gives date order. |
| area | string | Required, trimmed, max 100 characters |
| note | string | Optional, max 500 characters |
| created_at | timestamp | Set by the server. Used as a tie-breaker when sorting. |

The weather reading is not stored. It is held only in a short in-memory cache.

## Pages and endpoints
| Path | Purpose | Who uses it |
|---|---|---|
| `GET /` | Board page: weather banner, add form, list of deliveries sorted by date | Staff |
| `POST /deliveries` | Validate and create a delivery, then redirect to `/` | Staff |
| `POST /deliveries/{id}/delete` | Delete a delivery, then redirect to `/` | Staff |
| `GET /health` | Template health endpoint (unchanged) | Platform and CI |

## External services
| Host | Endpoint URL | What the app reads | When slow or down |
|---|---|---|---|
| data.weather.gov.hk | `https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=en` (GET, no key) | The temperature of the Hong Kong Observatory station from `temperature.data`, and the humidity value from `humidity.data` | The banner shows "Weather unavailable right now". The page and the board still work. |

The server makes the call, not the browser. The call uses GET only, with a timeout of about 3 seconds and an in-memory cache of about 5 minutes. Any error, timeout, non-200 response or missing field gives the fallback.

## Test plan
**Automated tests** (pytest with the FastAPI TestClient; the Firestore layer is faked or in-memory; the weather fetch is mocked, with no network):
- Creating a delivery with valid data returns a redirect, and the delivery then appears on `/`.
- A missing date or area is rejected and nothing is stored.
- Deliveries inserted out of order are rendered in ascending date order.
- Deleting a delivery removes it from the list. Deleting an unknown ID does not crash the app.
- Weather parser: given a sample HKO JSON, it picks the Hong Kong Observatory station temperature and the humidity value.
- With a mocked success, `/` contains the temperature and humidity.
- With a mocked timeout, an HTTP error or malformed JSON, `/` returns 200 and contains "Weather unavailable", and the board still lists deliveries.
- The cache means a second request within the cache window does not call the fetcher again.
- `/` contains the POC banner, and `/health` still returns OK.

**Manual UAT checklist (staging):**
1. Open the site. There is no login, and the POC banner is visible.
2. The top banner shows the current Hong Kong temperature and humidity.
3. Add three deliveries with dates out of order. They are listed earliest first.
4. Submit the form with the area empty. A friendly message appears and nothing is added.
5. Delete one delivery. It disappears, and it is still gone after a refresh.
6. If a way to simulate a weather outage is available, check that the banner says weather is unavailable and the board still works.

## Risks and guardrails
- **Outbound calls:** Only `data.weather.gov.hk` is allowed, with GET only, a timeout, a short cache and a friendly fallback. Tests must never touch the network.
- **Unexpected HKO JSON shape:** Parse defensively and fall back to "Weather unavailable" if the station or humidity is missing.
- **Station name matching:** Match "Hong Kong Observatory" exactly. If it is absent, show the fallback rather than guessing.
- **No secrets:** There are no API keys, no auth, no email and no payments.
- **User input:** Jinja2 autoescaping stays on. Validate and trim inputs, and limit their length.
- **Scope creep:** There is no edit feature and no warning thresholds, so the build fits in one session.
- **Template files:** Keep the banner, health endpoint, Dockerfile and CI files unchanged.

## Builder instructions
1. Read the template's README and rules. Locate the app module, the Firestore access layer, the templates folder and the existing tests. Do not modify the banner, the health endpoint, the Dockerfile or the CI files.
2. Add a `weather.py` module:
   - Use `httpx` or the template's HTTP client, whichever is already available. Only the host in the URL above is allowed.
   - Add `get_weather()` to perform a GET with a 3-second timeout.
   - Parse the temperature for the "Hong Kong Observatory" place in `temperature.data`, and the value in `humidity.data[0]`.
   - Return a small result such as `{temp, humidity}`, or `None` on any failure.
   - Cache the result in memory for about 5 minutes.
3. Add the deliveries data functions to the Firestore layer: `list_deliveries()` (sorted by `date`, then `created_at`), `add_delivery()` and `delete_delivery()`. Make them swappable or fakeable for tests.
4. Add the routes `GET /`, `POST /deliveries` and `POST /deliveries/{id}/delete`, with validation (date parses as ISO, area is non-empty, length limits). On `GET /`, pass the weather result to the template.
5. Build the Jinja2 templates by extending the template's base layout, which keeps the POC banner:
   - A weather banner block at the top that shows either "Hong Kong now: 28.5 °C, humidity 80%" or "Weather unavailable".
   - An add form with a date input, an area input and a note input.
   - A table or list of deliveries, each with a Delete button (a POST form).
   - An empty-state message.
6. Write the pytest tests listed in the test plan, using a fake store and a monkeypatched weather fetcher. Make sure no test makes a real network call.
7. Run the full test suite and fix any failures. Confirm that `/health` and the POC banner are unchanged.
8. Update the README briefly with the feature list and the single external host.
