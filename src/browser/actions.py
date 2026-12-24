"""Action definitions for browser interactions."""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Supported browser action types."""
    CLICK = "click"
    TYPE = "type"
    SCROLL = "scroll"
    NAVIGATE = "navigate"
    GO_BACK = "go_back"
    WAIT = "wait"
    SELECT = "select"
    HOVER = "hover"
    EXTRACT_DATA = "extract_data"
    DONE = "done"
    SCREENSHOT = "screenshot"


class Action(BaseModel):
    """A single browser action to execute."""

    type: ActionType = Field(description="The type of action to perform")
    element_id: int | None = Field(default=None, description="Target element ID from DOM")
    text: str | None = Field(default=None, description="Text to type or URL to navigate to")
    direction: str | None = Field(default=None, description="Scroll direction: up or down")
    seconds: float | None = Field(default=None, description="Seconds to wait")
    selector: str | None = Field(default=None, description="CSS selector for data extraction")
    result: str | None = Field(default=None, description="Result message for done action")
    reasoning: str = Field(default="", description="Chain-of-thought reasoning for this action")

    def describe(self) -> str:
        """Human-readable description of the action."""
        match self.type:
            case ActionType.CLICK:
                return f"Click element [{self.element_id}]"
            case ActionType.TYPE:
                return f"Type '{self.text}' into element [{self.element_id}]"
            case ActionType.SCROLL:
                return f"Scroll {self.direction}"
            case ActionType.NAVIGATE:
                return f"Navigate to {self.text}"
            case ActionType.GO_BACK:
                return "Go back to previous page"
            case ActionType.WAIT:
                return f"Wait {self.seconds} seconds"
            case ActionType.SELECT:
                return f"Select '{self.text}' in element [{self.element_id}]"
            case ActionType.HOVER:
                return f"Hover over element [{self.element_id}]"
            case ActionType.EXTRACT_DATA:
                return f"Extract data with selector '{self.selector}'"
            case ActionType.DONE:
                return f"Done: {self.result}"
            case ActionType.SCREENSHOT:
                return "Take screenshot"
            case _:
                return f"Unknown action: {self.type}"


class ActionResult(BaseModel):
    """Result of executing a browser action."""

    success: bool = Field(description="Whether the action succeeded")
    action: Action = Field(description="The action that was executed")
    error: str | None = Field(default=None, description="Error message if action failed")
    extracted_data: Any = Field(default=None, description="Data extracted by the action")
    screenshot_path: str | None = Field(default=None, description="Path to screenshot taken after action")
    page_url: str = Field(default="", description="Current page URL after action")
    page_title: str = Field(default="", description="Current page title after action")
    timestamp: str = Field(default="", description="ISO timestamp of action execution")

    def describe(self) -> str:
        """Human-readable description of the result."""
        status = "OK" if self.success else f"FAILED: {self.error}"
        return f"{self.action.describe()} -> {status}"
