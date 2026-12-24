# Extending the Browser Agent

## Adding Custom Actions

1. Add the action type to `ActionType` enum in `src/browser/actions.py`:

```python
class ActionType(str, Enum):
    # ... existing types ...
    DRAG = "drag"
```

2. Add execution logic in `BrowserController.execute_action`:

```python
case ActionType.DRAG:
    await self._do_drag(action)
```

3. Update the LLM prompt in `src/llm/prompts.py` to include the new action.

## Custom Safety Rules

Create a subclass of `SafetyGuardrails`:

```python
class CustomGuardrails(SafetyGuardrails):
    def check_action_safety(self, action_type, **kwargs):
        # Your custom logic
        return super().check_action_safety(action_type, **kwargs)
```

## Custom LLM Providers

The `DecisionEngine` uses the OpenAI client. To use a different provider:

1. Subclass `DecisionEngine`
2. Override `_call_llm` with your provider's API
3. Pass your engine to `BrowserAgent`

## Custom Report Templates

Place a Jinja2 template at `templates/report.html` and update `ReportGenerator` to use it.

## Custom Progress Detection

Subclass `ProgressTracker` to implement domain-specific progress heuristics:

```python
class ShoppingProgressTracker(ProgressTracker):
    def estimate_from_page(self, url, title):
        if "cart" in url:
            return 80.0
        if "checkout" in url:
            return 90.0
        return self.current_progress
```
