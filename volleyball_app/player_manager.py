"""Roster management and player-level orchestration logic."""

from collections.abc import Iterator
from typing import Any

from volleyball_app.exceptions import DuplicatePlayerError, PlayerNotFoundError
from volleyball_app.game_manager import GameManager
from volleyball_app.models import Player
from volleyball_app.stats_engine import StatsEngine
from volleyball_app.storage import StorageManager
from volleyball_app.validators import non_empty_string


@non_empty_string
def normalize_name(name: str) -> str:
    """Normalize player names for consistent storage and comparisons.

    Args:
        name: Raw player name input.

    Returns:
        Stripped name.
    """
    return name.strip()


class PlayerManager:
    """Manage roster CRUD and integrate with game and stat subsystems."""

    def __init__(
        self,
        storage: StorageManager,
        stats_engine: StatsEngine,
        game_manager: GameManager,
    ) -> None:
        """Initialize player manager with injected dependencies.

        Args:
            storage: Storage manager for player persistence.
            stats_engine: Stats engine used to build display rows.
            game_manager: Game manager used for score mutation.

        Returns:
            None.
        """
        self._storage = storage
        self._stats_engine = stats_engine
        self._game_manager = game_manager
        self._players = self._load_players()

    def _load_players(self) -> list[Player]:
        """Load player rows from storage into Player objects.

        Args:
            None.

        Returns:
            List of loaded players.
        """
        with self._storage as store:
            rows = store.load()
        players: list[Player] = []
        for row in rows:
            player_id = row.get("player_id")
            if isinstance(player_id, str) and player_id.strip():
                players.append(
                    Player(
                        name=row["name"],
                        number=row["number"],
                        player_id=player_id,
                        score=row.get("score", 0),
                    )
                )
            else:
                players.append(
                    Player(
                        name=row["name"],
                        number=row["number"],
                        score=row.get("score", 0),
                    )
                )
        return players

    def _save_players(self) -> None:
        """Persist current player list to storage.

        Args:
            None.

        Returns:
            None.
        """
        rows = [
            {
                "name": p.name,
                "number": p.number,
                "player_id": p.player_id,
                "score": p.score,
            }
            for p in self._players
        ]
        with self._storage as store:
            store.save(rows)

    def list_players(self) -> list[dict[str, Any]]:
        """Return a serializable view of all players.

        Args:
            None.

        Returns:
            List of player dictionaries.
        """
        return [
            {
                "name": p.name,
                "number": p.number,
                "player_id": p.player_id,
                "score": p.score,
            }
            for p in self._players
        ]

    def add_player(self, name: str, number: int) -> dict[str, Any]:
        """Add a player when name and number are unique.

        Args:
            name: Player name.
            number: Jersey number.

        Returns:
            Dictionary view of the created player.

        Raises:
            DuplicatePlayerError: If name or number already exists.
        """
        clean_name = normalize_name(name)
        if any(player.number == number for player in self._players):
            raise DuplicatePlayerError("Player number already exists.")
        if any(player.name.lower() == clean_name.lower() for player in self._players):
            raise DuplicatePlayerError("Player name already exists.")
        player = Player(name=clean_name, number=number)
        self._players.append(player)
        self._save_players()
        return {
            "name": player.name,
            "number": player.number,
            "player_id": player.player_id,
            "score": player.score,
        }

    def get_player(self, name: str) -> Player:
        """Look up one player by case-insensitive name.

        Args:
            name: Player name to resolve.

        Returns:
            Matching player instance.

        Raises:
            PlayerNotFoundError: If no player with the given name exists.
        """
        clean_name = normalize_name(name)
        for player in self._players:
            if player.name.lower() == clean_name.lower():
                return player
        raise PlayerNotFoundError(f"Player '{clean_name}' not found.")

    def add_points(self, name: str, points: int) -> dict[str, Any]:
        """Add points to an existing player and persist the change.

        Args:
            name: Player name.
            points: Points to add.

        Returns:
            Dictionary view of updated score fields.
        """
        player = self.get_player(name)
        updated_player = self._game_manager.add_score(player, points)
        self._save_players()
        return {
            "name": updated_player.name,
            "number": updated_player.number,
            "score": updated_player.score,
        }

    def iter_stats_rows(self) -> Iterator[tuple[int, str, int, int]]:
        """Yield ranked rows for basic player stats display.

        Args:
            None.

        Returns:
            Iterator of rank, name, number, and score tuples.
        """
        return self._stats_engine.iter_stats_rows(self._players)

    def list_player_ids(self) -> list[str]:
        """Return player IDs in roster order.

        Args:
            None.

        Returns:
            List of player IDs.
        """
        return [player.player_id for player in self._players]

    def player_name_map(self) -> dict[str, str]:
        """Map player IDs to display names.

        Args:
            None.

        Returns:
            Dictionary mapping player IDs to player names.
        """
        return {player.player_id: player.name for player in self._players}

    def remove_player(self, player_id: str) -> Player:
        """Remove a player from the roster by player_id.

        Args:
            player_id: The unique ID of the player to remove.

        Returns:
            The Player object that was removed.

        Raises:
            PlayerNotFoundError: If player_id does not exist in roster.
        """
        for index, player in enumerate(self._players):
            if player.player_id == player_id:
                removed = self._players.pop(index)
                self._save_players()
                for match_players in self._stats_engine._matches.values():
                    match_players.pop(player_id, None)
                return removed
        raise PlayerNotFoundError(f"Player {player_id} not found in roster")
