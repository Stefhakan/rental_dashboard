import httpx

from app.ors import LatLon, OrsClient


def test_only_latitude_supplied_is_geocoded_and_overwritten(client, fake_ors, new_property):
    new_property["latitude"] = 10.0

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert len(fake_ors.geocode_calls) == 1
    body = response.json()
    assert (body["latitude"], body["longitude"]) == tuple(fake_ors.DEFAULT_LOCATION)


def test_only_longitude_supplied_and_geocode_fails_keeps_client_value(
    client, fake_ors, new_property
):
    new_property["longitude"] = -118.0
    fake_ors.geocode_results["500 E Colorado Blvd, Pasadena, CA"] = None

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert response.json()["longitude"] == -118.0
    assert response.json()["latitude"] is None


def test_only_one_coord_with_missing_minutes_uses_geocoded_origin(
    client, fake_ors, new_property
):
    new_property["distances"]["stefan_work_minutes"] = None
    new_property["latitude"] = 10.0

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert fake_ors.matrix_calls[0][0] == fake_ors.DEFAULT_LOCATION


def test_zero_minutes_from_matrix_is_valid(client, fake_ors, new_property):
    new_property["distances"]["stefan_work_minutes"] = None
    fake_ors.matrix_result = [0, 40]

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    assert response.json()["distances"]["stefan_work_minutes"] == 0


def test_zero_seconds_rounds_to_zero_minutes():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"durations": [[0, 29]]})
    )

    result = OrsClient("test-key", transport=transport).driving_minutes(
        LatLon(1, 2), [LatLon(3, 4), LatLon(5, 6)]
    )

    assert result == [0, 0]


def test_negative_minutes_rejected_with_422_and_no_ors_calls(client, fake_ors, new_property):
    new_property["distances"]["stefan_work_minutes"] = -5

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    assert fake_ors.geocode_calls == []


def test_failed_post_saves_nothing(client, fake_ors, new_property):
    new_property["distances"]["kim_work_minutes"] = None
    fake_ors.matrix_result = [25, None]
    params = {"min_rent": 0, "max_rent": 1_000_000, "min_bedrooms": 0}
    before = client.get("/api/properties", params=params).json()["total"]

    client.post("/api/properties", json=new_property)

    assert client.get("/api/properties", params=params).json()["total"] == before


def test_response_never_contains_api_key(client, fake_ors, new_property):
    response = client.post("/api/properties", json=new_property)

    assert "test-key" not in response.text
    assert "api_key" not in response.text.lower()
