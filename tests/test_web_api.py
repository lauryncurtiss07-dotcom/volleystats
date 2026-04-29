from volleyball_app.app import create_app


def test_add_player_endpoint(tmp_path):
    app = create_app(str(tmp_path / "players.json"))
    client = app.test_client()

    response = client.post(
        "/api/players",
        json={"name": "Casey", "number": 11},
    )
    assert response.status_code == 201
    assert response.get_json()["name"] == "Casey"


def test_stats_endpoint_returns_rows(tmp_path):
    app = create_app(str(tmp_path / "players.json"))
    client = app.test_client()
    client.post("/api/players", json={"name": "Taylor", "number": 5})

    response = client.get("/api/stats")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload[0]["name"] == "Taylor"


def test_bad_payload_returns_400(tmp_path):
    app = create_app(str(tmp_path / "players.json"))
    client = app.test_client()

    response = client.post("/api/players", json={"number": 9})
    assert response.status_code == 400
