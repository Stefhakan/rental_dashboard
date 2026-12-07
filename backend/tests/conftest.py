import pytest
from fastapi.testclient import TestClient

from app import data
from app.main import app

# Snapshot the seed listings once, at import time.
SEED = list(data.prop_results)


@pytest.fixture(autouse=True)
def reset_store():
    # Refill the same list object in place: main.py imported this exact list,
    # so rebinding data.prop_results to a new list would not reach it.
    data.prop_results[:] = SEED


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
