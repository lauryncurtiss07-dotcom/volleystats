from dataclasses import dataclass


@dataclass
class Player:
    name: str
    score: int = 0

    def __str__(self) -> str:
        return f"{self.name} ({self.score})"
