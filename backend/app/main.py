from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException, Query, status
from app.commute import CommuteUnavailable, locate_and_route
from app.ors import OrsClient, get_ors_client
from app.models import Property, PropertyCreate, PropertyListResponse
from app.data import prop_results
from app.workplaces import DEFAULT_WORKPLACE, WorkPlace

app = FastAPI()

@app.get("/api/properties", response_model=PropertyListResponse)

def get_property(
    min_rent: Annotated[int, Query()],
    max_rent: Annotated[int, Query()],
    min_bedrooms: Annotated[int, Query()],
    cats_allowed: Annotated[bool, Query()] = None,
    sort: Annotated[str, Query()] = 'overall',
    commute_to: Annotated[WorkPlace, Query()] = DEFAULT_WORKPLACE,
):
    
    proper_list= []

    for i in prop_results:
        if i.rent >= min_rent and i.rent <= max_rent and i.bedrooms >= min_bedrooms and (cats_allowed is None or i.cats_allowed):
            proper_list.append(i)

    # Copies, so the stored objects in prop_results are never mutated.
    proper_list = [p.model_copy(update={"commute_to": commute_to}) for p in proper_list]

    if sort == "overall":
        new_list_sorted = sorted(proper_list, key=lambda o: o.overall, reverse=True)
    elif sort == "price":
        new_list_sorted = sorted(proper_list, key=lambda p: p.scores.price, reverse=True)
    elif sort == "neighborhood":
        new_list_sorted = sorted(proper_list, key=lambda p: p.scores.neighborhood, reverse=True)
    elif sort == "amenities":
        new_list_sorted = sorted(proper_list, key=lambda p: p.scores.amenities, reverse=True)
    elif sort == "commute":
        new_list_sorted = sorted(proper_list, key=lambda p: p.scores.commute, reverse=True)
    else:
        prop_list= {
        "total": len(prop_results),
        "count": len(proper_list),
        "results": proper_list
        }

    prop_list= {
    "total": len(prop_results),
    "count": len(proper_list),
    "results": new_list_sorted
    }

    return prop_list


def normalize_address(address: str) -> str:
    """Ignore case and extra whitespace when comparing addresses."""
    return " ".join(address.split()).casefold()


@app.post(
    "/api/properties",
    response_model=Property,
    status_code=status.HTTP_201_CREATED,
)
def post_property(
    new_property: PropertyCreate,
    ors: Annotated[OrsClient | None, Depends(get_ors_client)],
):
    address = normalize_address(new_property.address)
    if any(normalize_address(p.address) == address for p in prop_results):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A property at this address is already saved.",
        )

    try:
        located = locate_and_route(new_property, ors)
    except CommuteUnavailable as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Could not calculate commute minutes automatically ({exc.reason}). "
                "Enter the Stefan work and Kim work minutes by hand."
            ),
        )

    # dict() rather than model_dump(): model_dump() would drop the hand scores,
    # which are marked exclude=True.
    stored = Property(
        **{
            **dict(new_property),
            "latitude": located.latitude,
            "longitude": located.longitude,
            "distances": located.distances,
        }
    )
    prop_results.append(stored)
    return stored
