"""URL filtering and domain-based safety guardrails."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from src.config import SafetyConfig


class SafetyGuardrails:
    """Enforces URL and domain safety restrictions."""

    def __init__(self, config: SafetyConfig):
        self.config = config
        self._sensitive_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in config.sensitive_field_patterns
        ]

    def is_url_allowed(self, url: str) -> tuple[bool, str]:
        """Check if a URL is allowed by the guardrails.

        Returns:
            Tuple of (allowed, reason)
        """
        try:
            parsed = urlparse(url)
            domain = parsed.hostname or ""
        except Exception:
            return False, f"Invalid URL: {url}"

        if not domain:
            return False, "URL has no domain"

        if parsed.scheme not in ("http", "https", ""):
            return False, f"Unsupported scheme: {parsed.scheme}"

        # Check blocked domains
        for blocked in self.config.blocked_domains:
            if domain == blocked or domain.endswith(f".{blocked}"):
                return False, f"Domain is blocked: {domain}"

        # Check allowed domains (if set, only these are permitted)
        if self.config.allowed_domains:
            allowed = False
            for allow in self.config.allowed_domains:
                if domain == allow or domain.endswith(f".{allow}"):
                    allowed = True
                    break
            if not allowed:
                return False, f"Domain not in allowlist: {domain}"

        return True, "OK"

    def is_field_sensitive(self, field_name: str | None, field_type: str | None = None) -> bool:
        """Check if a form field appears to be sensitive (password, credit card, etc.)."""
        if field_type and field_type.lower() in ("password", "hidden"):
            return True

        if field_name:
            for pattern in self._sensitive_patterns:
                if pattern.search(field_name):
                    return True

        return False

    def check_action_safety(
        self,
        action_type: str,
        element_name: str | None = None,
        element_type: str | None = None,
        target_url: str | None = None,
    ) -> tuple[bool, str]:
        """Check if an action is safe to perform.

        Returns:
            Tuple of (safe, reason)
        """
        # Check URL safety for navigation actions
        if action_type == "navigate" and target_url:
            return self.is_url_allowed(target_url)

        # Check sensitive field typing
        if action_type == "type" and self.is_field_sensitive(element_name, element_type):
            return False, f"Refusing to type into sensitive field: {element_name}"

        return True, "OK"
