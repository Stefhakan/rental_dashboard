import json

import httpx
import pytest

from app.ors import LatLon, OrsClient, OrsError


def make_client(handler):
    return OrsClient("test-key", transport=httpx.MockTransport(handler))


def json_response(payload):
    return lambda request: httpx.Response(200, json=payload)


def test_geocode_request_and_lon_lat_order():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(
            200, json={"features": [{"geometry": {"coordinates": [-118.1, 34.2]}}]}
        )

    result = make_client(handler).geocode("1 Main St, Alhambra, CA")

    assert result == LatLon(lat=34.2, lon=-118.1)
    request = seen[0]
    assert request.method == "GET"
    assert str(request.url).startswith("https://api.heigit.org/pelias/v1/search")
    assert request.headers["Authorization"] == "test-key"
    assert request.url.params["text"] == "1 Main St, Alhambra, CA"
    assert request.url.params["boundary.country"] == "US"
    assert request.url.params["size"] == "1"


def test_geocode_empty_features_returns_none():
    assert make_client(json_response({"features": []})).geocode("nowhere") is None


def test_matrix_request_body_and_rounding():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"durations": [[1830, 1890, None]]})

    minutes = make_client(handler).driving_minutes(
        LatLon(34.0, -118.0),
        [LatLon(33.0, -117.0), LatLon(33.5, -118.5), LatLon(33.1, -117.1)],
    )

    assert minutes == [30, 32, None]
    request = seen[0]
    assert request.method == "POST"
    assert request.url.path == "/openrouteservice/v2/matrix/driving-car"
    assert json.loads(request.content) == {
        "locations": [[-118.0, 34.0], [-117.0, 33.0], [-118.5, 33.5], [-117.1, 33.1]],
        "sources": [0],
        "destinations": [1, 2, 3],
        "metrics": ["duration"],
    }


def raise_timeout(request):
    raise httpx.ReadTimeout("slow", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: httpx.Response(500),
        lambda request: httpx.Response(401),
        raise_timeout,
        lambda request: httpx.Response(200, content=b"not json"),
        json_response({"features": [{}], "durations": "bad"}),
    ],
)
def test_failures_raise_ors_error_without_key(handler):
    client = make_client(handler)
    origin = LatLon(34.0, -118.0)

    with pytest.raises(OrsError) as geocode_error:
        client.geocode("x")
    with pytest.raises(OrsError) as matrix_error:
        client.driving_minutes(origin, [origin, origin])

    assert "test-key" not in str(geocode_error.value)
    assert "test-key" not in str(matrix_error.value)

    # No link back to the httpx exception, whose request headers hold the key.
    for error in (geocode_error.value, matrix_error.value):
        assert error.__cause__ is None
        assert error.__context__ is None
