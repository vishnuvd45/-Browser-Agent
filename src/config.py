"""Configuration management for the Browser Agent."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class BrowserConfig(BaseSettings):
    """Browser automation settings."""

    headless: bool = Field(default=True, description="Run browser in headless mode")
    timeout: int = Field(default=30000, description="Default timeout in milliseconds")
    viewport_width: int = Field(default=1280, description="Browser viewport width")
    viewport_height: int = Field(default=800, description="Browser viewport height")
    user_agent: str | None = Field(default=None, description="Custom user agent string")
    slow_mo: int = Field(default=0, description="Slow down actions by this many ms")


class LLMConfig(BaseSettings):
    """LLM configuration."""

    openai_api_key: str = Field(default="", description="OpenAI API key")
    model: str = Field(default="gpt-4o", description="Model name")
    temperature: float = Field(default=0.1, description="Sampling temperature")
    max_tokens: int = Field(default=4096, description="Max output tokens")

    model_config = {"env_prefix": "OPENAI_", "env_file": ".env", "extra": "ignore"}


class SafetyConfig(BaseSettings):
    """Safety guardrails configuration."""

    max_steps: int = Field(default=50, description="Maximum number of agent steps")
    action_delay: float = Field(default=1.0, description="Delay between actions in seconds")
    blocked_domains: list[str] = Field(default_factory=list, description="Blocked domain list")
    allowed_domains: list[str] = Field(default_factory=list, description="If set, only these domains allowed")
    enable_confirmation_mode: bool = Field(default=False, description="Ask user before each action")
    max_page_revisits: int = Field(default=3, description="Max times to revisit same page")
    max_same_action_repeats: int = Field(default=3, description="Max times to repeat same action")
    sensitive_field_patterns: list[str] = Field(
        default_factory=lambda: [
            "password", "passwd", "credit.?card", "ssn", "social.?security",
            "cvv", "cvc", "secret", "token",
        ],
        description="Patterns for sensitive form fields to avoid",
    )


class AgentConfig(BaseSettings):
    """Top-level agent configuration."""

    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    reports_dir: Path = Field(default=Path("reports"), description="Directory for session reports")
    screenshots_dir: Path = Field(default=Path("reports/screenshots"), description="Directory for screenshots")

    model_config = {"env_file": ".env", "extra": "ignore"}

    def ensure_dirs(self) -> None:
        """Create output directories if they don't exist."""
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)


def load_config(**overrides) -> AgentConfig:
    """Load configuration from environment and overrides."""
    from dotenv import load_dotenv
    load_dotenv()

    browser_overrides = {}
    llm_overrides = {}
    safety_overrides = {}
    top_overrides = {}

    browser_fields = set(BrowserConfig.model_fields.keys())
    llm_fields = set(LLMConfig.model_fields.keys())
    safety_fields = set(SafetyConfig.model_fields.keys())

    for key, value in overrides.items():
        if key in browser_fields:
            browser_overrides[key] = value
        elif key in llm_fields:
            llm_overrides[key] = value
        elif key in safety_fields:
            safety_overrides[key] = value
        else:
            top_overrides[key] = value

    api_key = overrides.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")
    model = overrides.get("model") or os.getenv("OPENAI_MODEL", "gpt-4o")

    config = AgentConfig(
        browser=BrowserConfig(**browser_overrides),
        llm=LLMConfig(openai_api_key=api_key, model=model, **{
            k: v for k, v in llm_overrides.items() if k not in ("openai_api_key", "model")
        }),
        safety=SafetyConfig(**safety_overrides),
        **top_overrides,
    )
    config.ensure_dirs()
    return config
