from volleyball_app.app import create_app
from volleyball_app.stats_engine import StatsEngine
from volleyball_app.validators import apply_stat_update


def test_stats_engine_export_import_roundtrip():
    engine = StatsEngine()
    match_id = engine.start_match(["p1"])
    set_number = engine.start_set(match_id)
    engine.record_stat(
        match_id=match_id,
        player_id="p1",
        set_number=set_number,
        stat_name="attacks",
        value=1,
        update_callback=apply_stat_update,
        player_name="Player One",
    )
    engine.record_stat(
        match_id=match_id,
        player_id="p1",
        set_number=set_number,
        stat_name="kills",
        value=1,
        update_callback=apply_stat_update,
        player_name="Player One",
    )
    payload = engine.export_state()

    restored = StatsEngine()
    restored.import_state(payload)
    live = restored.live_set_stats(match_id)
    assert live["p1"]["stats"]["kills"] == 1
    assert restored.current_set_number(match_id) == 1


def test_match_state_persists_across_app_restart(tmp_path):
    player_path = str(tmp_path / "players.json")
    match_path = str(tmp_path / "matches.json")

    app_one = create_app(player_path, match_path)
    client_one = app_one.test_client()
    player_response = client_one.post(
        "/api/players",
        json={"name": "Alex", "number": 4},
    )
    player_id = player_response.get_json()["player_id"]
    match_id = client_one.post("/api/match/start", json={}).get_json()["match_id"]
    set_number = client_one.post(
        f"/api/match/{match_id}/set/start", json={}
    ).get_json()["set_number"]
    attempts_response = client_one.post(
        f"/api/match/{match_id}/stat",
        json={
            "player_id": player_id,
            "set_number": set_number,
            "stat_name": "attacks",
            "value": 1,
        },
    )
    assert attempts_response.status_code == 200

    kills_response = client_one.post(
        f"/api/match/{match_id}/stat",
        json={
            "player_id": player_id,
            "set_number": set_number,
            "stat_name": "kills",
            "value": 1,
        },
    )
    assert kills_response.status_code == 200

    app_two = create_app(player_path, match_path)
    client_two = app_two.test_client()
    live = client_two.get(f"/api/match/{match_id}/live")
    assert live.status_code == 200
    payload = live.get_json()
    assert payload[player_id]["stats"]["kills"] == 1


def test_finished_match_appears_in_results_only(tmp_path):
    player_path = str(tmp_path / "players.json")
    match_path = str(tmp_path / "matches.json")
    app = create_app(player_path, match_path)
    client = app.test_client()

    player_response = client.post(
        "/api/players",
        json={"name": "Alex", "number": 4},
    )
    player_id = player_response.get_json()["player_id"]

    first_match_id = client.post(
        "/api/match/start", json={}
    ).get_json()["match_id"]
    first_set_number = client.post(
        f"/api/match/{first_match_id}/set/start", json={}
    ).get_json()["set_number"]
    client.post(
        f"/api/match/{first_match_id}/stat",
        json={
            "player_id": player_id,
            "set_number": first_set_number,
            "stat_name": "kills",
            "value": 1,
        },
    )
    end_response = client.post(f"/api/match/{first_match_id}/end", json={})
    assert end_response.status_code == 200

    second_match_id = client.post(
        "/api/match/start", json={}
    ).get_json()["match_id"]
    assert second_match_id != first_match_id

    results = client.get("/api/match/results")
    assert results.status_code == 200
    rows = results.get_json()
    assert len(rows) == 1
    assert rows[0]["match_id"] == first_match_id
    assert rows[0]["status"] == "finished"
