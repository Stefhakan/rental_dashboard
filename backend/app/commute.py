"""Fills in a new listing's coordinates and work commute minutes via ORS.

Client-supplied values always win over ORS results.
"""

from typing import NamedTuple

from app.models import Distances, PropertyCreate
from app.ors import LatLon, OrsClient, OrsError
from app.workplaces import WORKPLACE_ADDRESSES, WorkPlace


class CommuteUnavailable(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Located(NamedTuple):
    latitude: float | None
    longitude: float | None
    distances: Distances  # the stored model: both minutes are ints


# Work-place coordinates, geocoded lazily and kept for the life of the process.
_workplace_coords: dict[WorkPlace, LatLon] = {}


def clear_workplace_cache() -> None:
    _workplace_coords.clear()


def listing_geocode_text(address: str, neighborhood: str) -> str:
    """The neighborhood is the city; the state is always California."""
    return f"{address}, {neighborhood}, CA"


def workplace_coordinates(ors: OrsClient) -> dict[WorkPlace, LatLon]:
    for wp, address in WORKPLACE_ADDRESSES.items():
        if wp in _workplace_coords:
            continue
        try:
            found = ors.geocode(address)
        except OrsError:
            raise CommuteUnavailable("routing service unavailable") from None
        if found is None:
            raise CommuteUnavailable("a work address could not be located")
        _workplace_coords[wp] = found
    return dict(_workplace_coords)


def locate_and_route(prop: PropertyCreate, ors: OrsClient | None) -> Located:
    lat, lon = prop.latitude, prop.longitude
    stefan = prop.distances.stefan_work_minutes
    kim = prop.distances.kim_work_minutes

    origin = LatLon(lat, lon) if lat is not None and lon is not None else None
    reason = "address could not be located"

    if origin is None and ors is not None:
        try:
            found = ors.geocode(listing_geocode_text(prop.address, prop.neighborhood))
        except OrsError:
            found = None
            reason = "routing service unavailable"
        if found is not None:
            origin = found
            lat, lon = found.lat, found.lon

    if stefan is None or kim is None:
        if ors is None:
            raise CommuteUnavailable("automatic lookup is not configured")
        if origin is None:
            raise CommuteUnavailable(reason)
        work = workplace_coordinates(ors)
        try:
            minutes = ors.driving_minutes(origin, [work["stefan-work"], work["kim-work"]])
        except OrsError:
            raise CommuteUnavailable("routing service unavailable") from None
        if stefan is None:
            stefan = minutes[0]
        if kim is None:
            kim = minutes[1]
        if stefan is None or kim is None:
            raise CommuteUnavailable("no driving route found")

    return Located(
        lat,
        lon,
        Distances(
            stefan_work_minutes=stefan,
            kim_work_minutes=kim,
            grocery_miles=prop.distances.grocery_miles,
            park_miles=prop.distances.park_miles,
        ),
    )
