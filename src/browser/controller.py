"""Playwright browser controller — manages browser lifecycle and action execution."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright

from src.browser.actions import Action, ActionResult, ActionType
from src.browser.dom_parser import DOMParser, ParsedDOM
from src.browser.accessibility import AccessibilityExtractor
from src.browser.screenshot import ScreenshotManager
from src.config import BrowserConfig


class BrowserController:
    """Controls a Playwright browser instance and executes actions."""

    def __init__(self, config: BrowserConfig, screenshots_dir: Path, session_id: str):
        self.config = config
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self.dom_parser = DOMParser()
        self.accessibility = AccessibilityExtractor()
        self.screenshot_manager = ScreenshotManager(screenshots_dir, session_id)
        self._current_dom: ParsedDOM | None = None

    async def start(self) -> None:
        """Launch the browser and create a new page."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.config.headless,
            slow_mo=self.config.slow_mo,
        )
        self._context = await self._browser.new_context(
            viewport={
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            },
            user_agent=self.config.user_agent,
        )
        self._page = await self._context.new_page()
        self._page.set_default_timeout(self.config.timeout)

    async def stop(self) -> None:
        """Close the browser and clean up resources."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None

    @property
    def page(self) -> Page:
        """Get the current page, raising if not initialized."""
        if self._page is None:
            raise RuntimeError("Browser not started. Call start() first.")
        return self._page

    async def navigate(self, url: str) -> None:
        """Navigate to a URL."""
        await self.page.goto(url, wait_until="domcontentloaded", timeout=self.config.timeout)

    async def get_page_state(self) -> dict[str, Any]:
        """Get the current page state including URL, title, and parsed DOM."""
        page = self.page
        url = page.url
        title = await page.title()
        html = await page.content()
        self._current_dom = self.dom_parser.parse(html)

        return {
            "url": url,
            "title": title,
            "dom": self._current_dom,
            "simplified_dom": self._current_dom.to_simplified_text(),
            "content_summary": self._current_dom.get_content_summary(),
        }

    async def get_accessibility_tree(self) -> str:
        """Get a simplified accessibility tree of the current page."""
        return await self.accessibility.extract_simplified(self.page)

    async def take_screenshot(self, step_label: str = "") -> str | None:
        """Capture a screenshot of the current page."""
        return await self.screenshot_manager.capture(self.page, step_label)

    async def execute_action(self, action: Action) -> ActionResult:
        """Execute a browser action and return the result."""
        timestamp = datetime.now(timezone.utc).isoformat()

        try:
            match action.type:
                case ActionType.CLICK:
                    await self._do_click(action)
                case ActionType.TYPE:
                    await self._do_type(action)
                case ActionType.SCROLL:
                    await self._do_scroll(action)
                case ActionType.NAVIGATE:
                    await self.navigate(action.text)
                case ActionType.GO_BACK:
                    await self.page.go_back(wait_until="domcontentloaded")
                case ActionType.WAIT:
                    await asyncio.sleep(action.seconds or 2)
                case ActionType.SELECT:
                    await self._do_select(action)
                case ActionType.HOVER:
                    await self._do_hover(action)
                case ActionType.EXTRACT_DATA:
                    data = await self._do_extract(action)
                    return ActionResult(
                        success=True,
                        action=action,
                        extracted_data=data,
                        page_url=self.page.url,
                        page_title=await self.page.title(),
                        timestamp=timestamp,
                    )
                case ActionType.DONE:
                    return ActionResult(
                        success=True,
                        action=action,
                        page_url=self.page.url,
                        page_title=await self.page.title(),
                        timestamp=timestamp,
                    )
                case ActionType.SCREENSHOT:
                    pass
                case _:
                    return ActionResult(
                        success=False,
                        action=action,
                        error=f"Unknown action type: {action.type}",
                        page_url=self.page.url,
                        page_title=await self.page.title(),
                        timestamp=timestamp,
                    )

            await self.page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass

        screenshot_path = await self.take_screenshot(action.describe())

        try:
            url = self.page.url
            title = await self.page.title()
        except Exception:
            url = ""
            title = ""

        return ActionResult(
            success=True,
            action=action,
            screenshot_path=screenshot_path,
            page_url=url,
            page_title=title,
            timestamp=timestamp,
        )

    async def _do_click(self, action: Action) -> None:
        """Execute a click action."""
        element = self._get_element(action.element_id)
        if element is None:
            raise ValueError(f"Element [{action.element_id}] not found in current DOM")
        try:
            await self.page.click(element.selector, timeout=5000)
        except Exception:
            await self.page.evaluate(
                f"document.querySelector('{element.selector}')?.click()"
            )

    async def _do_type(self, action: Action) -> None:
        """Execute a type action."""
        element = self._get_element(action.element_id)
        if element is None:
            raise ValueError(f"Element [{action.element_id}] not found in current DOM")
        try:
            await self.page.fill(element.selector, action.text or "", timeout=5000)
        except Exception:
            await self.page.click(element.selector, timeout=3000)
            await self.page.keyboard.type(action.text or "")

    async def _do_scroll(self, action: Action) -> None:
        """Execute a scroll action."""
        direction = action.direction or "down"
        delta = -500 if direction == "up" else 500
        await self.page.mouse.wheel(0, delta)

    async def _do_select(self, action: Action) -> None:
        """Execute a select action on a dropdown."""
        element = self._get_element(action.element_id)
        if element is None:
            raise ValueError(f"Element [{action.element_id}] not found in current DOM")
        await self.page.select_option(element.selector, label=action.text, timeout=5000)

    async def _do_hover(self, action: Action) -> None:
        """Execute a hover action."""
        element = self._get_element(action.element_id)
        if element is None:
            raise ValueError(f"Element [{action.element_id}] not found in current DOM")
        await self.page.hover(element.selector, timeout=5000)

    async def _do_extract(self, action: Action) -> Any:
        """Execute a data extraction action."""
        selector = action.selector or "body"
        elements = await self.page.query_selector_all(selector)
        results = []
        for el in elements:
            text = await el.inner_text()
            results.append(text.strip())
        return results if len(results) > 1 else (results[0] if results else None)

    def _get_element(self, element_id: int | None):
        """Get an interactive element by its ID from the current DOM."""
        if element_id is None or self._current_dom is None:
            return None
        return self._current_dom.get_element_by_id(element_id)

    async def get_current_url(self) -> str:
        """Get the current page URL."""
        return self.page.url

    async def get_current_title(self) -> str:
        """Get the current page title."""
        return await self.page.title()
