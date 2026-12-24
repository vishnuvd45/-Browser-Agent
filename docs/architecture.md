# Architecture

## Agent Loop

The Browser Agent follows a perception-decision-action loop:

```
                    +-----------------+
                    |   Set Goal      |
                    +--------+--------+
                             |
                    +--------v--------+
                    | Decompose Goal  |
                    | (LLM call)      |
                    +--------+--------+
                             |
                    +--------v--------+
              +---->| Get Page State  |<----+
              |     | (DOM + Screenshot)|    |
              |     +--------+--------+     |
              |              |              |
              |     +--------v--------+     |
              |     | LLM Decision    |     |
              |     | Engine          |     |
              |     +--------+--------+     |
              |              |              |
              |     +--------v--------+     |
              |     | Validate Action |     |
              |     | (Safety Check)  |     |
              |     +--------+--------+     |
              |              |              |
              |     +--------v--------+     |
              |     | Execute Action  |     |
              |     | (Playwright)    |     |
              |     +--------+--------+     |
              |              |              |
              |     +--------v--------+     |
              |     | Record & Check  |     |
              |     | Progress        |     |
              |     +--------+--------+     |
              |              |              |
              |         Done? No -----------+
              |              |
              |             Yes
              |              |
              |     +--------v--------+
              +-----| Generate Report |
                    +-----------------+
```

## Components

### Browser Layer (`src/browser/`)
- **BrowserController**: Manages Playwright browser lifecycle and action execution
- **DOMParser**: Converts complex HTML into simplified, LLM-readable format
- **AccessibilityExtractor**: Alternative page understanding via accessibility tree
- **ScreenshotManager**: Captures and stores screenshots at each step

### LLM Layer (`src/llm/`)
- **DecisionEngine**: Calls the LLM with current state, gets next action
- **ContextManager**: Manages context window, summarizes old history
- **OutputParser**: Parses LLM JSON responses into Action objects
- **Prompts**: System prompts and prompt templates

### Goal Layer (`src/goal/`)
- **GoalManager**: Tracks goal lifecycle, sub-goals, and extracted data
- **CompletionDetector**: Detects loops, max steps, repeated actions
- **ProgressTracker**: Tracks and trends progress estimates

### Safety Layer (`src/safety/`)
- **SafetyGuardrails**: URL allowlist/blocklist, sensitive field detection
- **ActionValidator**: Pre-execution validation of all actions
- **RateLimiter**: Enforces delays between actions

### Memory Layer (`src/memory/`)
- **ActionHistory**: Full step-by-step history with metadata
- **PageCache**: Tracks visited pages with visit counts
- **DataStore**: Accumulates extracted data

### Observability Layer (`src/observability/`)
- **AgentLogger**: Rich console logging with structured output
- **ActionTrace**: Detailed execution trace saved as JSON
- **ExecutionTimeline**: Event timeline for visualization
- **ReportGenerator**: HTML report with embedded screenshots
