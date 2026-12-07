"""The two pinned work places that a commute can be scored against.

Keep the addresses in step with frontend/src/workplaces.ts.
"""

from typing import Literal

WorkPlace = Literal["stefan-work", "kim-work"]

# Used when a request does not say which work place to score against.
DEFAULT_WORKPLACE: WorkPlace = "stefan-work"

# Street address of each work place. Display only: commute minutes are hand-entered per listing.
WORKPLACE_ADDRESSES: dict[WorkPlace, str] = {
    "stefan-work": "TBD",
    "kim-work": "TBD",
}
