from app.scoring import COMMUTE_BEST_MINUTES, COMMUTE_WORST_MINUTES, score_between

ALL_PROPERTIES = {"min_rent": 0, "max_rent": 1_000_000, "min_bedrooms": 0}


def commute_score(minutes):
    return score_between(minutes, COMMUTE_BEST_MINUTES, COMMUTE_WORST_MINUTES)


def post_with_minutes(client, new_property, address, stefan, kim):
    new_property["address"] = address
    new_property["distances"]["stefan_work_minutes"] = stefan
    new_property["distances"]["kim_work_minutes"] = kim
    response = client.post("/api/properties", json=new_property)
    assert response.status_code == 201
    return response.json()["id"]


def get_by_id(client, property_id, **extra):
    body = client.get("/api/properties", params={**ALL_PROPERTIES, **extra}).json()
    return next(p for p in body["results"] if p["id"] == property_id)


def test_default_uses_stefan_minutes(client, new_property):
    created = client.post("/api/properties", json=new_property).json()

    found = get_by_id(client, created["id"])

    assert found["scores"]["commute"] == commute_score(30) == 85


def test_kim_work_uses_kim_minutes_and_changes_overall(client, new_property):
    created = client.post("/api/properties", json=new_property).json()

    default = get_by_id(client, created["id"])
    kim = get_by_id(client, created["id"], commute_to="kim-work")

    assert kim["scores"]["commute"] == commute_score(60) == 38
    assert kim["overall"] != default["overall"]
    assert kim["overall"] < default["overall"]


def test_invalid_commute_to_returns_422(client):
    response = client.get("/api/properties", params={**ALL_PROPERTIES, "commute_to": "nonsense"})

    assert response.status_code == 422


def test_sort_by_commute_follows_commute_to(client, new_property):
    # Only these two listings should matter: pick a rent window that excludes the seeds.
    new_property["rent"] = 777_777
    a = post_with_minutes(client, new_property, "1 A Street", stefan=20, kim=80)
    b = post_with_minutes(client, new_property, "2 B Street", stefan=80, kim=20)
    params = {"min_rent": 777_777, "max_rent": 777_777, "min_bedrooms": 0, "sort": "commute"}

    stefan_order = [p["id"] for p in client.get("/api/properties", params={**params, "commute_to": "stefan-work"}).json()["results"]]
    kim_order = [p["id"] for p in client.get("/api/properties", params={**params, "commute_to": "kim-work"}).json()["results"]]

    assert stefan_order == [a, b]
    assert kim_order == [b, a]


def test_get_does_not_mutate_store(client, new_property):
    created = client.post("/api/properties", json=new_property).json()

    client.get("/api/properties", params={**ALL_PROPERTIES, "commute_to": "kim-work"})
    after = get_by_id(client, created["id"])

    assert after["scores"]["commute"] == 85


def test_response_shape(client, new_property):
    client.post("/api/properties", json=new_property)

    body = client.get("/api/properties", params={**ALL_PROPERTIES, "commute_to": "kim-work"}).json()

    assert body["results"]
    for p in body["results"]:
        assert "stefan_work_minutes" in p["distances"]
        assert "kim_work_minutes" in p["distances"]
        assert "work_minutes" not in p["distances"]
        assert "commute_to" not in p


def test_total_unaffected_by_commute_to(client):
    a = client.get("/api/properties", params=ALL_PROPERTIES).json()
    b = client.get("/api/properties", params={**ALL_PROPERTIES, "commute_to": "kim-work"}).json()

    assert a["total"] == b["total"]


def test_post_response_excludes_commute_to_and_ignores_body_value(client, new_property):
    new_property["commute_to"] = "kim-work"

    body = client.post("/api/properties", json=new_property).json()

    assert "commute_to" not in body
    assert body["scores"]["commute"] == 85


def test_post_missing_minutes_field_returns_422(client, new_property):
    for field in ("stefan_work_minutes", "kim_work_minutes"):
        payload = {**new_property, "distances": {**new_property["distances"]}}
        del payload["distances"][field]

        response = client.post("/api/properties", json=payload)

        assert response.status_code == 422
