# Safety Guardrails

## Overview

The Browser Agent includes multiple layers of safety to prevent harmful or unintended actions.

## URL Filtering

### Blocklist
Domains in the blocklist are never visited. Subdomains are also blocked.

```python
agent = BrowserAgent(blocked_domains=["evil.com", "malware.org"])
```

### Allowlist
When set, only these domains (and their subdomains) can be visited.

```python
agent = BrowserAgent(allowed_domains=["wikipedia.org", "google.com"])
```

## Sensitive Field Protection

The agent refuses to type into form fields that match sensitive patterns:
- Password fields (`type="password"`)
- Fields named: password, credit_card, ssn, social_security, cvv, secret, token

## Loop Detection

The agent detects and breaks loops:
- **Page revisit limit**: Stops if the same page is visited more than N times (default: 3)
- **Action repeat limit**: Stops if the same action on the same page is repeated more than N times (default: 3)
- **Progress stall**: Stops if progress hasn't improved for several steps

## Step Limits

A hard limit on total steps prevents runaway execution (default: 50).

## Rate Limiting

A configurable delay between actions prevents overwhelming target websites (default: 1 second).

## Confirmation Mode

Optional interactive confirmation before each action:

```python
def confirm(action):
    return input(f"Execute {action.describe()}? (y/n): ").lower() == "y"

agent = BrowserAgent(confirmation_callback=confirm)
```

## Action Validation

Every action is validated before execution:
- Navigation URLs are checked against allow/blocklists
- Element IDs must exist in the current DOM
- Type actions are checked for sensitive fields
- Wait times are capped at 30 seconds
- Scroll directions must be valid
