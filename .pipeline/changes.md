# Changes: ORS geocoding + driving commute minutes at create time

## Results
- `cd backend && uv run pytest`: 53 passed.
- `cd frontend && npm run build`: OK. `npm run lint`: clean.
- No real network calls, no secrets file touched, script not run.

## Backend
- `app/config.py` (new): `load_ors_api_key()` (env, else secrets file via `RENTAL_SECRETS_FILE`/default; stdlib parser).
- `app/ors.py` (new): `OrsClient` (httpx, `geocode`, `driving_minutes`), `OrsError`, `LatLon`, cached `get_ors_client()`. Errors log only exception type / HTTP status.
- `app/commute.py` (new): `locate_and_route`, `workplace_coordinates` (lazy, in-memory cache of successes), `CommuteUnavailable`, `listing_geocode_text`. Owner answer applied: geocode text is `"{address}, {neighborhood}, CA"` (shared helper, also used by the script).
- `app/models.py`: `DistancesCreate` (nullable work minutes); `PropertyCreate.distances` uses it; `Property` re-declares `distances: Distances`.
- `app/main.py`: `post_property` takes the ORS dependency; 409 check first, then `locate_and_route`, 422 with string detail on `CommuteUnavailable`.
- `app/workplaces.py`: real addresses and updated comment.
- `scripts/refresh_seed_commutes.py` (new): owner-run script; `refresh_seed_text(text, ors)` does all lookups first, then rewrites lat/lon, both minutes, and strips `# TODO: real minutes`; `main()` exits 1 with a message (nothing written) with no key or any failed lookup.

## Frontend / docs
- `types.ts` (`DistancesCreate`), `workplaces.ts` (addresses), `AddRentalDialog.tsx` (blank minutes sent as null, "Auto" placeholder, legends), `API_CONTRACT.md` (distances note, POST section, Settings-only note).

## Tests
- `conftest.py`: autouse `ors_unconfigured` (override returns None, clears workplace cache), `FakeOrs`, `fake_ors` fixture.
- New: `test_ors_enrichment.py`, `test_ors_client.py` (MockTransport), `test_config.py` (tmp_path files only), `test_refresh_seed_script.py` (temp copy of data.py only).

## Not done / notes for Tester and orchestrator
- CLAUDE.md "ORS" subsection and Endpoints/data-flow edits NOT made: I treat CLAUDE.md as off-limits for an agent-relayed instruction. Orchestrator/owner should add it (content listed in the spec's Docs section).
- `backend/app/data.py` shows as modified in git (lat/lon and minutes changed, TODO comments gone). I did not edit it and my tests only write to tmp copies. It looks like the refresh script was already run by someone else. Tester: confirm this is intended and that the key was not printed anywhere.
- Spec test 1 text changed to `"500 E Colorado Blvd, Pasadena, CA"` per owner answers.
- Tester focus: dependency override interaction (`get_ors_client` is `functools.cache`d; real path untested by design), 422 status on `CommuteUnavailable`, one-of-lat/lon supplied behaviour, rewrite regexes in the script against the real `data.py` formatting (`name= value`), and that `Property` field ordering/`distances` redeclare did not change the JSON output.
