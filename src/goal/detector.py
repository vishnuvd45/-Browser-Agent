"""Completion and failure detection for agent goals."""

from __future__ import annotations

from dataclasses import dataclass, field
from collections import Counter


@dataclass
class CompletionDetector:
    """Detects goal completion, failure, and stuck states."""

    max_steps: int = 50
    max_page_revisits: int = 3
    max_same_action_repeats: int = 3

    _page_visits: Counter = field(default_factory=Counter)
    _action_repeats: Counter = field(default_factory=Counter)
    _step_count: int = 0
    _last_action_key: str = ""

    def record_step(self, page_url: str, action_description: str) -> None:
        """Record a step for detection purposes."""
        self._step_count += 1
        self._page_visits[page_url] += 1

        action_key = f"{page_url}::{action_description}"
        self._action_repeats[action_key] += 1
        self._last_action_key = action_key

    def should_stop(self) -> tuple[bool, str]:
        """Check if the agent should stop.

        Returns:
            Tuple of (should_stop, reason)
        """
        if self._step_count >= self.max_steps:
            return True, f"Maximum steps ({self.max_steps}) reached"

        for url, count in self._page_visits.items():
            if count > self.max_page_revisits:
                return True, f"Page visited too many times ({count}x): {url}"

        if self._last_action_key:
            repeats = self._action_repeats[self._last_action_key]
            if repeats > self.max_same_action_repeats:
                return True, f"Same action repeated {repeats} times (loop detected)"

        return False, ""

    def is_looping(self) -> bool:
        """Check if the agent appears to be in a loop."""
        if self._last_action_key:
            return self._action_repeats[self._last_action_key] > 2

        recent_pages = list(self._page_visits.keys())[-5:]
        if len(recent_pages) >= 3:
            if len(set(recent_pages)) <= 2:
                return True

        return False

    def get_stats(self) -> dict:
        """Get current detection statistics."""
        return {
            "steps_taken": self._step_count,
            "max_steps": self.max_steps,
            "unique_pages_visited": len(self._page_visits),
            "most_visited_page": (
                self._page_visits.most_common(1)[0] if self._page_visits else None
            ),
            "is_looping": self.is_looping(),
        }

    def reset(self) -> None:
        """Reset the detector state."""
        self._page_visits.clear()
        self._action_repeats.clear()
        self._step_count = 0
        self._last_action_key = ""
