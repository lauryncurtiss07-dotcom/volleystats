import json
from pathlib import Path


class JsonStorage:
    def __init__(self, path: str) -> None:
        self._path = Path(path)

    def __enter__(self):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False

    def load(self) -> list[dict]:
        if not self._path.exists():
            return []
        with self._path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def save(self, rows: list[dict]) -> None:
        with self._path.open("w", encoding="utf-8") as fh:
            json.dump(rows, fh, indent=2)
