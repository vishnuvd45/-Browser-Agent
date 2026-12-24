"""Execution timeline for visualizing the agent's journey."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TimelineEvent:
    """A single event in the execution timeline."""
    timestamp: str
    event_type: str  # "action", "navigation", "extraction", "error", "goal"
    description: str
    details: dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0


class ExecutionTimeline:
    """Tracks the execution timeline for visualization."""

    def __init__(self):
        self._events: list[TimelineEvent] = []
        self._session_start = datetime.now(timezone.utc)

    def add_event(
        self,
        event_type: str,
        description: str,
        details: dict[str, Any] | None = None,
        duration_ms: float = 0.0,
    ) -> TimelineEvent:
        """Add a new event to the timeline."""
        event = TimelineEvent(
            timestamp=datetime.now(timezone.utc).isoformat(),
            event_type=event_type,
            description=description,
            details=details or {},
            duration_ms=duration_ms,
        )
        self._events.append(event)
        return event

    @property
    def events(self) -> list[TimelineEvent]:
        return self._events.copy()

    def get_duration_seconds(self) -> float:
        """Get the total timeline duration in seconds."""
        elapsed = datetime.now(timezone.utc) - self._session_start
        return elapsed.total_seconds()

    def get_summary(self) -> dict[str, Any]:
        """Get a summary of the timeline."""
        event_counts: dict[str, int] = {}
        for event in self._events:
            event_counts[event.event_type] = event_counts.get(event.event_type, 0) + 1

        return {
            "total_events": len(self._events),
            "duration_seconds": self.get_duration_seconds(),
            "event_counts": event_counts,
            "start_time": self._session_start.isoformat(),
        }

    def to_dicts(self) -> list[dict[str, Any]]:
        """Convert all events to dictionaries."""
        return [
            {
                "timestamp": e.timestamp,
                "event_type": e.event_type,
                "description": e.description,
                "details": e.details,
                "duration_ms": e.duration_ms,
            }
            for e in self._events
        ]
