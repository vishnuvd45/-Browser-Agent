"""Tests for goal management."""

import pytest

from src.goal.manager import GoalManager, GoalStatus
from src.goal.progress import ProgressTracker
from src.goal.detector import CompletionDetector


class TestGoalManager:
    def test_set_goal(self):
        gm = GoalManager()
        gm.set_goal("Find the answer", max_steps=20)
        assert gm.goal == "Find the answer"
        assert gm.status == GoalStatus.IN_PROGRESS
        assert gm.detector.max_steps == 20

    def test_sub_goals(self):
        gm = GoalManager()
        gm.set_goal("Complex task")
        gm.set_sub_goals(["Step 1", "Step 2", "Step 3"])
        assert gm.get_current_sub_goal() == "Step 1"
        assert gm.advance_sub_goal() is True
        assert gm.get_current_sub_goal() == "Step 2"
        assert gm.advance_sub_goal() is True
        assert gm.get_current_sub_goal() == "Step 3"
        assert gm.advance_sub_goal() is False

    def test_mark_completed(self):
        gm = GoalManager()
        gm.set_goal("Task")
        gm.mark_completed("Done!")
        assert gm.status == GoalStatus.COMPLETED
        assert gm.result == "Done!"

    def test_mark_failed(self):
        gm = GoalManager()
        gm.set_goal("Task")
        gm.mark_failed("Stuck in loop")
        assert gm.status == GoalStatus.FAILED
        assert gm.failure_reason == "Stuck in loop"

    def test_extracted_data(self):
        gm = GoalManager()
        gm.set_goal("Extract data")
        gm.add_extracted_data("population", "14 million")
        assert gm.extracted_data["population"] == "14 million"

    def test_should_stop_when_completed(self):
        gm = GoalManager()
        gm.set_goal("Task")
        gm.mark_completed("Done")
        should, reason = gm.should_stop()
        assert should is True

    def test_summary(self):
        gm = GoalManager()
        gm.set_goal("Find info")
        summary = gm.get_summary()
        assert summary["goal"] == "Find info"
        assert summary["status"] == "in_progress"


class TestProgressTracker:
    def test_initial_state(self):
        pt = ProgressTracker()
        assert pt.current_progress == 0.0
        assert pt.get_trend() == "starting"

    def test_update_progress(self):
        pt = ProgressTracker()
        pt.update(25.0)
        assert pt.current_progress == 25.0
        pt.update(50.0)
        assert pt.current_progress == 50.0

    def test_progress_never_decreases(self):
        pt = ProgressTracker()
        pt.update(50.0)
        pt.update(30.0)
        assert pt.current_progress == 50.0

    def test_stall_detection(self):
        pt = ProgressTracker(stall_threshold=3)
        pt.update(50.0)
        pt.update(50.0)
        pt.update(50.0)
        pt.update(50.0)
        assert pt.is_stalled() is True

    def test_trend_improving(self):
        pt = ProgressTracker()
        pt.update(10.0)
        pt.update(20.0)
        pt.update(30.0)
        assert pt.get_trend() == "improving"


class TestCompletionDetector:
    def test_max_steps(self):
        cd = CompletionDetector(max_steps=3)
        cd.record_step("https://a.com", "click 1")
        cd.record_step("https://b.com", "click 2")
        cd.record_step("https://c.com", "click 3")
        should, reason = cd.should_stop()
        assert should is True
        assert "Maximum steps" in reason

    def test_page_revisit_detection(self):
        cd = CompletionDetector(max_page_revisits=2, max_steps=100)
        cd.record_step("https://a.com", "click 1")
        cd.record_step("https://a.com", "click 2")
        cd.record_step("https://a.com", "click 3")
        should, reason = cd.should_stop()
        assert should is True
        assert "visited too many times" in reason

    def test_action_repeat_detection(self):
        cd = CompletionDetector(max_same_action_repeats=2, max_steps=100)
        cd.record_step("https://a.com", "click button")
        cd.record_step("https://a.com", "click button")
        cd.record_step("https://a.com", "click button")
        should, reason = cd.should_stop()
        assert should is True
        assert "loop detected" in reason

    def test_no_stop_under_limits(self):
        cd = CompletionDetector(max_steps=10)
        cd.record_step("https://a.com", "click 1")
        cd.record_step("https://b.com", "click 2")
        should, _ = cd.should_stop()
        assert should is False

    def test_loop_detection(self):
        cd = CompletionDetector(max_steps=100)
        cd.record_step("https://a.com", "click same")
        cd.record_step("https://a.com", "click same")
        cd.record_step("https://a.com", "click same")
        assert cd.is_looping() is True

    def test_stats(self):
        cd = CompletionDetector(max_steps=50)
        cd.record_step("https://a.com", "action 1")
        cd.record_step("https://b.com", "action 2")
        stats = cd.get_stats()
        assert stats["steps_taken"] == 2
        assert stats["unique_pages_visited"] == 2
