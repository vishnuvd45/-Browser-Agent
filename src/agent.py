"""Main BrowserAgent class — orchestrates the full agent loop."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from src.browser.actions import Action, ActionResult, ActionType
from src.browser.controller import BrowserController
from src.config import AgentConfig, load_config
from src.goal.manager import GoalManager, GoalStatus
from src.llm.context_manager import ContextManager
from src.llm.decision_engine import DecisionEngine
from src.memory.data_store import DataStore
from src.memory.history import ActionHistory
from src.memory.page_cache import PageCache
from src.observability.logger import AgentLogger, setup_logging
from src.observability.report import ReportGenerator
from src.observability.timeline import ExecutionTimeline
from src.observability.trace import ActionTrace
from src.safety.guardrails import SafetyGuardrails
from src.safety.rate_limiter import RateLimiter
from src.safety.validator import ActionValidator

logger = logging.getLogger("browser_agent")


@dataclass
class AgentResult:
    """Result of an agent run."""
    success: bool
    goal: str
    result: Any = None
    extracted_data: dict[str, Any] = field(default_factory=dict)
    steps_taken: int = 0
    duration_seconds: float = 0.0
    report_path: str | None = None
    failure_reason: str = ""
    session_id: str = ""
    trace_path: str | None = None


class BrowserAgent:
    """Autonomous browser agent that navigates the web to achieve a goal.

    Example:
        agent = BrowserAgent(model="gpt-4o", headless=False, max_steps=50)
        result = await agent.run(
            goal="Go to Wikipedia and find the population of Tokyo",
            starting_url="https://www.google.com",
        )
        print(result.success, result.extracted_data)
    """

    def __init__(
        self,
        model: str = "gpt-4o",
        headless: bool = True,
        max_steps: int = 50,
        action_delay: float = 1.0,
        openai_api_key: str | None = None,
        blocked_domains: list[str] | None = None,
        allowed_domains: list[str] | None = None,
        confirmation_callback: Callable[[Action], bool] | None = None,
        config: AgentConfig | None = None,
    ):
        overrides: dict[str, Any] = {
            "model": model,
            "headless": headless,
            "max_steps": max_steps,
            "action_delay": action_delay,
        }
        if openai_api_key:
            overrides["openai_api_key"] = openai_api_key
        if blocked_domains:
            overrides["blocked_domains"] = blocked_domains
        if allowed_domains:
            overrides["allowed_domains"] = allowed_domains

        self.config = config or load_config(**overrides)
        self.confirmation_callback = confirmation_callback

        # Core components
        self.session_id = ""
        self.goal_manager = GoalManager()
        self.context_manager = ContextManager()
        self.decision_engine = DecisionEngine(self.config.llm, self.context_manager)
        self.guardrails = SafetyGuardrails(self.config.safety)
        self.validator = ActionValidator(self.guardrails)
        self.rate_limiter = RateLimiter(min_delay=self.config.safety.action_delay)

        # Memory
        self.history = ActionHistory()
        self.page_cache = PageCache()
        self.data_store = DataStore()

        # Observability
        self.agent_logger = AgentLogger()
        self.timeline = ExecutionTimeline()
        self.trace = ActionTrace()
        self.report_generator = ReportGenerator(self.config.reports_dir)

        # Browser (initialized in run)
        self._controller: BrowserController | None = None

        # Callbacks for live updates (used by Streamlit UI)
        self._step_callback: Callable[[dict], None] | None = None

    def on_step(self, callback: Callable[[dict], None]) -> None:
        """Register a callback that fires after each step."""
        self._step_callback = callback

    async def run(
        self,
        goal: str,
        starting_url: str = "https://www.google.com",
    ) -> AgentResult:
        """Run the agent to achieve the given goal.

        Args:
            goal: Natural language description of the goal.
            starting_url: URL to start browsing from.

        Returns:
            AgentResult with success status, extracted data, and report path.
        """
        self.session_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:8]
        setup_logging(log_file=self.config.reports_dir / f"session_{self.session_id}.log")

        self.goal_manager.set_goal(goal, max_steps=self.config.safety.max_steps)
        self.trace.set_metadata("goal", goal)
        self.trace.set_metadata("starting_url", starting_url)
        self.trace.set_metadata("model", self.config.llm.model)
        self.trace.set_metadata("session_id", self.session_id)

        self.timeline.add_event("goal", f"Goal set: {goal}")

        start_time = time.monotonic()

        # Decompose the goal
        try:
            sub_goals = await self.decision_engine.decompose_goal(goal)
            self.goal_manager.set_sub_goals(sub_goals)
            self.timeline.add_event("goal", f"Decomposed into {len(sub_goals)} sub-goals")
            logger.info("Sub-goals: %s", sub_goals)
        except Exception as e:
            logger.warning("Goal decomposition failed: %s", e)
            sub_goals = []

        # Initialize browser
        self._controller = BrowserController(
            self.config.browser,
            self.config.screenshots_dir,
            self.session_id,
        )

        try:
            await self._controller.start()
            self.timeline.add_event("navigation", f"Browser started, navigating to {starting_url}")

            # Navigate to starting URL
            allowed, reason = self.guardrails.is_url_allowed(starting_url)
            if not allowed:
                self.goal_manager.mark_failed(f"Starting URL blocked: {reason}")
                return self._build_result(start_time)

            await self._controller.navigate(starting_url)
            await self._controller.take_screenshot("initial_page")

            # Main agent loop
            await self._agent_loop()

        except Exception as e:
            logger.exception("Agent run failed with exception")
            self.goal_manager.mark_failed(f"Exception: {e}")
            self.timeline.add_event("error", f"Fatal error: {e}")
        finally:
            if self._controller:
                await self._controller.stop()

        return self._build_result(start_time)

    async def _agent_loop(self) -> None:
        """Main agent decision-action loop."""
        step = 0

        while True:
            step += 1
            self.agent_logger.step_start(step, self.goal_manager.goal)

            # Check stop conditions
            should_stop, reason = self.goal_manager.should_stop()
            if should_stop:
                if self.goal_manager.status != GoalStatus.COMPLETED:
                    self.goal_manager.mark_failed(reason)
                logger.info("Stopping: %s", reason)
                break

            # Rate limiting
            await self.rate_limiter.wait()

            # Get page state
            try:
                page_state = await self._controller.get_page_state()
            except Exception as e:
                logger.error("Failed to get page state: %s", e)
                self.timeline.add_event("error", f"Page state error: {e}")
                continue

            url = page_state["url"]
            title = page_state["title"]
            self.page_cache.record_visit(url, title)

            # Decide next action
            action_start = time.monotonic()
            try:
                action, progress, is_stuck = await self.decision_engine.decide_action(
                    goal=self.goal_manager.goal,
                    page_url=url,
                    page_title=title,
                    simplified_dom=page_state["simplified_dom"],
                    content_summary=page_state["content_summary"],
                    progress=self.goal_manager.progress.current_progress,
                    sub_goals=self.goal_manager.sub_goals,
                )
            except Exception as e:
                logger.error("Decision engine error: %s", e)
                self.timeline.add_event("error", f"LLM decision error: {e}")
                continue

            decision_ms = (time.monotonic() - action_start) * 1000
            self.agent_logger.action_decided(action.describe(), action.reasoning)

            # Handle stuck detection
            if is_stuck:
                logger.warning("Agent reports being stuck — will attempt recovery")
                self.timeline.add_event("error", "Agent stuck, attempting recovery")

            # Check for done action
            if action.type == ActionType.DONE:
                self.goal_manager.mark_completed(action.result)
                self.agent_logger.goal_completed(action.result)
                self.timeline.add_event("goal", f"Goal completed: {action.result}")

                self.history.add(
                    action_type=action.type.value,
                    action_description=action.describe(),
                    reasoning=action.reasoning,
                    success=True,
                    page_url=url,
                    page_title=title,
                )
                break

            # Validate action
            valid, reason = self.validator.validate(action, page_state.get("dom"))
            if not valid:
                self.agent_logger.safety_blocked(reason)
                self.timeline.add_event("error", f"Action blocked: {reason}")
                self.decision_engine.record_action(action, success=False, error=reason, page_url=url)
                self.history.add(
                    action_type=action.type.value,
                    action_description=action.describe(),
                    reasoning=action.reasoning,
                    success=False,
                    error=reason,
                    page_url=url,
                    page_title=title,
                )
                continue

            # Confirmation mode
            if self.config.safety.enable_confirmation_mode and self.confirmation_callback:
                if not self.confirmation_callback(action):
                    logger.info("Action rejected by user")
                    continue

            # Execute action
            exec_start = time.monotonic()
            try:
                result = await self._controller.execute_action(action)
            except Exception as e:
                result = ActionResult(
                    success=False,
                    action=action,
                    error=str(e),
                    page_url=url,
                    page_title=title,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                )
            exec_ms = (time.monotonic() - exec_start) * 1000

            # Record results
            self.agent_logger.action_result(result.success, result.describe(), result.error)
            self.decision_engine.record_action(
                action, result.success, result.error, result.page_url,
            )
            self.goal_manager.record_step(result.page_url, action.describe(), progress)

            entry = self.history.add(
                action_type=action.type.value,
                action_description=action.describe(),
                reasoning=action.reasoning,
                success=result.success,
                error=result.error,
                page_url=result.page_url,
                page_title=result.page_title,
                screenshot_path=result.screenshot_path,
                extracted_data=result.extracted_data,
            )

            self.trace.add_entry(
                step=step,
                timestamp=datetime.now(timezone.utc).isoformat(),
                action_type=action.type.value,
                action_description=action.describe(),
                reasoning=action.reasoning,
                page_url=result.page_url,
                page_title=result.page_title,
                success=result.success,
                error=result.error,
                screenshot_path=result.screenshot_path,
                progress=progress,
                duration_ms=exec_ms,
            )

            self.timeline.add_event(
                "action",
                action.describe(),
                {"success": result.success, "url": result.page_url},
                duration_ms=exec_ms,
            )

            # Store extracted data
            if result.extracted_data is not None:
                key = f"step_{step}_data"
                self.data_store.store(key, result.extracted_data, result.page_url)
                self.goal_manager.add_extracted_data(key, result.extracted_data)

            # Update progress display
            self.agent_logger.progress_update(
                self.goal_manager.progress.current_progress,
                self.goal_manager.progress.get_trend(),
            )

            # Fire step callback (for Streamlit)
            if self._step_callback:
                self._step_callback({
                    "step": step,
                    "action": action.describe(),
                    "reasoning": action.reasoning,
                    "success": result.success,
                    "screenshot_path": result.screenshot_path,
                    "url": result.page_url,
                    "progress": self.goal_manager.progress.current_progress,
                })

    def _build_result(self, start_time: float) -> AgentResult:
        """Build the final AgentResult."""
        duration = time.monotonic() - start_time
        status = self.goal_manager.status.value

        # Save trace
        trace_path = self.config.reports_dir / f"trace_{self.session_id}.json"
        self.trace.save(trace_path)

        # Generate HTML report
        report_path = self.report_generator.generate(
            session_id=self.session_id,
            goal=self.goal_manager.goal,
            status=status,
            steps=self.history.to_dicts(),
            sub_goals=self.goal_manager.sub_goals,
            result=self.goal_manager.result,
            failure_reason=self.goal_manager.failure_reason,
            extracted_data=self.goal_manager.extracted_data,
            duration_seconds=duration,
            pages_visited=len(self.page_cache.get_all_visits()),
        )

        return AgentResult(
            success=self.goal_manager.status == GoalStatus.COMPLETED,
            goal=self.goal_manager.goal,
            result=self.goal_manager.result,
            extracted_data=self.goal_manager.extracted_data,
            steps_taken=self.history.step_count,
            duration_seconds=duration,
            report_path=str(report_path),
            failure_reason=self.goal_manager.failure_reason,
            session_id=self.session_id,
            trace_path=str(trace_path),
        )
