"""Goal management — tracking, decomposition, and completion detection."""

from src.goal.manager import GoalManager
from src.goal.detector import CompletionDetector
from src.goal.progress import ProgressTracker

__all__ = ["GoalManager", "CompletionDetector", "ProgressTracker"]
