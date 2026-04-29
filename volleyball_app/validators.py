"""Validation and cross-cutting decorators for app input handling."""

from dataclasses import fields
from functools import wraps
from typing import Any, Callable

from volleyball_app.exceptions import InvalidStatError, ValidationError
from volleyball_app.models import StatLine

VALID_STAT_NAMES = {field_obj.name for field_obj in fields(StatLine)}


def non_empty_string(func: Callable[..., Any]) -> Callable[..., Any]:
    """Validate that the first positional string argument is non-empty.

    Args:
        func: Function that expects a non-empty string as first argument.

    Returns:
        Wrapped function that enforces non-empty string validation.
    """

    @wraps(func)
    def wrapper(value: str, *args: Any, **kwargs: Any) -> Any:
        if not isinstance(value, str) or not value.strip():
            raise ValidationError("Input cannot be empty.")
        return func(value, *args, **kwargs)

    return wrapper


def validate_stat(func: Callable[..., Any]) -> Callable[..., Any]:
    """Validate stat name and stat value before update logic runs.

    Args:
        func: Function that mutates or records a stat update.

    Returns:
        Wrapped function with stat name and value guards.
    """

    @wraps(func)
    def wrapper(
        stats: StatLine, stat_name: str, value: int, *args: Any, **kwargs: Any
    ) -> Any:
        if stat_name not in VALID_STAT_NAMES:
            raise InvalidStatError(f"Invalid stat name: {stat_name}")
        if not isinstance(value, int):
            raise InvalidStatError("Stat value must be an integer.")
        if stat_name == "block_errors" and value < 0:
            raise InvalidStatError("Block error count cannot be negative")
        if value < 0:
            raise InvalidStatError("Stat values cannot be negative")
        if stat_name.startswith("pass_"):
            pass_grade = int(stat_name.split("_")[1])
            if pass_grade not in {0, 1, 2, 3}:
                raise InvalidStatError("Pass grade must be 0, 1, 2, or 3.")
        return func(stats, stat_name, value, *args, **kwargs)

    return wrapper


def log_action(func: Callable[..., Any]) -> Callable[..., Any]:
    """Print a development log line when stat actions are recorded.

    Args:
        func: Function that records a stat action and returns action metadata.

    Returns:
        Wrapped function that emits a log line after successful execution.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        result = func(*args, **kwargs)
        if isinstance(result, tuple) and len(result) == 2:
            action = result[1]
            print(
                "[STAT_ACTION]",
                f"player={action.get('player_name', 'unknown')}",
                f"set={action.get('set_number', 'unknown')}",
                f"stat={action.get('stat_label', action.get('stat_name', 'unknown'))}",
            )
        return result

    return wrapper


# Backward-compatible name retained for existing imports.
validate_stat_update = validate_stat


@validate_stat
def apply_stat_update(stats: StatLine, stat_name: str, value: int) -> StatLine:
    """Apply a validated stat increment onto a stat line.

    Args:
        stats: Existing stat line to update in place.
        stat_name: Target stat field name.
        value: Increment amount.

    Returns:
        The same stat line instance after mutation.
    """
    snapshot = StatLine(**stats.__dict__)
    setattr(snapshot, stat_name, getattr(snapshot, stat_name) + value)
    for field_name in VALID_STAT_NAMES:
        setattr(stats, field_name, getattr(snapshot, field_name))
    return stats
