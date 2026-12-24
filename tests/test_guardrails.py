"""Tests for safety guardrails."""

import pytest

from src.config import SafetyConfig
from src.safety.guardrails import SafetyGuardrails
from src.safety.validator import ActionValidator
from src.safety.rate_limiter import RateLimiter
from src.browser.actions import Action, ActionType
from src.browser.dom_parser import DOMParser


@pytest.fixture
def default_guardrails():
    return SafetyGuardrails(SafetyConfig())


@pytest.fixture
def restricted_guardrails():
    return SafetyGuardrails(SafetyConfig(
        blocked_domains=["evil.com", "malware.org"],
        allowed_domains=["wikipedia.org", "google.com"],
    ))


class TestURLFiltering:
    def test_allows_normal_urls(self, default_guardrails):
        allowed, _ = default_guardrails.is_url_allowed("https://example.com")
        assert allowed is True

    def test_blocks_blocked_domains(self, restricted_guardrails):
        allowed, reason = restricted_guardrails.is_url_allowed("https://evil.com/page")
        assert allowed is False
        assert "blocked" in reason

    def test_blocks_blocked_subdomains(self, restricted_guardrails):
        allowed, _ = restricted_guardrails.is_url_allowed("https://sub.evil.com")
        assert allowed is False

    def test_allows_allowlisted_domains(self, restricted_guardrails):
        allowed, _ = restricted_guardrails.is_url_allowed("https://en.wikipedia.org/wiki/Python")
        assert allowed is True

    def test_blocks_non_allowlisted_domains(self, restricted_guardrails):
        allowed, reason = restricted_guardrails.is_url_allowed("https://random-site.com")
        assert allowed is False
        assert "not in allowlist" in reason

    def test_blocks_invalid_schemes(self, default_guardrails):
        allowed, _ = default_guardrails.is_url_allowed("ftp://files.example.com")
        assert allowed is False

    def test_blocks_empty_domain(self, default_guardrails):
        allowed, _ = default_guardrails.is_url_allowed("not-a-url")
        assert allowed is False


class TestSensitiveFields:
    def test_detects_password_field(self, default_guardrails):
        assert default_guardrails.is_field_sensitive("password") is True

    def test_detects_password_type(self, default_guardrails):
        assert default_guardrails.is_field_sensitive(None, "password") is True

    def test_detects_credit_card(self, default_guardrails):
        assert default_guardrails.is_field_sensitive("credit_card") is True
        assert default_guardrails.is_field_sensitive("creditCard") is True

    def test_detects_ssn(self, default_guardrails):
        assert default_guardrails.is_field_sensitive("ssn") is True
        assert default_guardrails.is_field_sensitive("social_security") is True

    def test_allows_normal_fields(self, default_guardrails):
        assert default_guardrails.is_field_sensitive("search") is False
        assert default_guardrails.is_field_sensitive("name") is False
        assert default_guardrails.is_field_sensitive("email") is False


class TestActionValidator:
    def test_validates_navigate_with_valid_url(self):
        validator = ActionValidator(SafetyGuardrails(SafetyConfig()))
        action = Action(type=ActionType.NAVIGATE, text="https://example.com")
        valid, _ = validator.validate(action)
        assert valid is True

    def test_rejects_navigate_without_url(self):
        validator = ActionValidator(SafetyGuardrails(SafetyConfig()))
        action = Action(type=ActionType.NAVIGATE, text=None)
        valid, _ = validator.validate(action)
        assert valid is False

    def test_rejects_click_without_element_id(self):
        validator = ActionValidator(SafetyGuardrails(SafetyConfig()))
        action = Action(type=ActionType.CLICK, element_id=None)
        valid, _ = validator.validate(action)
        assert valid is False

    def test_rejects_type_without_text(self):
        validator = ActionValidator(SafetyGuardrails(SafetyConfig()))
        action = Action(type=ActionType.TYPE, element_id=1, text=None)
        valid, _ = validator.validate(action)
        assert valid is False

    def test_rejects_long_wait(self):
        validator = ActionValidator(SafetyGuardrails(SafetyConfig()))
        action = Action(type=ActionType.WAIT, seconds=60)
        valid, reason = validator.validate(action)
        assert valid is False
        assert "too long" in reason

    def test_validates_type_against_dom(self):
        validator = ActionValidator(SafetyGuardrails(SafetyConfig()))
        parser = DOMParser()
        dom = parser.parse('<html><body><input type="password" name="passwd"></body></html>')
        action = Action(type=ActionType.TYPE, element_id=1, text="secret123")
        valid, reason = validator.validate(action, dom)
        assert valid is False
        assert "sensitive" in reason.lower() or "Refusing" in reason


class TestRateLimiter:
    @pytest.mark.asyncio
    async def test_wait_returns_time(self):
        limiter = RateLimiter(min_delay=0.1)
        waited = await limiter.wait()
        assert isinstance(waited, float)

    def test_set_delay(self):
        limiter = RateLimiter(min_delay=1.0, max_delay=5.0)
        limiter.set_delay(2.0)
        assert limiter.min_delay == 2.0

    def test_set_delay_clamps(self):
        limiter = RateLimiter(min_delay=1.0, max_delay=5.0)
        limiter.set_delay(10.0)
        assert limiter.min_delay == 5.0
        limiter.set_delay(0.01)
        assert limiter.min_delay == 0.1
