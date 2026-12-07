import pytest
from fastapi.testclient import TestClient

from app import commute, data
from app.main import app
from app.ors import LatLon, OrsError, get_ors_client

# Snapshot the seed listings once, at import time.
SEED = list(data.prop_results)


@pytest.fixture(autouse=True)
def reset_store():
    # Refill the same list object in place: main.py imported this exact list,
    # so rebinding data.prop_results to a new list would not reach it.
    data.prop_results[:] = SEED


@pytest.fixture(autouse=True)
def ors_unconfigured():
    # By default ORS is "not configured": no test ever reaches the network.
    app.dependency_overrides[get_ors_client] = lambda: None
    commute.clear_workplace_cache()
    yield
    app.dependency_overrides.pop(get_ors_client, None)
    commute.clear_workplace_cache()


class FakeOrs:
    """Stands in for OrsClient. Records every call."""

    DEFAULT_LOCATION = LatLon(34.1, -118.1)

    def __init__(self):
        self.geocode_results: dict[str, LatLon | None | OrsError] = {}
        self.matrix_result: list[int | None] | OrsError = [25, 40]
        self.geocode_calls: list[str] = []
        self.matrix_calls: list[tuple] = []

    def geocode(self, text):
        self.geocode_calls.append(text)
        result = self.geocode_results.get(text, self.DEFAULT_LOCATION)
        if isinstance(result, OrsError):
            raise result
        return result

    def driving_minutes(self, origin, destinations):
        self.matrix_calls.append((origin, list(destinations)))
        if isinstance(self.matrix_result, OrsError):
            raise self.matrix_result
        return list(self.matrix_result)


@pytest.fixture
def fake_ors():
    fake = FakeOrs()
    app.dependency_overrides[get_ors_client] = lambda: fake
    return fake


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def new_property():
    return {
        "neighborhood": "Pasadena",
        "address": "500 E Colorado Blvd",
        "rent": 3100,
        "bedrooms": 2,
        "bathrooms": 1.5,
        "sqft": 950,
        "cats_allowed": True,
        "dogs_allowed": False,
        "neighborhood_score": 80,
        "amenities_score": 90,
        "distances": {"stefan_work_minutes": 30, "kim_work_minutes": 60, "grocery_miles": 0.5, "park_miles": 1.2},
    }
