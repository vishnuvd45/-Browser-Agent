"""API request and response schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    """Request to start an agent run."""
    goal: str = Field(description="Natural language goal for the agent")
    starting_url: str = Field(default="https://www.google.com", description="URL to start from")
    max_steps: int = Field(default=50, description="Maximum steps")
    headless: bool = Field(default=True, description="Run in headless mode")
    model: str = Field(default="gpt-4o", description="LLM model to use")


class StepUpdate(BaseModel):
    """Update for a single agent step."""
    step: int
    action: str
    reasoning: str
    success: bool
    screenshot_path: str | None = None
    url: str = ""
    progress: float = 0.0


class RunResponse(BaseModel):
    """Response from an agent run."""
    success: bool
    goal: str
    result: Any = None
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    steps_taken: int = 0
    duration_seconds: float = 0.0
    report_path: str | None = None
    failure_reason: str = ""
    session_id: str = ""


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "ok"
    version: str = "1.0.0"
