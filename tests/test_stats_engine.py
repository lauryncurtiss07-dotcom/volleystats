import pytest

from volleyball_app.models import MatchStats, PlayerSetStats, StatLine
from volleyball_app.exceptions import InvalidStatError, PlayerNotFoundError
from volleyball_app.stats_engine import StatsEngine


def make_match_with_sets(set_count: int) -> MatchStats:
    match = MatchStats(match_id="m1", player_id="p1")
    for set_number in range(1, set_count + 1):
        match.sets.append(
            PlayerSetStats(
                player_id="p1",
                set_number=set_number,
                stats=StatLine(
                    attacks=2,
                    kills=set_number,
                    attack_errors=1,
                    assists=2,
                    digs=3,
                    solo_blocks=1,
                    assist_blocks=2,
                    aces=1,
                    serve_errors=1,
                    serve_attempts=1,
                    pass_3=2,
                    pass_2=1,
                    pass_1=1,
                ),
            )
        )
    return match


# Happy path: attack totals and percentages are computed correctly.
def test_hitting_efficiency_and_kill_percentage():
    engine = StatsEngine()
    stats = StatLine(kills=5, attack_errors=2, attacks=3)
    assert engine.total_attack_attempts(stats) == 10
    assert engine.hitting_efficiency(stats) == pytest.approx(0.3)
    assert engine.kill_percentage(stats) == pytest.approx(0.5)


# Edge case: no attempts returns None percentages.
def test_hitting_efficiency_returns_none_with_zero_attempts():
    engine = StatsEngine()
    assert engine.hitting_efficiency(StatLine()) is None
    assert engine.kill_percentage(StatLine()) is None


# Happy path: serve percentages use computed serve attempts.
def test_serving_percentages_use_computed_total_attempts():
    engine = StatsEngine()
    stats = StatLine(aces=4, serve_errors=1, serve_attempts=5)
    assert engine.total_serve_attempts(stats) == 10
    assert engine.ace_percentage(stats) == pytest.approx(0.4)
    assert engine.serve_error_percentage(stats) == pytest.approx(0.1)


# Edge case: one-set averages are still valid.
def test_passing_average_and_blocks_per_set():
    engine = StatsEngine()
    match = make_match_with_sets(1)
    line = match.sets[0].stats
    assert engine.passing_average(line) == pytest.approx((3 * 2 + 2 + 1) / 4)
    assert engine.blocks_per_set(match) == pytest.approx(2.0)


# Edge case: multi-set averaging remains stable.
def test_per_set_averages_single_set_and_five_sets():
    engine = StatsEngine()
    one_set = make_match_with_sets(1)
    five_sets = make_match_with_sets(5)
    assert engine.kills_per_set(one_set) == pytest.approx(1.0)
    assert engine.aces_per_set(one_set) == pytest.approx(1.0)
    assert engine.kills_per_set(five_sets) == pytest.approx(3.0)
    assert engine.assists_per_set(five_sets) == pytest.approx(2.0)


# Happy path: by-set and total aggregates return expected values.
def test_passing_average_by_set_and_total_match_stats():
    engine = StatsEngine()
    match = make_match_with_sets(3)
    by_set = engine.passing_average_by_set(match)
    assert len(by_set) == 3
    total = engine.total_match_stats(match)
    assert total.kills == 6
    assert total.attacks == 6


# Error case: requesting a missing match raises InvalidStatError.
def test_start_set_raises_for_missing_match():
    engine = StatsEngine()
    with pytest.raises(InvalidStatError):
        engine.start_set("missing-match")


# Error case: requesting a missing player in a match raises PlayerNotFoundError.
def test_record_stat_raises_for_missing_player():
    engine = StatsEngine()
    match_id = engine.start_match(["p1"])
    set_number = engine.start_set(match_id)
    with pytest.raises(PlayerNotFoundError):
        engine.record_stat(
            match_id=match_id,
            player_id="missing-player",
            set_number=set_number,
            stat_name="kills",
            value=1,
            update_callback=lambda s, n, v: s,
            player_name="Missing",
        )
