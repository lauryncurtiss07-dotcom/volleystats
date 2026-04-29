"""Custom exceptions for volleyball application errors."""


class ValidationError(Exception):
    """Raised when user input is invalid."""

    code = "VALIDATION_ERROR"


class PlayerNotFoundError(Exception):
    """Raised when a player cannot be found."""

    code = "PLAYER_NOT_FOUND"


class DuplicatePlayerError(Exception):
    """Raised when attempting to add a duplicate player."""

    code = "DUPLICATE_PLAYER"


class InvalidStatError(Exception):
    """Raised when a stat update violates volleyball constraints."""

    code = "INVALID_STAT"
