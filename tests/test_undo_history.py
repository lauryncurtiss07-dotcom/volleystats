from volleyball_app.app import create_app


def setup_match(client):
    player_one = client.post("/api/players", json={"name": "Ava", "number": 12})
    player_two = client.post("/api/players", json={"name": "Mia", "number": 7})
    player_id = player_one.get_json()["player_id"]
    match_id = client.post("/api/match/start", json={}).get_json()["match_id"]
    set_number = client.post(
        f"/api/match/{match_id}/set/start",
        json={},
    ).get_json()["set_number"]
    return player_id, match_id, set_number, player_two.get_json()["player_id"]


def test_undo_last_stat_reverses_exact_action(tmp_path):
    app = create_app(str(tmp_path / "players.json"), str(tmp_path / "matches.json"))
    client = app.test_client()
    player_id, match_id, set_number, _ = setup_match(client)

    client.post(
        f"/api/match/{match_id}/stat",
        json={
            "player_id": player_id,
            "set_number": set_number,
            "stat_name": "kills",
            "value": 1,
        },
    )
    undo_response = client.delete(f"/api/match/{match_id}/stat/last")
    payload = undo_response.get_json()
    assert undo_response.status_code == 200
    assert payload["undone"]["action"] == "Kill"
    assert payload["undone"]["changes"]["kills"] == -1
    assert "attacks" not in payload["undone"]["changes"]

    live = client.get(f"/api/match/{match_id}/live").get_json()
    assert live[player_id]["stats"]["kills"] == 0
    assert live[player_id]["stats"]["attacks"] == 0


def test_undo_empty_history_returns_code(tmp_path):
    app = create_app(str(tmp_path / "players.json"), str(tmp_path / "matches.json"))
    client = app.test_client()
    _, match_id, _, _ = setup_match(client)

    response = client.delete(f"/api/match/{match_id}/stat/last")
    payload = response.get_json()
    assert response.status_code == 400
    assert payload["code"] == "EMPTY_HISTORY"


def test_history_returns_recent_actions_desc(tmp_path):
    app = create_app(str(tmp_path / "players.json"), str(tmp_path / "matches.json"))
    client = app.test_client()
    player_id, match_id, set_number, second_player = setup_match(client)
    client.post(
        f"/api/match/{match_id}/stat",
        json={
            "player_id": player_id,
            "set_number": set_number,
            "stat_name": "kills",
            "value": 1,
        },
    )
    client.post(
        f"/api/match/{match_id}/stat",
        json={
            "player_id": second_player,
            "set_number": set_number,
            "stat_name": "digs",
            "value": 1,
        },
    )

    response = client.get(f"/api/match/{match_id}/history")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload[0]["stat_label"] == "Dig"
    assert payload[1]["stat_label"] == "Kill"
