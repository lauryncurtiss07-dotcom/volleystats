"""Dataclasses for volleyball domain models."""

from dataclasses import dataclass, field, fields
from uuid import uuid4


@dataclass
class Player:
    """Represent a player on the roster."""

    name: str
    number: int
    player_id: str = field(default_factory=lambda: str(uuid4()))
    score: int = 0

    def __post_init__(self) -> None:
        """Validate basic player invariants after initialization.

        Args:
            None.

        Returns:
            None.

        Raises:
            ValueError: If the name is blank, jersey is invalid, or score is negative.
        """
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Player name cannot be empty.")
        if not isinstance(self.number, int) or self.number < 1:
            raise ValueError("Player number must be a positive integer.")
        if not isinstance(self.score, int) or self.score < 0:
            raise ValueError("Player score cannot be negative.")

    def __str__(self) -> str:
        """Return a user-friendly player display string.

        Args:
            None.

        Returns:
            Formatted display string with player name and score.
        """
        return f"{self.name} #{self.number} ({self.score})"

    def __repr__(self) -> str:
        """Return a concise developer representation.

        Args:
            None.

        Returns:
            Structured representation including identity fields.
        """
        return (
            "Player("
            f"name={self.name!r}, "
            f"number={self.number!r}, "
            f"player_id={self.player_id!r}, "
            f"score={self.score!r})"
        )


@dataclass
class StatLine:
    """Store per-player volleyball stats for a set or match."""

    attacks: int = 0
    kills: int = 0
    attack_errors: int = 0
    assists: int = 0
    digs: int = 0
    solo_blocks: int = 0
    assist_blocks: int = 0
    block_errors: int = 0
    aces: int = 0
    serve_errors: int = 0
    serve_attempts: int = 0
    pass_3: int = 0
    pass_2: int = 0
    pass_1: int = 0
    pass_0: int = 0

    def __post_init__(self) -> None:
        """Validate that all stat fields are non-negative integers.

        Args:
            None.

        Returns:
            None.

        Raises:
            ValueError: If any stat field is not a non-negative integer.
        """
        for field_obj in fields(StatLine):
            value = getattr(self, field_obj.name)
            if not isinstance(value, int) or value < 0:
                raise ValueError(
                    f"{field_obj.name} must be a non-negative integer."
                )

    def __repr__(self) -> str:
        """Return a compact representation of all stat counters.

        Args:
            None.

        Returns:
            A string representation suitable for debugging.
        """
        return f"StatLine({self.__dict__!r})"


@dataclass
class PlayerSetStats:
    """Group a player's stat line for one specific set."""

    player_id: str
    set_number: int
    stats: StatLine = field(default_factory=StatLine)

    def __post_init__(self) -> None:
        """Validate player set metadata after initialization.

        Args:
            None.

        Returns:
            None.

        Raises:
            ValueError: If identifiers are blank or set number is invalid.
        """
        if not isinstance(self.player_id, str) or not self.player_id.strip():
            raise ValueError("player_id cannot be empty.")
        if not isinstance(self.set_number, int) or self.set_number < 1:
            raise ValueError("set_number must be a positive integer.")

    def __repr__(self) -> str:
        """Return a developer-friendly representation.

        Args:
            None.

        Returns:
            A string showing player, set, and stats.
        """
        return (
            "PlayerSetStats("
            f"player_id={self.player_id!r}, "
            f"set_number={self.set_number!r}, "
            f"stats={self.stats!r})"
        )


@dataclass
class Game:
    """Represent one player's multi-set game record in a match."""

    match_id: str
    player_id: str
    sets: list[PlayerSetStats] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate game identity fields.

        Args:
            None.

        Returns:
            None.

        Raises:
            ValueError: If match_id or player_id is blank.
        """
        if not isinstance(self.match_id, str) or not self.match_id.strip():
            raise ValueError("match_id cannot be empty.")
        if not isinstance(self.player_id, str) or not self.player_id.strip():
            raise ValueError("player_id cannot be empty.")

    def __repr__(self) -> str:
        """Return a readable representation of game state.

        Args:
            None.

        Returns:
            A debugging representation for a game row.
        """
        return (
            "Game("
            f"match_id={self.match_id!r}, "
            f"player_id={self.player_id!r}, "
            f"sets={self.sets!r})"
        )


# Backward-compatible alias used throughout the project.
MatchStats = Game
