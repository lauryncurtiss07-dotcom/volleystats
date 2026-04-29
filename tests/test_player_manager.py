import pytest

from volleyball_app.exceptions import PlayerNotFoundError
from volleyball_app.game_manager import GameManager
from volleyball_app.player_manager import PlayerManager
from volleyball_app.stats_engine import StatsEngine
from volleyball_app.storage import JsonStorage


# Helper for creating a project-compatible manager instance.
def make_manager(tmp_path) -> PlayerManager:
    storage = JsonStorage(str(tmp_path / "players.json"))
    return PlayerManager(storage, StatsEngine(), GameManager())


# Happy path: lookup returns created player details.
def test_get_player_happy_path(tmp_path):
    manager = make_manager(tmp_path)
    created = manager.add_player("A", 10)
    assert manager.get_player("A").score == created["score"]


# Error case: missing player raises custom exception.
def test_get_player_raises_custom_exception(tmp_path):
    manager = make_manager(tmp_path)
    with pytest.raises(PlayerNotFoundError):
        manager.get_player("Missing")


# Edge case: no players means no stat rows.
def test_iter_stats_rows_empty(tmp_path):
    manager = make_manager(tmp_path)
    assert list(manager.iter_stats_rows()) == []


def test_remove_player_successfully_removes_existing_player(tmp_path):
    manager = make_manager(tmp_path)
    created = manager.add_player("Ava", 12)
    manager.remove_player(created["player_id"])
    assert manager.list_player_ids() == []


def test_remove_player_raises_player_not_found_for_unknown_id(tmp_path):
    manager = make_manager(tmp_path)
    with pytest.raises(PlayerNotFoundError):
        manager.remove_player("missing-id")


def test_remove_player_returns_removed_player_object(tmp_path):
    manager = make_manager(tmp_path)
    created = manager.add_player("Mia", 7)
    removed = manager.remove_player(created["player_id"])
    assert removed.player_id == created["player_id"]
    assert removed.name == "Mia"


def test_roster_length_decreases_after_player_removal(tmp_path):
    manager = make_manager(tmp_path)
    first = manager.add_player("A", 1)
    manager.add_player("B", 2)
    before = len(manager.list_players())
    manager.remove_player(first["player_id"])
    after = len(manager.list_players())
    assert after == before - 1


def test_removing_one_player_does_not_affect_other_players(tmp_path):
    manager = make_manager(tmp_path)
    first = manager.add_player("A", 1)
    second = manager.add_player("B", 2)
    manager.remove_player(first["player_id"])
    assert manager.list_player_ids() == [second["player_id"]]
