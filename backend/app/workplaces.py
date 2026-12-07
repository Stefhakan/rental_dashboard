"""The two pinned work places that a commute can be scored against.

Keep the addresses in step with frontend/src/workplaces.ts.
"""

from typing import Literal

WorkPlace = Literal["stefan-work", "kim-work"]

# Used when a request does not say which work place to score against.
DEFAULT_WORKPLACE: WorkPlace = "stefan-work"

# Street address of each work place. Geocoded via ORS (lazily, cached in memory)
# when commute minutes are auto-calculated. Keep in step with frontend/src/workplaces.ts.
WORKPLACE_ADDRESSES: dict[WorkPlace, str] = {
    "stefan-work": "3 Morgan, Irvine, CA 92618",
    "kim-work": "100 N Sepulveda Blvd, El Segundo, CA 90245",
}
