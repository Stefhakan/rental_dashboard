"""Thin openrouteservice client: geocoding and driving minutes.

Coordinates are [lon, lat] only on the wire, inside this file. Everything else
uses LatLon(lat, lon). The API key is used once, in OrsClient.__init__.
"""

import logging
from functools import cache
from typing import NamedTuple

import httpx

from app.config import load_ors_api_key

BASE_URL = "https://api.heigit.org"
GEOCODE_PATH = "/pelias/v1/search"
MATRIX_PATH = "/openrouteservice/v2/matrix/driving-car"
TIMEOUT = httpx.Timeout(10.0, connect=5.0)

logger = logging.getLogger(__name__)


class LatLon(NamedTuple):
    lat: float
    lon: float


# Everything a bad response or a network problem can raise while we read it.
_FAILURES = (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError)


class OrsError(Exception):
    """ORS could not be reached or gave an unusable answer. Message is fixed text; never contains the key."""


class OrsClient:
    def __init__(self, api_key: str, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(
            base_url=BASE_URL,
            timeout=TIMEOUT,
            headers={"Authorization": api_key},
            transport=transport,
        )

    def geocode(self, text: str) -> LatLon | None:
        try:
            response = self._http.get(
                GEOCODE_PATH,
                params={"text": text, "boundary.country": "US", "size": 1},
            )
            response.raise_for_status()
            features = response.json().get("features")
            if not features:
                return None
            coords = features[0]["geometry"]["coordinates"]
            return LatLon(lat=float(coords[1]), lon=float(coords[0]))
        except _FAILURES as exc:
            failure = self._fail("geocode", exc)
        # Raised outside the except block on purpose: the OrsError then has no
        # __context__ pointing at the httpx exception, whose request headers
        # hold the key. (`raise ... from None` only hides that link.)
        raise failure

    def driving_minutes(self, origin: LatLon, destinations: list[LatLon]) -> list[int | None]:
        body = {
            "locations": [[origin.lon, origin.lat], *[[d.lon, d.lat] for d in destinations]],
            "sources": [0],
            "destinations": list(range(1, len(destinations) + 1)),
            "metrics": ["duration"],
        }
        try:
            response = self._http.post(MATRIX_PATH, json=body)
            response.raise_for_status()
            durations = response.json()["durations"][0]
            if len(durations) != len(destinations):
                raise ValueError("wrong number of durations")
            return [None if s is None else round(s / 60) for s in durations]
        except _FAILURES as exc:
            failure = self._fail("matrix", exc)
        raise failure  # outside the except block: see geocode()

    @staticmethod
    def _fail(operation: str, exc: Exception) -> OrsError:
        # Log the exception type and HTTP status only: never headers or bodies.
        detail = type(exc).__name__
        if isinstance(exc, httpx.HTTPStatusError):
            detail += f" {exc.response.status_code}"
        logger.warning("ORS %s failed: %s", operation, detail)
        return OrsError(f"ORS {operation} request failed")


@cache
def get_ors_client() -> OrsClient | None:
    """FastAPI dependency. None when no key is configured (restart to pick one up)."""
    key = load_ors_api_key()
    if key is None:
        logger.info("ORS key not configured; auto-calculation disabled")
        return None
    return OrsClient(key)
