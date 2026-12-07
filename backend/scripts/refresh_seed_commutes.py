"""One-off: replace the seed listings' commute minutes and coordinates with ORS results.

Run by the owner (needs the ORS key and network):

    cd backend && uv run python scripts/refresh_seed_commutes.py

For each seed in app/data.py this geocodes "<address>, <neighborhood>, CA", asks
ORS for driving minutes to both work places, then rewrites the minutes and
latitude/longitude in place. Every lookup happens before anything is written, so
a failure leaves data.py untouched. The key is never printed.
"""

import re
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.commute import (  # noqa: E402
    CommuteUnavailable,
    listing_geocode_text,
    workplace_coordinates,
)
from app.config import load_ors_api_key  # noqa: E402
from app.ors import OrsClient, OrsError  # noqa: E402

DATA_PATH = BACKEND_DIR / "app" / "data.py"

_BLOCK_START = re.compile(r"^[ \t]*Property\(", re.MULTILINE)


class RefreshError(Exception):
    """A lookup failed; nothing was changed."""


def _field(block: str, name: str) -> str:
    match = re.search(rf'\b{name}=\s*"([^"]*)"', block)
    if match is None:
        raise RefreshError(f"could not find {name} in a seed listing")
    return match.group(1)


def _replace_number(block: str, name: str, value: float | int) -> str:
    new, count = re.subn(rf"(\b{name}=\s*)-?[\d.]+", lambda m: f"{m.group(1)}{value}", block, count=1)
    if count != 1:
        raise RefreshError(f"could not find {name} in a seed listing")
    return new


def refresh_seed_text(text: str, ors: OrsClient) -> tuple[str, list[str]]:
    """Return (new data.py text, per-listing summary lines). Raises RefreshError."""
    starts = [m.start() for m in _BLOCK_START.finditer(text)]
    if not starts:
        raise RefreshError("no seed listings found")
    bounds = [*starts, len(text)]

    try:
        work = workplace_coordinates(ors)
    except CommuteUnavailable as exc:
        raise RefreshError(f"work address lookup failed ({exc.reason})") from None

    pieces = [text[: starts[0]]]
    summary: list[str] = []
    for begin, end in zip(bounds, bounds[1:]):
        block = text[begin:end]
        address = _field(block, "address")
        neighborhood = _field(block, "neighborhood")
        try:
            origin = ors.geocode(listing_geocode_text(address, neighborhood))
            if origin is None:
                raise RefreshError(f"{address}: address could not be located")
            stefan, kim = ors.driving_minutes(origin, [work["stefan-work"], work["kim-work"]])
        except OrsError:
            raise RefreshError(f"{address}: routing service unavailable") from None
        if stefan is None or kim is None:
            raise RefreshError(f"{address}: no driving route found")

        block = _replace_number(block, "latitude", origin.lat)
        block = _replace_number(block, "longitude", origin.lon)
        block = _replace_number(block, "stefan_work_minutes", stefan)
        block = _replace_number(block, "kim_work_minutes", kim)
        block = block.replace("  # TODO: real minutes", "")
        pieces.append(block)
        summary.append(f"{address}, {neighborhood}: stefan {stefan} min, kim {kim} min")
    return "".join(pieces), summary


def main() -> int:
    key = load_ors_api_key()
    if key is None:
        print("No ORS key configured; nothing changed.", file=sys.stderr)
        return 1
    try:
        new_text, summary = refresh_seed_text(DATA_PATH.read_text(encoding="utf-8"), OrsClient(key))
    except RefreshError as exc:
        print(f"Refresh failed: {exc}. Nothing changed.", file=sys.stderr)
        return 1
    DATA_PATH.write_text(new_text, encoding="utf-8")
    print("\n".join(summary))
    print(f"Updated {len(summary)} listings in {DATA_PATH.name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
