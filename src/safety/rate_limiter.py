"""Rate limiting between browser actions."""

from __future__ import annotations

import asyncio
import time


class RateLimiter:
    """Enforces delays between browser actions to avoid overwhelming sites."""

    def __init__(self, min_delay: float = 1.0, max_delay: float = 5.0):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self._last_action_time: float = 0.0

    async def wait(self) -> float:
        """Wait the required delay before the next action.

        Returns:
            The actual time waited in seconds.
        """
        now = time.monotonic()
        elapsed = now - self._last_action_time

        if elapsed < self.min_delay:
            wait_time = self.min_delay - elapsed
            await asyncio.sleep(wait_time)
        else:
            wait_time = 0.0

        self._last_action_time = time.monotonic()
        return wait_time

    def set_delay(self, delay: float) -> None:
        """Update the minimum delay between actions."""
        self.min_delay = max(0.1, min(delay, self.max_delay))
