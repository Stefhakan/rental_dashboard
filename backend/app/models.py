from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.scoring import (
    COMMUTE_BEST_MINUTES,
    COMMUTE_WORST_MINUTES,
    RENT_BEST,
    RENT_WORST,
    score_between,
)
from app.workplaces import DEFAULT_WORKPLACE, WorkPlace

class Scores(BaseModel):
    commute: int
    price: int
    neighborhood: int
    amenities: int

class Distances(BaseModel):
    stefan_work_minutes: int = Field(ge=0)
    kim_work_minutes: int = Field(ge=0)
    grocery_miles: float = Field(ge=0)
    park_miles: float = Field(ge=0)

class DistancesCreate(BaseModel):
    """Distances a client sends: blank work minutes are auto-calculated."""

    stefan_work_minutes: int | None = Field(default=None, ge=0)
    kim_work_minutes: int | None = Field(default=None, ge=0)
    grocery_miles: float = Field(ge=0)
    park_miles: float = Field(ge=0)

class PropertyCreate(BaseModel):
    """What a client sends to create a property: no id, no computed scores."""

    # Strip surrounding whitespace so "   " counts as an empty address.
    model_config = ConfigDict(str_strip_whitespace=True)

    neighborhood: str = Field(min_length=1)
    address: str = Field(min_length=1)
    rent: int = Field(gt=0)
    bedrooms: int = Field(ge=0)  # 0 means a studio
    bathrooms: float = Field(ge=0.5)
    sqft: int = Field(gt=0)
    cats_allowed: bool
    dogs_allowed: bool
    photo_url: str | None = None
    listing_url: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    distances: DistancesCreate

    # Judged by hand. Everything else in `scores` is calculated on Property, so
    # these two are inputs only - they stay out of the JSON the frontend
    # receives. Because of exclude=True, model_dump() drops them too.
    neighborhood_score: int = Field(ge=0, le=100, exclude=True)
    amenities_score: int = Field(ge=0, le=100, exclude=True)

class Property(PropertyCreate):
    """A stored property, as the API returns it."""

    id: str = Field(default_factory=lambda: str(uuid4()))

    # Stored properties always have both commute minutes filled in.
    distances: Distances

    # Which work place the commute score uses. Set per request by the endpoint,
    # never by clients, so it stays out of the JSON (like the hand scores).
    commute_to: WorkPlace = Field(default=DEFAULT_WORKPLACE, exclude=True)

    def commute_minutes(self) -> int:
        if self.commute_to == "stefan-work":
            return self.distances.stefan_work_minutes
        return self.distances.kim_work_minutes

    @computed_field
    @property
    def scores(self) -> Scores:
        return Scores(
            commute=score_between(
                self.commute_minutes(),
                COMMUTE_BEST_MINUTES,
                COMMUTE_WORST_MINUTES,
            ),
            price=score_between(self.rent, RENT_BEST, RENT_WORST),
            neighborhood=self.neighborhood_score,
            amenities=self.amenities_score,
        )

    @computed_field
    @property
    def overall(self) -> int:
        s = self.scores
        return round((s.commute + s.price + s.neighborhood + s.amenities) / 4)

class PropertyListResponse(BaseModel):
    total: int
    count: int
    results: list[Property]


"""
This section will be the notes for the Score Validation part

The overall score will be the average of commute, price, neighborhood, amenities

distance from work to home will create the commute score

price scores will work as the below:



"""