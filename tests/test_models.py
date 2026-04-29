import pytest

from volleyball_app.models import Game, Player, PlayerSetStats, StatLine


# Happy path: valid player fields produce a usable dataclass instance.
def test_player_happy_path():
    player = Player(name="Avery", number=8)
    assert player.name == "Avery"
    assert player.number == 8


# Happy path: valid game metadata supports set list defaults.
def test_game_happy_path():
    game = Game(match_id="m1", player_id="p1")
    assert game.match_id == "m1"
    assert game.sets == []


# Edge case: stat line with all zeros is valid.
def test_statline_zero_values_valid():
    line = StatLine()
    assert line.kills == 0
    assert line.attacks == 0


# Edge case: player set stats defaults to an empty StatLine.
def test_player_set_stats_default_statline():
    row = PlayerSetStats(player_id="p1", set_number=1)
    assert isinstance(row.stats, StatLine)
    assert row.stats.kills == 0


# Error case: invalid player number raises ValueError.
def test_player_invalid_number_raises():
    with pytest.raises(ValueError):
        Player(name="Avery", number=0)


# Error case: negative stat values raise ValueError.
def test_statline_negative_value_raises():
    with pytest.raises(ValueError):
        StatLine(kills=-1)
