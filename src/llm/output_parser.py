"""Parse LLM output into structured actions."""

from __future__ import annotations

import json
import re
from typing import Any

from src.browser.actions import Action, ActionType


def parse_llm_response(response_text: str) -> dict[str, Any]:
    """Parse the LLM's JSON response into a structured dictionary.

    Handles common issues like markdown code blocks, trailing commas, etc.
    """
    text = response_text.strip()

    # Remove markdown code block wrappers
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    text = text.strip()

    # Remove trailing commas before closing braces/brackets
    text = re.sub(r",\s*([}\]])", r"\1", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

    raise ValueError(f"Could not parse LLM response as JSON: {text[:200]}")


def extract_action(parsed: dict[str, Any]) -> Action:
    """Extract an Action from the parsed LLM response."""
    action_data = parsed.get("action", parsed)
    reasoning = parsed.get("reasoning", "")

    action_type_str = action_data.get("type", "").lower()

    try:
        action_type = ActionType(action_type_str)
    except ValueError:
        # Try matching by prefix
        for at in ActionType:
            if at.value.startswith(action_type_str):
                action_type = at
                break
        else:
            raise ValueError(f"Unknown action type: {action_type_str}")

    return Action(
        type=action_type,
        element_id=action_data.get("element_id"),
        text=action_data.get("text"),
        direction=action_data.get("direction"),
        seconds=action_data.get("seconds"),
        selector=action_data.get("selector"),
        result=action_data.get("result"),
        reasoning=reasoning,
    )


def extract_progress(parsed: dict[str, Any]) -> float:
    """Extract progress assessment from parsed response."""
    assessment = parsed.get("progress_assessment", "0%")
    if isinstance(assessment, (int, float)):
        return float(assessment)
    # Extract number from string like "50%"
    match = re.search(r"(\d+)", str(assessment))
    if match:
        return float(match.group(1))
    return 0.0


def extract_is_stuck(parsed: dict[str, Any]) -> bool:
    """Extract stuck detection from parsed response."""
    return bool(parsed.get("is_stuck", False))
