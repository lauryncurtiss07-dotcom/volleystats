import pytest

from volleyball_app.exceptions import ValidationError
from volleyball_app.player_manager import normalize_name
from volleyball_app.validators import non_empty_string


# Error case: whitespace-only names should be rejected.
def test_validate_player_name_rejects_whitespace():
    with pytest.raises(ValidationError):
        normalize_name("   ")


# Happy path: leading/trailing whitespace should be stripped.
def test_validate_player_name_strips_valid_input():
    assert normalize_name("  Alice  ") == "Alice"


# Error case: non-empty-string decorator should reject blank values.
def test_non_empty_string_decorator_rejects_blank():
    @non_empty_string
    def echo(value: str) -> str:
        return value

    with pytest.raises(ValidationError):
        echo("")
