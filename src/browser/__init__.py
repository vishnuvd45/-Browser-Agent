"""Browser automation layer."""

from src.browser.controller import BrowserController
from src.browser.dom_parser import DOMParser
from src.browser.actions import Action, ActionType, ActionResult
from src.browser.screenshot import ScreenshotManager

__all__ = ["BrowserController", "DOMParser", "Action", "ActionType", "ActionResult", "ScreenshotManager"]
