"""Tests for action definitions and results."""

import pytest

from src.browser.actions import Action, ActionResult, ActionType


def test_action_type_values():
    assert ActionType.CLICK.value == "click"
    assert ActionType.TYPE.value == "type"
    assert ActionType.NAVIGATE.value == "navigate"
    assert ActionType.DONE.value == "done"


def test_click_action():
    action = Action(type=ActionType.CLICK, element_id=5, reasoning="Clicking the search button")
    assert action.type == ActionType.CLICK
    assert action.element_id == 5
    desc = action.describe()
    assert "Click" in desc
    assert "[5]" in desc


def test_type_action():
    action = Action(type=ActionType.TYPE, element_id=3, text="hello world")
    desc = action.describe()
    assert "Type" in desc
    assert "hello world" in desc
    assert "[3]" in desc


def test_navigate_action():
    action = Action(type=ActionType.NAVIGATE, text="https://example.com")
    desc = action.describe()
    assert "Navigate" in desc
    assert "example.com" in desc


def test_scroll_action():
    action = Action(type=ActionType.SCROLL, direction="down")
    desc = action.describe()
    assert "Scroll" in desc
    assert "down" in desc


def test_done_action():
    action = Action(type=ActionType.DONE, result="Found the answer: 42")
    desc = action.describe()
    assert "Done" in desc
    assert "42" in desc


def test_wait_action():
    action = Action(type=ActionType.WAIT, seconds=3.0)
    desc = action.describe()
    assert "Wait" in desc
    assert "3" in desc


def test_extract_data_action():
    action = Action(type=ActionType.EXTRACT_DATA, selector=".result")
    desc = action.describe()
    assert "Extract" in desc
    assert ".result" in desc


def test_action_result_success():
    action = Action(type=ActionType.CLICK, element_id=1)
    result = ActionResult(
        success=True,
        action=action,
        page_url="https://example.com",
        page_title="Example",
        timestamp="2024-01-01T00:00:00Z",
    )
    assert result.success
    assert "OK" in result.describe()


def test_action_result_failure():
    action = Action(type=ActionType.CLICK, element_id=1)
    result = ActionResult(
        success=False,
        action=action,
        error="Element not found",
        page_url="https://example.com",
        page_title="Example",
        timestamp="2024-01-01T00:00:00Z",
    )
    assert not result.success
    assert "FAILED" in result.describe()
    assert "Element not found" in result.describe()


def test_action_with_reasoning():
    action = Action(
        type=ActionType.CLICK,
        element_id=7,
        reasoning="The search button will submit the query",
    )
    assert action.reasoning == "The search button will submit the query"
