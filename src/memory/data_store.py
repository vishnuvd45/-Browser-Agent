"""Accumulated data storage for extracted information."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class DataStore:
    """Stores data extracted by the agent during navigation."""

    def __init__(self):
        self._data: dict[str, Any] = {}
        self._extraction_log: list[dict] = []

    def store(self, key: str, value: Any, source_url: str = "") -> None:
        """Store an extracted data item."""
        self._data[key] = value
        self._extraction_log.append({
            "key": key,
            "value": value,
            "source_url": source_url,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a stored data item."""
        return self._data.get(key, default)

    def get_all(self) -> dict[str, Any]:
        """Get all stored data."""
        return self._data.copy()

    def get_log(self) -> list[dict]:
        """Get the extraction log."""
        return self._extraction_log.copy()

    def has(self, key: str) -> bool:
        """Check if a key exists."""
        return key in self._data

    def clear(self) -> None:
        """Clear all stored data."""
        self._data.clear()
        self._extraction_log.clear()
