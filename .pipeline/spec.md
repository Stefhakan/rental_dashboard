# Spec: openrouteservice (ORS) geocoding + driving commute minutes at create time

Feature: when a rental is POSTed, the backend geocodes its address (fills `latitude`/`longitude`, so it shows on the map) and makes ONE driving Matrix call to both work places to fill `distances.stefan_work_minutes` / `distances.kim_work_minutes`. Profile `driving-car` only. Scoring is unchanged. The owner asked the pipeline to write the backend code for this feature.

Out of scope (do not add): isochrones, route lines, POI/grocery/park auto-fill, other travel modes, transit, live traffic, retries, persistence, recomputing seed listings, ORS calls on GET, a Settings UI.

## SECRET HANDLING (every agent: Planner, Coder, Tester, Reviewer)

- The owner creates the key file himself, outside the repo: `~/.config/rental-dashboard/secrets.env`, with a line `ORS_API_KEY=...`.
- **No agent may read, create, edit, cat, list the contents of, or print that file, or print the key.** Do not run `env`, `printenv`, `echo $ORS_API_KEY`, `set`, or anything else that would show the key. Do not start the server against real ORS or make any real ORS network call. Live checking is the owner's job.
- Tests use fake keys only (e.g. `"test-key"`), and every key-loading test points `RENTAL_SECRETS_FILE` at a `tmp_path` file, so the real file is never read.
- The key must never be logged, put in an exception message, returned in any response, or sent to the frontend. All ORS calls happen server-side.

## OWNER ANSWERS (2026-12-06) - these override the defaults below where they differ

All open questions are RESOLVED. Proceed.

1. Use the default (422 with a plain-string `detail`, nothing saved).
2. CHANGED: the city is the listing's `neighborhood` (as in `backend/app/data.py`) and the state is always California. Geocode text is `f"{address}, {neighborhood}, CA"` with `boundary.country=US`, `size=1`, first feature accepted. Apply the same rule everywhere the backend geocodes a listing.
3. Use the default (save silently with null coordinates).

ADDITIONAL REQUIREMENT from the owner: the seed listings in `backend/app/data.py` must use ORS-determined minutes (both `stefan_work_minutes` and `kim_work_minutes`; the score already picks one by the `commute_to` selection) instead of the hand-copied TODO values. Implementation decision (made by the orchestrator to protect the API quota and keep tests offline): do NOT call ORS at app startup or import time. Instead add a one-off script `backend/scripts/refresh_seed_commutes.py` (run by the OWNER as `cd backend && uv run python scripts/refresh_seed_commutes.py`) that reuses `app.config`/`app.ors`/`app.commute` to geocode each seed (address, neighborhood, CA) and the two work places, run the Matrix call, and rewrite the minutes (and latitude/longitude, if the seeds have those fields) in `backend/app/data.py` in place, printing a per-listing summary (never the key). It must exit non-zero with a clear message, changing nothing, if no key is configured or any lookup fails. Agents must NOT run this script (it needs the real key and network). Until the owner runs it, the seed values stay as they are; remove the "# TODO: real minutes" comments only via the script's rewrite, or replace them with a comment pointing at the script. Tests must cover the script's rewrite logic with the fake ORS and a temporary copy of data.py, never the real file.

## OPEN QUESTIONS (the design below uses the **(default)**; the owner approved the overall design, so proceed with the defaults unless told otherwise)

1. **Status when minutes are missing and can't be auto-calculated** (no key, ORS down/timeout, address not found, no route). **(default)** `422` with a plain-string `detail` that says why and asks for manual minutes. Nothing is saved. (Alternative: 502/503 for upstream failures.)
2. **Geocode query text.** Seed/fixture addresses have no city (e.g. "500 E Colorado Blvd"), so a US-wide search on the bare street is likely to hit the wrong city. **(default)** `text = f"{address}, {neighborhood}"` plus `boundary.country=US`, `size=1`, and `features[0]` is accepted as-is (no confidence check).
3. **Geocode failure when the client supplied both minutes.** **(default)** Save silently (201) with whatever coordinates the client sent (usually null, so no map pin). No warning field in the response.

## Decisions (already made, no need to ask)

- **Work-place coordinates: geocoded at runtime, lazily, then cached in memory for the life of the process.** No coordinates are hard-coded (none were provided; do not invent any). They are geocoded only the first time a Matrix call is actually needed, which costs at most 2 geocode calls per server start. Only successes are cached; a failed work-place geocode is retried on the next create that needs it.
- **Key loading: a small stdlib parser, no new dependency.** `python-dotenv` 1.2.3 is in `backend/uv.lock`, but only as a transitive dependency (via `uvicorn[standard]` / `pydantic-settings`), not a direct one. Relying on it is fragile, and a 15-line parser is enough. Do not edit `pyproject.toml`.
- **HTTP: `httpx` (sync `httpx.Client`).** It is already in the lock file via `fastapi[standard]`. Do NOT add the `openrouteservice` PyPI package. The endpoint stays a sync `def`, like the current code.
- **Order inside POST:** pydantic validation → 409 duplicate check (unchanged, FIRST) → geocode (if needed) → matrix (if needed) → save. A duplicate never costs quota.
- **Client values override ORS:** a supplied lat+lon pair skips the rental geocode. Each supplied minutes value wins over the Matrix result for that field. If both minutes are supplied, no Matrix call is made.

## Backend

### New file `backend/app/config.py`

```python
DEFAULT_SECRETS_FILE = "~/.config/rental-dashboard/secrets.env"

def load_ors_api_key() -> str | None: ...
```
1. `os.environ.get("ORS_API_KEY", "").strip()`: if non-empty, return it.
2. Otherwise the path is `os.environ.get("RENTAL_SECRETS_FILE") or DEFAULT_SECRETS_FILE`, run through `Path(...).expanduser()`. Read it with `read_text(encoding="utf-8")`. On any `OSError` (missing, unreadable), return `None`.
3. Parse line by line: skip blank lines and lines starting with `#`, strip an optional leading `export `, `partition("=")`. If the stripped name is `ORS_API_KEY`, strip the value and one pair of matching surrounding `'` or `"` quotes, then return it, or `None` if empty.
4. Return `None` if not found.
- Do NOT write to `os.environ`. Do not log the path, the file contents, or the key. Module docstring style: copy `backend/app/scoring.py`.

### New file `backend/app/ors.py`

```python
BASE_URL = "https://api.heigit.org"
GEOCODE_PATH = "/pelias/v1/search"
MATRIX_PATH = "/openrouteservice/v2/matrix/driving-car"
TIMEOUT = httpx.Timeout(10.0, connect=5.0)

class LatLon(NamedTuple):
    lat: float
    lon: float

class OrsError(Exception):
    """ORS could not be reached or gave an unusable answer. Message is fixed text; never contains the key."""

class OrsClient:
    def __init__(self, api_key: str, transport: httpx.BaseTransport | None = None) -> None
    def geocode(self, text: str) -> LatLon | None
    def driving_minutes(self, origin: LatLon, destinations: list[LatLon]) -> list[int | None]

def get_ors_client() -> OrsClient | None   # FastAPI dependency
```
- `__init__` builds ONE `httpx.Client(base_url=BASE_URL, timeout=TIMEOUT, headers={"Authorization": api_key}, transport=transport)`. This is the only place the key is used. Do not store the key in any other attribute, and do not add a `__repr__` that could show it. `transport` exists only so tests can pass `httpx.MockTransport`.
- `geocode`: `GET GEOCODE_PATH` with params `{"text": text, "boundary.country": "US", "size": 1}`. Read `features[0].geometry.coordinates`, which is **[lon, lat]**, and return `LatLon(lat=coords[1], lon=coords[0])`. An empty or missing `features` list returns `None`.
- `driving_minutes`: `POST MATRIX_PATH` with JSON `{"locations": [[o.lon, o.lat], *[[d.lon, d.lat] for d in destinations]], "sources": [0], "destinations": [1..len(destinations)], "metrics": ["duration"]}`. Take `durations[0]`, which is seconds. For each entry, return `round(seconds / 60)`, or `None` if the entry is `null`. The result is the same length and order as `destinations`.
- Errors in both methods: call `response.raise_for_status()`. Catch `httpx.HTTPError` (covers timeouts, connection errors, and 4xx/5xx including 401/403), `ValueError` (bad JSON), and `KeyError`/`IndexError`/`TypeError` (unexpected shape), then `raise OrsError("<fixed text>") from None`. Log one `logging.getLogger(__name__).warning(...)` with the operation and the exception type name / HTTP status only. Never log headers, the key, or response bodies.
- `get_ors_client`: decorate with `functools.cache`. Calls `load_ors_api_key()`. Returns `None` if there is no key (log one info line, "ORS key not configured; auto-calculation disabled"), else `OrsClient(key)`. A key added later needs a server restart; document this in CLAUDE.md.

### New file `backend/app/commute.py`

```python
class CommuteUnavailable(Exception):
    def __init__(self, reason: str) -> None   # stores .reason, a short user-safe phrase

class Located(NamedTuple):
    latitude: float | None
    longitude: float | None
    distances: Distances            # the stored model: both minutes are ints

def workplace_coordinates(ors: OrsClient) -> dict[WorkPlace, LatLon]
def clear_workplace_cache() -> None    # for tests
def locate_and_route(prop: PropertyCreate, ors: OrsClient | None) -> Located
```
- Module-level cache `_workplace_coords: dict[WorkPlace, LatLon] = {}`.
- `workplace_coordinates`: for each key in `WORKPLACE_ADDRESSES` that is not cached, call `ors.geocode(WORKPLACE_ADDRESSES[wp])` (the full address, no neighborhood). Cache only results that are not `None`. `OrsError` → `CommuteUnavailable("routing service unavailable")`. A `None` result → `CommuteUnavailable("a work address could not be located")`.
- `locate_and_route` logic (follow it exactly):
  1. `lat, lon = prop.latitude, prop.longitude`. `stefan, kim = prop.distances.stefan_work_minutes, prop.distances.kim_work_minutes`.
  2. `origin = LatLon(lat, lon)` if both are non-None, else `None`.
  3. If `origin is None` and `ors is not None`: `ors.geocode(f"{prop.address}, {prop.neighborhood}")`. On success, set `origin` and `lat, lon`. On `None`, remember the reason `"address could not be located"`. On `OrsError`, remember `"routing service unavailable"`. If geocoding fails, keep the client's `lat`/`lon` values unchanged, as today.
  4. If `stefan is None or kim is None`:
     - `ors is None` → raise `CommuteUnavailable("automatic lookup is not configured")`.
     - `origin is None` → raise `CommuteUnavailable(<reason from step 3>)`.
     - `work = workplace_coordinates(ors)`. Then `minutes = ors.driving_minutes(origin, [work["stefan-work"], work["kim-work"]])` (fixed order; index 0 = stefan, 1 = kim). `OrsError` → `CommuteUnavailable("routing service unavailable")`.
     - Fill only the missing ones: `if stefan is None: stefan = minutes[0]`, same for kim.
     - If either is still `None` → `CommuteUnavailable("no driving route found")`.
  5. Return `Located(lat, lon, Distances(stefan_work_minutes=stefan, kim_work_minutes=kim, grocery_miles=prop.distances.grocery_miles, park_miles=prop.distances.park_miles))`.

### `backend/app/models.py`

- Add `DistancesCreate` (request): `stefan_work_minutes: int | None = Field(default=None, ge=0)`, the same for `kim_work_minutes`, and `grocery_miles`/`park_miles` exactly as in `Distances`. Docstring: blank minutes are auto-calculated.
- `Distances` (stored/returned) is unchanged: both minutes are required ints.
- `PropertyCreate.distances: DistancesCreate`. `Property` re-declares `distances: Distances`, so stored objects always have int minutes and scoring code is untouched. Seed data in `data.py` already builds `Distances`, so it still validates.

### `backend/app/main.py` — `post_property` only (do not touch `get_property`, including its known unknown-`sort` bug)

```python
def post_property(
    new_property: PropertyCreate,
    ors: Annotated[OrsClient | None, Depends(get_ors_client)],
):
```
- Duplicate check: unchanged and first.
- `try: located = locate_and_route(new_property, ors)`, `except CommuteUnavailable as exc:` → `HTTPException(422, detail=f"Could not calculate commute minutes automatically ({exc.reason}). Enter the Stefan work and Kim work minutes by hand.")`. Nothing is appended.
- `stored = Property(**{**dict(new_property), "latitude": located.latitude, "longitude": located.longitude, "distances": located.distances})`. Keep the existing comment about `dict()` vs `model_dump()`. Replacing `distances` is required because a `DistancesCreate` instance won't validate as `Distances`.

### `backend/app/workplaces.py`

- `"stefan-work": "3 Morgan, Irvine, CA 92618"`, `"kim-work": "100 N Sepulveda Blvd, El Segundo, CA 90245"`.
- Replace the "Display only..." comment: the addresses are geocoded via ORS (lazily, cached in memory) when commute minutes are auto-calculated. Keep them in step with `frontend/src/workplaces.ts`.

### `backend/app/data.py`

No change. Seed minutes, coordinates and `# TODO` comments stay as they are.

## Tests (no real network, ever)

### `backend/tests/conftest.py`

Add an autouse fixture, next to `reset_store`, that:
- sets `app.dependency_overrides[get_ors_client] = lambda: None` (ORS "not configured" by default) and clears it after `yield`;
- calls `commute.clear_workplace_cache()`.

Existing tests send both minutes, so they keep passing unchanged with lat/lon null. Add a `FakeOrs` class here, plus a fixture `fake_ors` that installs it as the override and returns it. It needs:
- `geocode(text)` → looks up a dict `text → LatLon | None | OrsError`, raising when the value is an `OrsError`. The default for an unknown text is a fixed `LatLon`.
- `driving_minutes(origin, destinations)` → returns a configurable list, or raises a configurable `OrsError`.
- It records every call (`geocode_calls: list[str]`, `matrix_calls: list[tuple]`).

### Existing `backend/tests/test_post_property.py` and `test_commute_to.py`

Must pass with no edits. `test_post_missing_minutes_field_returns_422` still holds: ORS is unconfigured, so missing minutes give 422.

### New `backend/tests/test_ors_enrichment.py` (style: `test_post_property.py`, arrange/act/assert spacing)

1. Both minutes and lat/lon omitted → 201. lat/lon come from the fake. Minutes come from the fake's matrix. The geocode text is `"500 E Colorado Blvd, Pasadena"`. The two work addresses were geocoded, and the matrix origin/destinations are in the right order.
2. Both minutes given → no matrix call, but the rental is still geocoded and lat/lon filled.
3. Only `kim_work_minutes` given → one matrix call. The client's kim value wins, and stefan is filled from the matrix.
4. lat+lon given → no geocode for the rental, and the matrix origin equals the client's coords.
5. Duplicate address → 409, and the fake recorded zero calls of any kind for the second POST.
6. Unconfigured (default override) + both minutes → 201, lat/lon null.
7. Unconfigured + minutes missing → 422. `detail` is a string containing "not configured". `total` is unchanged.
8. Geocode returns `None`: minutes missing → 422 ("could not be located"); minutes given → 201 with null coords.
9. Geocode raises `OrsError`, and separately the matrix raises `OrsError`, with minutes missing → 422 ("unavailable").
10. Matrix returns `[25, None]`: kim missing → 422 ("no driving route"); kim given → 201.
11. Work-place cache: two successful creates → each work address geocoded exactly once in total. If a work-address geocode returns `None` on the first create (422), the next create geocodes it again.
12. Scores use the filled minutes: the POST response's `scores.commute == score_between(filled_stefan, COMMUTE_BEST_MINUTES, COMMUTE_WORST_MINUTES)`.

### New `backend/tests/test_ors_client.py` (uses `OrsClient("test-key", transport=httpx.MockTransport(handler))`)

- Geocode: the request is GET to `https://api.heigit.org/pelias/v1/search`, the `Authorization` header is `test-key`, and the params `text`, `boundary.country=US`, `size=1` are present. A `[lon, lat]` response becomes `LatLon(lat, lon)`. Empty `features` → `None`.
- Matrix: POST to `/openrouteservice/v2/matrix/driving-car` with the exact JSON body (lon/lat order, `sources [0]`, `destinations [1, 2]`, `metrics ["duration"]`). Seconds are rounded to minutes (e.g. 1830 → 30, 1890 → 32). `null` → `None`.
- HTTP 500, HTTP 401, a handler raising `httpx.ReadTimeout`, a non-JSON body, and a JSON body of the wrong shape each → `OrsError`. `"test-key"` does not appear in `str(error)`.

### New `backend/tests/test_config.py` (always `monkeypatch.setenv("RENTAL_SECRETS_FILE", str(tmp_path / "secrets.env"))` and `monkeypatch.delenv("ORS_API_KEY", raising=False)` first)

- An env var set wins over the file. The file is used when the env var is absent or blank. A missing file → `None`. Comments, blank lines, `export ORS_API_KEY=...`, quoted values, and other keys in the file are all handled. `ORS_API_KEY=` (empty) → `None`.

## Frontend

### `frontend/src/types.ts`
- Add `DistancesCreate` with `stefan_work_minutes?: number | null` and `kim_work_minutes?: number | null`; `grocery_miles` and `park_miles` are the same as in `Distances`. Comment: "blank = calculated by the backend (ORS driving)". Mirrors `DistancesCreate` in models.py.
- `PropertyCreate.distances: DistancesCreate`. `Property.distances` stays `Distances`.

### `frontend/src/workplaces.ts`
Set the addresses to the same two strings as the backend.

### `frontend/src/components/AddRentalDialog.tsx`
- `toPayload`: the two minutes use `optionalNumber(...)`, so blank is sent as `null`.
- The two work-minute inputs: remove `required` and add `placeholder="Auto"`. Keep `min={0}` and `step={1}`.
- Distances legend: `Distances <span className="muted">— leave work minutes blank to auto-calculate (driving, no traffic)</span>`, the same pattern as the existing "Optional" legend.
- Optional legend text: change "no coordinates means no map pin" to "leave coordinates blank to look them up from the address".
- No new CSS. The error banner already shows a string `detail` (422/409) through `errorMessage` in `api.ts`, so no change is needed there.

No other frontend files change. Card, table, details and the FilterBar title already read `distances.*_minutes` and `WORKPLACES[].address`.

## Docs

- `frontend/API_CONTRACT.md`: in the `distances` field note, replace "(hand-entered)" with "(driving, free-flow, from ORS at creation, or entered by hand)". Add a short `## POST /api/properties` section: body = `PropertyCreate`. `distances.stefan_work_minutes` / `kim_work_minutes` and `latitude` / `longitude` are optional. Blank values are filled server-side via ORS; supplied values win. Responses: 201 → `Property`; 409 for a duplicate address (checked before any ORS call); 422 for validation errors (list `detail`) or when minutes are missing and can't be calculated (string `detail`). Replace the outdated "Not yet called by the UI" paragraph with one saying only **Settings** is still unwired.
- `CLAUDE.md`: add an "ORS (openrouteservice)" subsection covering:
  - base URL `https://api.heigit.org`, `driving-car` only;
  - calls happen only in POST, after the 409 check, never on GET (quota: about 500 matrix / 1000 geocode per day);
  - work addresses are geocoded lazily and cached in memory;
  - the key comes from `ORS_API_KEY` env, else from `~/.config/rental-dashboard/secrets.env` (override with `RENTAL_SECRETS_FILE`), and is read once per process, so restart after adding it;
  - **agents must never read, create or print that file or the key**;
  - tests override `get_ors_client` (conftest autouse = unconfigured; `fake_ors` fixture) and `OrsClient` takes an `httpx.MockTransport`.

  Update the "Endpoints" line to mention the 422 when minutes can't be calculated. Update the frontend data-flow sentence: blank minutes/coordinates are filled by the backend.

## Edge cases checklist

- Duplicate → 409 with zero ORS calls.
- No key → POST works when both minutes are given (coords null unless supplied). Minutes missing → 422 string detail.
- Only one of lat/lon supplied → treated as not supplied for geocoding. If geocoding fails, the client's values are stored as sent (current behaviour).
- Matrix `null` for a destination whose minutes the client supplied → fine (201).
- Rounding uses Python `round()`. 0 seconds → 0 minutes (valid, `ge=0`).
- A failed request saves nothing, so `total` is unchanged.
- Coordinate order: [lon, lat] only on the wire, inside `ors.py`. Everything else uses `LatLon(lat, lon)`.
- Worst-case latency is 4 sequential calls (rental geocode, 2 work geocodes on first use, matrix), each bounded by `TIMEOUT`. No retries.
- `npm run build`, `npm run lint`, and `uv run pytest` all pass.
