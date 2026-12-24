"""Structured logging for the browser agent."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.text import Text


console = Console()


def setup_logging(level: str = "INFO", log_file: Path | None = None) -> logging.Logger:
    """Set up structured logging with rich output."""
    logger = logging.getLogger("browser_agent")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    # Rich console handler
    rich_handler = RichHandler(
        console=console,
        show_path=False,
        show_time=True,
        rich_tracebacks=True,
    )
    rich_handler.setLevel(logging.INFO)
    logger.addHandler(rich_handler)

    # File handler
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(str(log_file))
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        logger.addHandler(file_handler)

    return logger


class AgentLogger:
    """High-level logging interface for agent events."""

    def __init__(self, logger: logging.Logger | None = None):
        self.logger = logger or logging.getLogger("browser_agent")

    def step_start(self, step: int, goal: str) -> None:
        """Log the start of a new step."""
        console.rule(f"[bold blue]Step {step}[/bold blue]")
        self.logger.info("Step %d | Goal: %s", step, goal[:100])

    def action_decided(self, action_desc: str, reasoning: str) -> None:
        """Log the decided action with reasoning."""
        console.print(Panel(
            f"[bold]Action:[/bold] {action_desc}\n[dim]Reasoning:[/dim] {reasoning[:200]}",
            title="Decision",
            border_style="cyan",
        ))
        self.logger.info("Action: %s", action_desc)
        self.logger.debug("Reasoning: %s", reasoning)

    def action_result(self, success: bool, description: str, error: str | None = None) -> None:
        """Log the result of an action."""
        if success:
            console.print(f"  [green]OK[/green] {description}")
            self.logger.info("Result: OK - %s", description)
        else:
            console.print(f"  [red]FAILED[/red] {description}: {error}")
            self.logger.warning("Result: FAILED - %s: %s", description, error)

    def progress_update(self, progress: float, trend: str) -> None:
        """Log progress update."""
        bar_len = 20
        filled = int(bar_len * progress / 100)
        bar = "=" * filled + "-" * (bar_len - filled)
        console.print(f"  Progress: [{bar}] {progress:.0f}% ({trend})")

    def safety_blocked(self, reason: str) -> None:
        """Log a safety-blocked action."""
        console.print(f"  [bold red]BLOCKED:[/bold red] {reason}")
        self.logger.warning("Safety blocked: %s", reason)

    def goal_completed(self, result: Any) -> None:
        """Log goal completion."""
        console.print(Panel(
            f"[bold green]Goal Achieved![/bold green]\nResult: {result}",
            border_style="green",
        ))
        self.logger.info("Goal completed with result: %s", result)

    def goal_failed(self, reason: str) -> None:
        """Log goal failure."""
        console.print(Panel(
            f"[bold red]Goal Failed[/bold red]\nReason: {reason}",
            border_style="red",
        ))
        self.logger.error("Goal failed: %s", reason)
