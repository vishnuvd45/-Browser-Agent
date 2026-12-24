"""Pre-action validation combining all safety checks."""

from __future__ import annotations

from src.browser.actions import Action, ActionType
from src.browser.dom_parser import ParsedDOM
from src.safety.guardrails import SafetyGuardrails


class ActionValidator:
    """Validates actions before execution using safety guardrails."""

    def __init__(self, guardrails: SafetyGuardrails):
        self.guardrails = guardrails

    def validate(self, action: Action, current_dom: ParsedDOM | None = None) -> tuple[bool, str]:
        """Validate an action before execution.

        Returns:
            Tuple of (valid, reason)
        """
        # Validate navigation URLs
        if action.type == ActionType.NAVIGATE:
            if not action.text:
                return False, "Navigate action requires a URL"
            return self.guardrails.is_url_allowed(action.text)

        # Validate element-based actions have valid targets
        if action.type in (ActionType.CLICK, ActionType.TYPE, ActionType.SELECT, ActionType.HOVER):
            if action.element_id is None:
                return False, f"{action.type.value} action requires an element_id"

            if current_dom:
                element = current_dom.get_element_by_id(action.element_id)
                if element is None:
                    return False, f"Element [{action.element_id}] not found in current DOM"

                # Check sensitive fields for type actions
                if action.type == ActionType.TYPE:
                    safe, reason = self.guardrails.check_action_safety(
                        "type",
                        element_name=element.name,
                        element_type=element.type,
                    )
                    if not safe:
                        return False, reason

        # Validate type action has text
        if action.type == ActionType.TYPE and not action.text:
            return False, "Type action requires text"

        # Validate scroll direction
        if action.type == ActionType.SCROLL:
            if action.direction not in ("up", "down", None):
                return False, f"Invalid scroll direction: {action.direction}"

        # Validate wait time
        if action.type == ActionType.WAIT:
            seconds = action.seconds or 2
            if seconds > 30:
                return False, f"Wait time too long: {seconds}s (max 30s)"
            if seconds < 0:
                return False, "Wait time cannot be negative"

        return True, "OK"
