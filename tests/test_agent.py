"""Tests for the main BrowserAgent class (unit-level, no browser needed)."""

import pytest

from src.agent import BrowserAgent, AgentResult
from src.config import AgentConfig, load_config
from src.memory.history import ActionHistory
from src.memory.page_cache import PageCache
from src.memory.data_store import DataStore
from src.llm.context_manager import ContextManager


class TestAgentResult:
    def test_default_result(self):
        result = AgentResult(success=False, goal="test")
        assert result.success is False
        assert result.goal == "test"
        assert result.steps_taken == 0
        assert result.extracted_data == {}

    def test_successful_result(self):
        result = AgentResult(
            success=True,
            goal="Find data",
            result="Found it",
            extracted_data={"key": "value"},
            steps_taken=5,
            duration_seconds=10.5,
            session_id="test_123",
        )
        assert result.success is True
        assert result.result == "Found it"
        assert result.steps_taken == 5


class TestActionHistory:
    def test_add_and_retrieve(self):
        history = ActionHistory()
        entry = history.add(
            action_type="click",
            action_description="Click button",
            reasoning="Need to click",
            success=True,
            page_url="https://example.com",
            page_title="Example",
        )
        assert entry.step == 1
        assert len(history.get_all()) == 1

    def test_step_counting(self):
        history = ActionHistory()
        history.add(action_type="click", action_description="a", reasoning="", success=True)
        history.add(action_type="type", action_description="b", reasoning="", success=True)
        assert history.step_count == 2

    def test_recent_entries(self):
        history = ActionHistory()
        for i in range(20):
            history.add(action_type="click", action_description=f"action {i}", reasoning="", success=True)
        recent = history.get_recent(5)
        assert len(recent) == 5
        assert recent[0].step == 16

    def test_summary(self):
        history = ActionHistory()
        history.add(action_type="click", action_description="Click A", reasoning="", success=True)
        history.add(action_type="type", action_description="Type B", reasoning="", success=False, error="Not found")
        summary = history.get_summary()
        assert "Click A" in summary
        assert "FAILED" in summary


class TestPageCache:
    def test_record_and_query(self):
        cache = PageCache()
        visit = cache.record_visit("https://example.com", "Example")
        assert visit.visit_count == 1
        assert cache.has_visited("https://example.com")
        assert cache.get_visit_count("https://example.com") == 1

    def test_multiple_visits(self):
        cache = PageCache()
        cache.record_visit("https://example.com")
        cache.record_visit("https://example.com")
        cache.record_visit("https://example.com")
        assert cache.get_visit_count("https://example.com") == 3

    def test_not_visited(self):
        cache = PageCache()
        assert cache.has_visited("https://never.com") is False
        assert cache.get_visit_count("https://never.com") == 0

    def test_max_entries(self):
        cache = PageCache(max_entries=3)
        cache.record_visit("https://a.com")
        cache.record_visit("https://b.com")
        cache.record_visit("https://c.com")
        cache.record_visit("https://d.com")
        assert len(cache.get_all_visits()) == 3


class TestDataStore:
    def test_store_and_get(self):
        store = DataStore()
        store.store("population", "14 million", "https://wiki.com")
        assert store.get("population") == "14 million"
        assert store.has("population")

    def test_get_default(self):
        store = DataStore()
        assert store.get("missing", "default") == "default"

    def test_get_all(self):
        store = DataStore()
        store.store("a", 1)
        store.store("b", 2)
        data = store.get_all()
        assert len(data) == 2

    def test_log(self):
        store = DataStore()
        store.store("key", "value", "https://source.com")
        log = store.get_log()
        assert len(log) == 1
        assert log[0]["source_url"] == "https://source.com"

    def test_clear(self):
        store = DataStore()
        store.store("a", 1)
        store.clear()
        assert store.get_all() == {}


class TestContextManager:
    def test_add_and_get_history(self):
        cm = ContextManager(max_history_entries=5)
        for i in range(3):
            cm.add_history_entry({"action_description": f"action {i}", "success": True})
        assert len(cm.get_recent_history()) == 3

    def test_truncates_history(self):
        cm = ContextManager(max_history_entries=3)
        for i in range(10):
            cm.add_history_entry({"action_description": f"action {i}", "success": True})
        recent = cm.get_recent_history()
        assert len(recent) == 3
        assert recent[0]["action_description"] == "action 7"

    def test_full_history_preserved(self):
        cm = ContextManager(max_history_entries=3)
        for i in range(10):
            cm.add_history_entry({"action_description": f"action {i}", "success": True})
        assert len(cm.get_full_history()) == 10

    def test_truncate_dom(self):
        cm = ContextManager(max_dom_chars=50)
        long_dom = "a" * 100
        truncated = cm.truncate_dom(long_dom)
        assert len(truncated) < 100
        assert "truncated" in truncated

    def test_summarize_old_history(self):
        cm = ContextManager(max_history_entries=3)
        for i in range(6):
            cm.add_history_entry({
                "action_description": f"action {i}",
                "success": True,
                "page_url": f"https://page{i}.com",
            })
        summary = cm.summarize_old_history()
        assert "3" in summary  # 3 earlier actions
