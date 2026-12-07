from app.commute import listing_geocode_text
from app.ors import LatLon, OrsError
from app.scoring import COMMUTE_BEST_MINUTES, COMMUTE_WORST_MINUTES, score_between
from app.workplaces import WORKPLACE_ADDRESSES

ALL_PROPERTIES = {"min_rent": 0, "max_rent": 1_000_000, "min_bedrooms": 0}
LISTING_TEXT = "500 E Colorado Blvd, Pasadena, CA"


def blank_minutes(new_property):
    new_property["distances"]["stefan_work_minutes"] = None
    new_property["distances"]["kim_work_minutes"] = None


def total(client):
    return client.get("/api/properties", params=ALL_PROPERTIES).json()["total"]


def test_missing_minutes_and_coords_are_filled_from_ors(client, fake_ors, new_property):
    blank_minutes(new_property)
    fake_ors.geocode_results[LISTING_TEXT] = LatLon(34.5, -118.5)
    fake_ors.geocode_results[WORKPLACE_ADDRESSES["stefan-work"]] = LatLon(33.0, -117.0)
    fake_ors.geocode_results[WORKPLACE_ADDRESSES["kim-work"]] = LatLon(33.9, -118.4)
    fake_ors.matrix_result = [22, 48]

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    body = response.json()
    assert (body["latitude"], body["longitude"]) == (34.5, -118.5)
    assert body["distances"]["stefan_work_minutes"] == 22
    assert body["distances"]["kim_work_minutes"] == 48
    assert fake_ors.geocode_calls[0] == LISTING_TEXT
    assert sorted(fake_ors.geocode_calls[1:]) == sorted(WORKPLACE_ADDRESSES.values())
    assert fake_ors.matrix_calls == [
        (LatLon(34.5, -118.5), [LatLon(33.0, -117.0), LatLon(33.9, -118.4)])
    ]


def test_geocode_text_uses_neighborhood_and_california():
    assert listing_geocode_text("1 Main St", "Alhambra") == "1 Main St, Alhambra, CA"


def test_both_minutes_given_still_geocodes_but_skips_matrix(client, fake_ors, new_property):
    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    body = response.json()
    assert (body["latitude"], body["longitude"]) == tuple(fake_ors.DEFAULT_LOCATION)
    assert fake_ors.geocode_calls == [LISTING_TEXT]
    assert fake_ors.matrix_calls == []


def test_only_kim_given_client_value_wins(client, fake_ors, new_property):
    new_property["distances"]["stefan_work_minutes"] = None
    new_property["distances"]["kim_work_minutes"] = 99
    fake_ors.matrix_result = [22, 48]

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    distances = response.json()["distances"]
    assert distances["stefan_work_minutes"] == 22
    assert distances["kim_work_minutes"] == 99
    assert len(fake_ors.matrix_calls) == 1


def test_supplied_coords_skip_listing_geocode(client, fake_ors, new_property):
    blank_minutes(new_property)
    new_property["latitude"] = 34.0
    new_property["longitude"] = -118.0

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert LISTING_TEXT not in fake_ors.geocode_calls
    assert fake_ors.matrix_calls[0][0] == LatLon(34.0, -118.0)


def test_duplicate_makes_no_ors_calls(client, fake_ors, new_property):
    client.post("/api/properties", json=new_property)
    fake_ors.geocode_calls.clear()
    fake_ors.matrix_calls.clear()

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 409
    assert fake_ors.geocode_calls == []
    assert fake_ors.matrix_calls == []


def test_unconfigured_with_minutes_saves_with_null_coords(client, new_property):
    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert response.json()["latitude"] is None
    assert response.json()["longitude"] is None


def test_unconfigured_with_missing_minutes_returns_422(client, new_property):
    blank_minutes(new_property)
    before = total(client)

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert "not configured" in response.json()["detail"]
    assert total(client) == before


def test_geocode_none_with_missing_minutes_returns_422(client, fake_ors, new_property):
    blank_minutes(new_property)
    fake_ors.geocode_results[LISTING_TEXT] = None

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422
    assert "could not be located" in response.json()["detail"]


def test_geocode_none_with_minutes_given_saves_null_coords(client, fake_ors, new_property):
    fake_ors.geocode_results[LISTING_TEXT] = None

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert response.json()["latitude"] is None


def test_geocode_error_with_missing_minutes_returns_422(client, fake_ors, new_property):
    blank_minutes(new_property)
    fake_ors.geocode_results[LISTING_TEXT] = OrsError("x")

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422
    assert "unavailable" in response.json()["detail"]


def test_matrix_error_with_missing_minutes_returns_422(client, fake_ors, new_property):
    blank_minutes(new_property)
    fake_ors.matrix_result = OrsError("x")

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422
    assert "unavailable" in response.json()["detail"]


def test_no_route_for_missing_minutes_returns_422(client, fake_ors, new_property):
    new_property["distances"]["kim_work_minutes"] = None
    fake_ors.matrix_result = [25, None]

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422
    assert "no driving route" in response.json()["detail"]


def test_no_route_for_supplied_minutes_is_fine(client, fake_ors, new_property):
    new_property["distances"]["stefan_work_minutes"] = None
    fake_ors.matrix_result = [25, None]

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert response.json()["distances"]["stefan_work_minutes"] == 25


def test_workplaces_are_geocoded_once(client, fake_ors, new_property):
    blank_minutes(new_property)
    client.post("/api/properties", json=new_property)
    new_property["address"] = "1 Other St"
    client.post("/api/properties", json=new_property)

    for address in WORKPLACE_ADDRESSES.values():
        assert fake_ors.geocode_calls.count(address) == 1


def test_failed_workplace_geocode_is_retried(client, fake_ors, new_property):
    blank_minutes(new_property)
    stefan_address = WORKPLACE_ADDRESSES["stefan-work"]
    fake_ors.geocode_results[stefan_address] = None

    first = client.post("/api/properties", json=new_property)
    fake_ors.geocode_results[stefan_address] = LatLon(33.0, -117.0)
    second = client.post("/api/properties", json=new_property)

    assert first.status_code == 422
    assert second.status_code == 201
    assert fake_ors.geocode_calls.count(stefan_address) == 2


def test_scores_use_filled_minutes(client, fake_ors, new_property):
    blank_minutes(new_property)
    fake_ors.matrix_result = [40, 70]

    body = client.post("/api/properties", json=new_property).json()

    assert body["scores"]["commute"] == score_between(
        40, COMMUTE_BEST_MINUTES, COMMUTE_WORST_MINUTES
    )
