import pytest

from volleyball_app.exceptions import InvalidStatError, ValidationError
from volleyball_app.models import StatLine
from volleyball_app.validators import apply_stat_update, non_empty_string


# Happy path: valid kill update increments only the kill field.
def test_kill_increments_only_kills():
    stats = StatLine()
    apply_stat_update(stats, "kills", 1)
    assert stats.kills == 1
    assert stats.attacks == 0


# Error case: invalid pass grade should raise InvalidStatError.
def test_invalid_pass_grade_raises():
    stats = StatLine()
    with pytest.raises(InvalidStatError):
        apply_stat_update(stats, "pass_4", 1)


# Happy path: attack errors increment independently.
def test_attack_error_increments_only_attack_errors():
    stats = StatLine()
    apply_stat_update(stats, "attack_errors", 1)
    assert stats.attack_errors == 1
    assert stats.attacks == 0


# Happy path: serve counters update independently.
def test_ace_and_serve_error_increment_only_their_own_fields():
    stats = StatLine()
    apply_stat_update(stats, "aces", 1)
    apply_stat_update(stats, "serve_errors", 1)
    assert stats.aces == 1
    assert stats.serve_errors == 1
    assert stats.serve_attempts == 0


# Edge case: attempts fields update independently with value one.
def test_attempt_fields_increment_independently():
    stats = StatLine()
    apply_stat_update(stats, "attacks", 1)
    apply_stat_update(stats, "serve_attempts", 1)
    assert stats.attacks == 1
    assert stats.serve_attempts == 1


# Edge case: zero update is allowed and keeps values unchanged.
def test_zero_increment_keeps_same_value():
    stats = StatLine(kills=2)
    apply_stat_update(stats, "kills", 0)
    assert stats.kills == 2


# Error case: negative values should fail validation.
def test_negative_value_raises_invalid_stat():
    with pytest.raises(InvalidStatError):
        apply_stat_update(StatLine(), "kills", -1)


# Error case: decorator rejects blank text input.
def test_non_empty_string_rejects_blank():
    @non_empty_string
    def passthrough(value: str) -> str:
        return value

    with pytest.raises(ValidationError):
        passthrough("   ")
