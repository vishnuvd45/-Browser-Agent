"""Progress tracking for goal completion."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ProgressTracker:
    """Tracks progress toward goal completion."""

    current_progress: float = 0.0
    progress_history: list[float] = field(default_factory=list)
    stall_threshold: int = 5
    _stall_count: int = 0

    def update(self, new_progress: float) -> None:
        """Update progress with a new estimate."""
        self.progress_history.append(new_progress)

        if new_progress <= self.current_progress:
            self._stall_count += 1
        else:
            self._stall_count = 0

        self.current_progress = max(self.current_progress, new_progress)

    def is_stalled(self) -> bool:
        """Check if progress has stalled (no improvement for several steps)."""
        return self._stall_count >= self.stall_threshold

    def get_trend(self) -> str:
        """Get the current progress trend."""
        if len(self.progress_history) < 2:
            return "starting"

        recent = self.progress_history[-3:]
        if len(recent) < 2:
            return "starting"

        if recent[-1] > recent[0]:
            return "improving"
        elif recent[-1] == recent[0]:
            return "stalled"
        else:
            return "regressing"

    def reset(self) -> None:
        """Reset progress tracking."""
        self.current_progress = 0.0
        self.progress_history.clear()
        self._stall_count = 0
