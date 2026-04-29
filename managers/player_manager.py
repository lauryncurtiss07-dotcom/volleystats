from collections.abc import Iterator

from exceptions import PlayerNotFoundError
from models.player import Player


class PlayerManager:
    def __init__(self, players: list[Player] | None = None) -> None:
        self._players = players or []

    def add_player(self, player: Player) -> None:
        self._players.append(player)

    def get_player(self, name: str) -> Player:
        for player in self._players:
            if player.name == name:
                return player
        raise PlayerNotFoundError(f"Player '{name}' not found.")

    def iter_stats_rows(self) -> Iterator[tuple[int, str, int]]:
        for idx, player in enumerate(self._players, start=1):
            yield (idx, player.name, player.score)
