import pytest

from volleyball_app.exceptions import DuplicatePlayerError, PlayerNotFoundError
from volleyball_app.game_manager import GameManager
from volleyball_app.player_manager import PlayerManager
from volleyball_app.stats_engine import StatsEngine
from volleyball_app.storage import JsonStorage


def make_manager(tmp_path) -> PlayerManager:
    storage = JsonStorage(str(tmp_path / "players.json"))
    return PlayerManager(storage, StatsEngine(), GameManager())


def test_add_player_and_list(tmp_path):
    manager = make_manager(tmp_path)
    created = manager.add_player("Avery", 7)
    assert created["name"] == "Avery"
    assert created["number"] == 7
    assert manager.list_players()[0]["score"] == 0


def test_duplicate_player_raises(tmp_path):
    manager = make_manager(tmp_path)
    manager.add_player("Jordan", 3)
    with pytest.raises(DuplicatePlayerError):
        manager.add_player("Jordan", 8)


def test_get_missing_player_raises(tmp_path):
    manager = make_manager(tmp_path)
    with pytest.raises(PlayerNotFoundError):
        manager.get_player("Missing")
