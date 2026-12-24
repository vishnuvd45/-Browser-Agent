"""Action history tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class HistoryEntry:
    """A single entry in the action history."""
    step: int
    action_type: str
    action_description: str
    reasoning: str
    success: bool
    error: str | None
    page_url: str
    page_title: str
    screenshot_path: str | None
    extracted_data: Any
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "step": self.step,
            "action_type": self.action_type,
            "action_description": self.action_description,
            "reasoning": self.reasoning,
            "success": self.success,
            "error": self.error,
            "page_url": self.page_url,
            "page_title": self.page_title,
            "screenshot_path": self.screenshot_path,
            "extracted_data": self.extracted_data,
            "timestamp": self.timestamp,
        }


class ActionHistory:
    """Maintains the full action history for a session."""

    def __init__(self):
        self._entries: list[HistoryEntry] = []
        self._step_counter = 0

    def add(
        self,
        action_type: str,
        action_description: str,
        reasoning: str,
        success: bool,
        error: str | None = None,
        page_url: str = "",
        page_title: str = "",
        screenshot_path: str | None = None,
        extracted_data: Any = None,
    ) -> HistoryEntry:
        """Add a new entry to the history."""
        self._step_counter += 1
        entry = HistoryEntry(
            step=self._step_counter,
            action_type=action_type,
            action_description=action_description,
            reasoning=reasoning,
            success=success,
            error=error,
            page_url=page_url,
            page_title=page_title,
            screenshot_path=screenshot_path,
            extracted_data=extracted_data,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self._entries.append(entry)
        return entry

    def get_all(self) -> list[HistoryEntry]:
        """Get all history entries."""
        return self._entries.copy()

    def get_recent(self, n: int = 10) -> list[HistoryEntry]:
        """Get the most recent n entries."""
        return self._entries[-n:]

    def get_summary(self) -> str:
        """Get a text summary of the history."""
        lines = []
        for entry in self._entries:
            status = "OK" if entry.success else f"FAILED: {entry.error}"
            lines.append(f"Step {entry.step}: {entry.action_description} -> {status}")
        return "\n".join(lines)

    @property
    def step_count(self) -> int:
        return self._step_counter

    def to_dicts(self) -> list[dict]:
        """Convert all entries to dictionaries."""
        return [e.to_dict() for e in self._entries]
