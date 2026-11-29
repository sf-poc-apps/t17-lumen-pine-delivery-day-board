## Change summary
Two small UI additions. (1) The weather banner shows the time of the HKO observation next to the temperature. (2) Every page shows a short footer line: "Built by the software factory POC". There are no new hosts, endpoints, or data stored. The only external call stays the existing GET to `data.weather.gov.hk`.

## Changes

1. **Show the observation time in the weather banner**
   - In `weather.py`, also read the observation time from the same `rhrread` response. Use `temperature.recordTime`, which is an ISO 8601 timestamp with a timezone offset. Do not add any new request.
   - Return `{temp, humidity, observed_at}`. Parse the time defensively.
   - If `recordTime` is missing or unparseable, still show the temperature and humidity and leave out the time. Do not fall back to "Weather unavailable" for this reason alone.
   - Display the time as Hong Kong local time in `HH:MM` format, for example "Hong Kong now: 28.5 °C (as of 14:40), humidity 80%".
   - The cache keeps working as before. The cached value includes the observation time.
   - Acceptance criteria:
     - Given a sample HKO JSON with `temperature.recordTime` of `2024-05-01T14:40:00+08:00`, when `/` loads, then the banner contains "14:40" next to the temperature.
     - Given the JSON has no `recordTime`, when `/` loads, then the banner shows the temperature and humidity without a time, and the page returns 200.
     - Given a failure, timeout, or malformed JSON, when `/` loads, then the banner still says "Weather unavailable".
     - A second request inside the cache window does not call the fetcher again.

2. **Add a footer line**
   - Add a footer element in the app's page template, inside the block that extends the base layout. Use the exact text "Built by the software factory POC".
   - Do not edit the template's base layout or its POC banner. If the footer cannot be added without editing the base layout, add it in the app's own board template.
   - Acceptance criteria:
     - Given `GET /`, then the response contains "Built by the software factory POC".
     - The POC banner is still present, and `/health` is unchanged.

## Tests to add or update
- Update the weather parser test. A sample JSON with `recordTime` must give `observed_at` and the correct temperature and humidity.
- Add a parser test for a missing or invalid `recordTime`. The temperature and humidity are still returned, and `observed_at` is empty.
- Update the success test for `/`. It must check that the banner contains the temperature, the humidity, and the formatted time.
- Keep the failure tests (timeout, HTTP error, malformed JSON) and the cache test. Update them for the new result shape.
- Add a test that `/` contains the footer text.
- Confirm that the POC banner and `/health` tests still pass.
- All tests stay mocked, with no network calls.

## Out of scope
- Any new external host, endpoint, or extra API call
- Weather forecasts or soften warning thresholds
- Storing weather data
- Changes to the base layout, the POC banner, the health endpoint, the Dockerfile, or the CI files
- Time zone selection or localization options
- Any other UI redesign
