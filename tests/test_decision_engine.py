"""Tests for the LLM decision engine output parsing."""

import pytest

from src.browser.actions import ActionType
from src.llm.output_parser import extract_action, extract_is_stuck, extract_progress, parse_llm_response


class TestParseLLMResponse:
    def test_parse_valid_json(self):
        response = '{"reasoning": "test", "action": {"type": "click", "element_id": 5}}'
        result = parse_llm_response(response)
        assert result["reasoning"] == "test"
        assert result["action"]["type"] == "click"

    def test_parse_json_with_markdown(self):
        response = '```json\n{"reasoning": "test", "action": {"type": "click", "element_id": 5}}\n```'
        result = parse_llm_response(response)
        assert result["action"]["type"] == "click"

    def test_parse_json_with_trailing_comma(self):
        response = '{"reasoning": "test", "action": {"type": "click", "element_id": 5,},}'
        result = parse_llm_response(response)
        assert result["action"]["type"] == "click"

    def test_parse_invalid_json_raises(self):
        with pytest.raises(ValueError):
            parse_llm_response("not json at all")

    def test_parse_json_embedded_in_text(self):
        response = 'Here is my response: {"reasoning": "test", "action": {"type": "done", "result": "found it"}}'
        result = parse_llm_response(response)
        assert result["action"]["type"] == "done"


class TestExtractAction:
    def test_extract_click_action(self):
        parsed = {
            "reasoning": "Click the button",
            "action": {"type": "click", "element_id": 3},
        }
        action = extract_action(parsed)
        assert action.type == ActionType.CLICK
        assert action.element_id == 3
        assert action.reasoning == "Click the button"

    def test_extract_type_action(self):
        parsed = {
            "reasoning": "Type search query",
            "action": {"type": "type", "element_id": 2, "text": "hello"},
        }
        action = extract_action(parsed)
        assert action.type == ActionType.TYPE
        assert action.text == "hello"

    def test_extract_navigate_action(self):
        parsed = {
            "reasoning": "Go to page",
            "action": {"type": "navigate", "text": "https://example.com"},
        }
        action = extract_action(parsed)
        assert action.type == ActionType.NAVIGATE
        assert action.text == "https://example.com"

    def test_extract_done_action(self):
        parsed = {
            "reasoning": "Goal achieved",
            "action": {"type": "done", "result": "The population is 14 million"},
        }
        action = extract_action(parsed)
        assert action.type == ActionType.DONE
        assert "14 million" in action.result

    def test_extract_scroll_action(self):
        parsed = {
            "reasoning": "Need to see more",
            "action": {"type": "scroll", "direction": "down"},
        }
        action = extract_action(parsed)
        assert action.type == ActionType.SCROLL
        assert action.direction == "down"

    def test_extract_unknown_type_raises(self):
        parsed = {"reasoning": "", "action": {"type": "fly_to_mars"}}
        with pytest.raises(ValueError):
            extract_action(parsed)


class TestExtractProgress:
    def test_extract_percentage_string(self):
        assert extract_progress({"progress_assessment": "50%"}) == 50.0

    def test_extract_number(self):
        assert extract_progress({"progress_assessment": 75}) == 75.0

    def test_extract_text_with_number(self):
        assert extract_progress({"progress_assessment": "About 30% done"}) == 30.0

    def test_extract_missing(self):
        assert extract_progress({}) == 0.0


class TestExtractIsStuck:
    def test_stuck_true(self):
        assert extract_is_stuck({"is_stuck": True}) is True

    def test_stuck_false(self):
        assert extract_is_stuck({"is_stuck": False}) is False

    def test_stuck_missing(self):
        assert extract_is_stuck({}) is False
