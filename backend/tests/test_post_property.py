ALL_PROPERTIES = {"min_rent": 0, "max_rent": 1_000_000, "min_bedrooms": 0}


def test_create_returns_201_with_id_and_scores(client, new_property):
    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["scores"]["neighborhood"] == 80
    assert body["scores"]["amenities"] == 90
    assert "overall" in body
    assert "neighborhood_score" not in body


def test_duplicate_address_returns_409(client, new_property):
    client.post("/api/properties", json=new_property)
    # Same address, different case and spacing.
    new_property["address"] = "  500 e   colorado BLVD "

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 409
    assert response.json()["detail"] == "A property at this address is already saved."


def test_score_out_of_range_returns_422(client, new_property):
    new_property["neighborhood_score"] = 101

    response = client.post("/api/properties", json=new_property)

    assert response.status_code == 422


def test_new_property_appears_in_next_get(client, new_property):
    before = client.get("/api/properties", params=ALL_PROPERTIES).json()

    created = client.post("/api/properties", json=new_property).json()
    after = client.get("/api/properties", params=ALL_PROPERTIES).json()

    assert after["total"] == before["total"] + 1
    assert created["id"] in [p["id"] for p in after["results"]]
