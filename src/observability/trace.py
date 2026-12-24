"""Action trace for recording the full execution path."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class TraceEntry:
    """A single trace entry capturing an action and its context."""
    step: int
    timestamp: str
    action_type: str
    action_description: str
    reasoning: str
    page_url: str
    page_title: str
    success: bool
    error: str | None = None
    screenshot_path: str | None = None
    extracted_data: Any = None
    progress: float = 0.0
    duration_ms: float = 0.0


class ActionTrace:
    """Records the full execution trace."""

    def __init__(self):
        self._entries: list[TraceEntry] = []
        self._start_time: str = datetime.now(timezone.utc).isoformat()
        self._metadata: dict[str, Any] = {}

    def add_entry(self, **kwargs) -> TraceEntry:
        """Add a new trace entry."""
        entry = TraceEntry(**kwargs)
        self._entries.append(entry)
        return entry

    def set_metadata(self, key: str, value: Any) -> None:
        """Set trace metadata."""
        self._metadata[key] = value

    @property
    def entries(self) -> list[TraceEntry]:
        return self._entries.copy()

    def to_dict(self) -> dict[str, Any]:
        """Convert the full trace to a dictionary."""
        return {
            "start_time": self._start_time,
            "end_time": datetime.now(timezone.utc).isoformat(),
            "metadata": self._metadata,
            "total_steps": len(self._entries),
            "entries": [
                {
                    "step": e.step,
                    "timestamp": e.timestamp,
                    "action_type": e.action_type,
                    "action_description": e.action_description,
                    "reasoning": e.reasoning,
                    "page_url": e.page_url,
                    "page_title": e.page_title,
                    "success": e.success,
                    "error": e.error,
                    "screenshot_path": e.screenshot_path,
                    "progress": e.progress,
                    "duration_ms": e.duration_ms,
                }
                for e in self._entries
            ],
        }

    def save(self, filepath: Path) -> None:
        """Save the trace to a JSON file."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(self.to_dict(), f, indent=2, default=str)
