"""Game-level operations for score updates."""

from volleyball_app.exceptions import ValidationError
from volleyball_app.models import Player


class GameManager:
    """Handle simple score updates for roster players."""

    def add_score(self, player: Player, points: int) -> Player:
        """Add points to a player's running score.

        Args:
            player: Player whose score should be updated.
            points: Non-negative number of points to add.

        Returns:
            Updated player object.

        Raises:
            ValidationError: If points is negative.
        """
        if points < 0:
            raise ValidationError("Points must be zero or greater.")
        player.score += points
        return player
