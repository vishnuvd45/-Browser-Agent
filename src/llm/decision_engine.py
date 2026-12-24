"""LLM-based decision engine for browser navigation."""

from __future__ import annotations

import json
import logging
from typing import Any

from openai import AsyncOpenAI

from src.browser.actions import Action
from src.config import LLMConfig
from src.llm.context_manager import ContextManager
from src.llm.output_parser import extract_action, extract_is_stuck, extract_progress, parse_llm_response
from src.llm.prompts import (
    GOAL_DECOMPOSITION_PROMPT,
    SUCCESS_DETECTION_PROMPT,
    SYSTEM_PROMPT,
    build_action_prompt,
)

logger = logging.getLogger(__name__)


class DecisionEngine:
    """Uses an LLM to decide what browser action to take next."""

    def __init__(self, config: LLMConfig, context_manager: ContextManager | None = None):
        self.config = config
        self.client = AsyncOpenAI(api_key=config.openai_api_key)
        self.model = config.model
        self.context = context_manager or ContextManager()

    async def decide_action(
        self,
        goal: str,
        page_url: str,
        page_title: str,
        simplified_dom: str,
        content_summary: str,
        progress: float = 0.0,
        sub_goals: list[str] | None = None,
    ) -> tuple[Action, float, bool]:
        """Decide the next action based on current state.

        Returns:
            Tuple of (action, estimated_progress, is_stuck)
        """
        dom_text = self.context.truncate_dom(simplified_dom)
        content_text = self.context.truncate_content(content_summary)
        history = self.context.build_history_for_prompt()

        user_prompt = build_action_prompt(
            goal=goal,
            page_url=page_url,
            page_title=page_title,
            simplified_dom=dom_text,
            content_summary=content_text,
            action_history=history,
            progress=progress,
            sub_goals=sub_goals,
        )

        response = await self._call_llm(SYSTEM_PROMPT, user_prompt)
        parsed = parse_llm_response(response)
        action = extract_action(parsed)
        new_progress = extract_progress(parsed)
        is_stuck = extract_is_stuck(parsed)

        logger.info(
            "Decision: %s | Progress: %.0f%% | Stuck: %s | Reasoning: %s",
            action.describe(), new_progress, is_stuck, action.reasoning[:100],
        )

        return action, new_progress, is_stuck

    async def decompose_goal(self, goal: str) -> list[str]:
        """Break a complex goal into sub-goals."""
        prompt = GOAL_DECOMPOSITION_PROMPT.format(goal=goal)
        response = await self._call_llm(
            "You are a helpful assistant that decomposes goals into steps.",
            prompt,
        )

        try:
            parsed = parse_llm_response(response)
            if isinstance(parsed, list):
                return [str(s) for s in parsed]
            return [str(s) for s in parsed.get("sub_goals", parsed.get("steps", [goal]))]
        except Exception:
            return [goal]

    async def detect_success(
        self,
        goal: str,
        page_url: str,
        page_title: str,
        content_summary: str,
        extracted_data: Any,
        history_summary: str,
    ) -> dict[str, Any]:
        """Evaluate whether the goal has been achieved.

        Returns:
            Dict with goal_achieved, confidence, reason, extracted_result
        """
        prompt = SUCCESS_DETECTION_PROMPT.format(
            goal=goal,
            page_url=page_url,
            page_title=page_title,
            content_summary=content_summary,
            extracted_data=json.dumps(extracted_data, default=str) if extracted_data else "None",
            history_summary=history_summary,
        )

        response = await self._call_llm(
            "You evaluate whether a browser agent has achieved its goal.",
            prompt,
        )

        try:
            return parse_llm_response(response)
        except Exception:
            return {
                "goal_achieved": False,
                "confidence": 0.0,
                "reason": "Could not evaluate goal completion",
                "extracted_result": None,
            }

    async def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Make an LLM API call and return the response text."""
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content or "{}"

    def record_action(
        self,
        action: Action,
        success: bool,
        error: str | None = None,
        page_url: str = "",
    ) -> None:
        """Record an action result in the context history."""
        self.context.add_history_entry({
            "action_description": action.describe(),
            "action_type": action.type.value,
            "success": success,
            "error": error,
            "page_url": page_url,
            "reasoning": action.reasoning,
        })
