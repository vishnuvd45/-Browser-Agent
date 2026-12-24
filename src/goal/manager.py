"""Goal management — decomposition, tracking, and status."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.goal.detector import CompletionDetector
from src.goal.progress import ProgressTracker


class GoalStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class GoalManager:
    """Manages the agent's goal lifecycle."""

    goal: str = ""
    sub_goals: list[str] = field(default_factory=list)
    current_sub_goal_index: int = 0
    status: GoalStatus = GoalStatus.PENDING
    result: Any = None
    failure_reason: str = ""

    progress: ProgressTracker = field(default_factory=ProgressTracker)
    detector: CompletionDetector = field(default_factory=CompletionDetector)

    extracted_data: dict[str, Any] = field(default_factory=dict)

    def set_goal(self, goal: str, max_steps: int = 50) -> None:
        """Set the primary goal."""
        self.goal = goal
        self.status = GoalStatus.IN_PROGRESS
        self.result = None
        self.failure_reason = ""
        self.extracted_data.clear()
        self.progress.reset()
        self.detector = CompletionDetector(max_steps=max_steps)

    def set_sub_goals(self, sub_goals: list[str]) -> None:
        """Set decomposed sub-goals."""
        self.sub_goals = sub_goals
        self.current_sub_goal_index = 0

    def get_current_sub_goal(self) -> str | None:
        """Get the current sub-goal being worked on."""
        if not self.sub_goals or self.current_sub_goal_index >= len(self.sub_goals):
            return None
        return self.sub_goals[self.current_sub_goal_index]

    def advance_sub_goal(self) -> bool:
        """Move to the next sub-goal. Returns True if there are more."""
        self.current_sub_goal_index += 1
        return self.current_sub_goal_index < len(self.sub_goals)

    def record_step(self, page_url: str, action_description: str, progress: float) -> None:
        """Record a step and update progress."""
        self.detector.record_step(page_url, action_description)
        self.progress.update(progress)

    def add_extracted_data(self, key: str, value: Any) -> None:
        """Add extracted data."""
        self.extracted_data[key] = value

    def mark_completed(self, result: Any = None) -> None:
        """Mark the goal as completed."""
        self.status = GoalStatus.COMPLETED
        self.result = result
        self.progress.update(100.0)

    def mark_failed(self, reason: str) -> None:
        """Mark the goal as failed."""
        self.status = GoalStatus.FAILED
        self.failure_reason = reason

    def should_stop(self) -> tuple[bool, str]:
        """Check if the agent should stop."""
        if self.status in (GoalStatus.COMPLETED, GoalStatus.FAILED):
            return True, f"Goal {self.status.value}"

        should, reason = self.detector.should_stop()
        if should:
            return True, reason

        if self.progress.is_stalled():
            return True, "Progress has stalled"

        return False, ""

    def get_summary(self) -> dict:
        """Get a summary of goal status."""
        return {
            "goal": self.goal,
            "status": self.status.value,
            "sub_goals": self.sub_goals,
            "current_sub_goal": self.get_current_sub_goal(),
            "progress": self.progress.current_progress,
            "progress_trend": self.progress.get_trend(),
            "steps_taken": self.detector._step_count,
            "max_steps": self.detector.max_steps,
            "is_looping": self.detector.is_looping(),
            "extracted_data": self.extracted_data,
            "result": self.result,
            "failure_reason": self.failure_reason,
        }
