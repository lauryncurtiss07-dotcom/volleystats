"""Storage backends for persisted JSON data."""

import json
import os
from pathlib import Path
from types import TracebackType

DATA_DIR = os.environ.get("DATA_DIR", "data")
os.makedirs(DATA_DIR, exist_ok=True)


class StorageManager:
    """Context-managed JSON storage for lists of dictionaries."""

    def __init__(self, path: str) -> None:
        """Initialize storage with a target JSON path.

        Args:
            path: File path for persisted JSON records.

        Returns:
            None.
        """
        raw_path = Path(path)
        if raw_path.is_absolute():
            self._path = raw_path
        else:
            parts = raw_path.parts
            if parts and parts[0] == "data":
                raw_path = Path(*parts[1:]) if len(parts) > 1 else Path(raw_path.name)
            self._path = Path(DATA_DIR) / raw_path

    def __enter__(self) -> "StorageManager":
        """Prepare the storage directory and return the active storage manager.

        Args:
            None.

        Returns:
            Active storage manager instance.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        """Exit the storage context manager without suppressing exceptions.

        Args:
            exc_type: Exception type raised inside context, if any.
            exc_val: Exception value raised inside context, if any.
            exc_tb: Traceback associated with the exception, if any.

        Returns:
            False so exceptions propagate to callers.
        """
        return False

    def load(self) -> list[dict]:
        """Load a JSON array from storage.

        Args:
            None.

        Returns:
            List of dictionary rows, or an empty list when file is absent.
        """
        if not self._path.exists():
            return []
        with self._path.open("r", encoding="utf-8") as file_handle:
            return json.load(file_handle)

    def save(self, rows: list[dict]) -> None:
        """Persist rows to storage as pretty-printed JSON.

        Args:
            rows: Serialisable rows to persist.

        Returns:
            None.
        """
        with self._path.open("w", encoding="utf-8") as file_handle:
            json.dump(rows, file_handle, indent=2)


class JsonStorage(StorageManager):
    """Backward-compatible alias for StorageManager."""
