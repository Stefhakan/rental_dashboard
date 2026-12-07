VERDICT: SHIP

Scope: the ORS feature (config.py, ors.py, commute.py, models/main changes, refresh script, tests, frontend/docs). The earlier commute-selector feature was already reviewed and is not re-assessed here.

Verified
- `uv run pytest`: 61 passed. `npm run build` OK, `npm run lint` clean.
- Matches spec plus OWNER ANSWERS: the geocode text is `"{address}, {neighborhood}, CA"` from one shared helper (`listing_geocode_text`) that both the POST and the script use. A missing key or failed lookup gives 422 with a string detail and saves nothing. If geocoding fails while both minutes were supplied, the listing is still saved (201) with the client's coordinates.
- 409 check: it runs before `locate_and_route`. `Depends(get_ors_client)` only loads the key once (cached) and makes no network call. A test asserts zero ORS calls on a duplicate.
- [lon, lat]: this ordering is used only inside ors.py, for the geocode coordinates and the matrix `locations`. The client tests assert the exact wire body and the parsed LatLon.
- Null matrix durations become None, then "no driving route found" only when that value was actually needed. Supplied minutes still win. A wrong-length `durations` list raises OrsError.
- An empty Pelias `features` list returns None. Wrong shapes, bad JSON, timeouts and 4xx/5xx all become OrsError with fixed text. `from None` hides the httpx exception in tracebacks.
- Timeouts: `httpx.Timeout(10.0, connect=5.0)` on the one shared Client, with no retries.
- Key exposure: the key lives only in the httpx Client's default headers. There is no `__repr__` and no other stored attribute. Logs record the operation name, exception type and status code only. OrsError and CommuteUnavailable messages are fixed text. 422 details contain only the reason phrase. config.py never writes to `os.environ` and logs nothing. httpx's own INFO request log prints the URL, which holds the address but not the key (the key is sent in a header).
- Refresh script: it does every lookup (work places, then each seed's geocode and matrix) before any write. `DATA_PATH.write_text` runs only after `refresh_seed_text` succeeds. With no key it exits 1 and writes nothing. It prints addresses and minutes, never the key. Its tests use a SAMPLE string or a tmp_path copy with `DATA_PATH` monkeypatched, and they never touch the real data.py.
- Test isolation: an autouse fixture makes the ORS client "unconfigured" in every test. `fake_ors` replaces it. OrsClient tests use MockTransport only. Config tests always point `RENTAL_SECRETS_FILE` at tmp_path and delete `ORS_API_KEY`. No test can reach the network or the real secrets file.
- Property JSON field order is unchanged after `distances` was re-declared. Frontend types, the dialog, workplaces.ts, API_CONTRACT.md and CLAUDE.md (ORS subsection, Endpoints, data flow) all match the spec.

Non-blocking notes (optional follow-ups)
1. backend/app/ors.py: `raise ... from None` still leaves the httpx exception on `OrsError.__context__`, and that exception's `.request.headers` holds the key. Nothing in the code reads or logs it today. If anyone later adds `logger.exception` or Sentry-style capture, check that it respects `__suppress_context__`.
2. backend/app/ors.py `get_ors_client`: a key containing non-ASCII characters would raise inside httpx header encoding when the server starts (the exception object holds the value). This is unlikely with a real ORS key. Could be guarded with an `isascii()` check in config.py.
3. No test asserts the absence of the key in log output (caplog). The code is clearly fine, but a caplog test on the failure paths would lock that in.
4. scripts/refresh_seed_commutes.py: a seed with `latitude= None` would make the whole run fail with "could not find latitude" (safe, since nothing is written). This does not apply to the current data.py.
5. When ORS is configured, every POST geocodes the rental even if both minutes are given. This is as specified, but it adds up to about 10 s of latency in the worst case.
