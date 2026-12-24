# Autonomous Browser Agent

**Goal-driven web navigation powered by LLM decision-making.**

An autonomous agent that takes a natural language goal and navigates through real web pages — clicking, typing, scrolling, and reading — until the goal is met. It uses an LLM (GPT-4o) to decide each action based on the current page state, with built-in safety guardrails, loop detection, and full execution tracing.

## Architecture

```mermaid
graph TD
    A[User Goal] --> B[Goal Decomposition]
    B --> C[Agent Loop]
    
    subgraph "Agent Loop"
        C --> D[Get Page State]
        D --> E[DOM Parser]
        D --> F[Screenshot]
        E --> G[LLM Decision Engine]
        F --> G
        G --> H{Action Type}
        H -->|click| I[Click Element]
        H -->|type| J[Type Text]
        H -->|scroll| K[Scroll Page]
        H -->|navigate| L[Go to URL]
        H -->|extract| M[Extract Data]
        H -->|done| N[Goal Complete]
        I --> O[Safety Validator]
        J --> O
        K --> O
        L --> O
        M --> O
        O -->|safe| P[Execute via Playwright]
        O -->|blocked| Q[Log & Skip]
        P --> R[Record Result]
        Q --> R
        R --> S{Goal Met?}
        S -->|no| D
        S -->|yes| N
    end
    
    N --> T[Generate Report]
    T --> U[HTML Report + Trace JSON]
```

## Features

- **Natural Language Goals**: Describe what you want in plain English
- **Real Browser Automation**: Full Playwright-based browser control (Chromium)
- **Intelligent DOM Parsing**: Converts complex HTML into simplified, numbered interactive elements
- **LLM Decision Engine**: Chain-of-thought reasoning for each navigation step
- **Goal Decomposition**: Breaks complex goals into manageable sub-goals
- **Loop Detection**: Detects and breaks repeated actions and page revisits
- **Progress Tracking**: Estimates completion percentage with stall detection
- **Safety Guardrails**: URL allow/blocklists, sensitive field protection, rate limiting
- **Full Observability**: Screenshots at every step, action trace, HTML session reports
- **Multiple Interfaces**: CLI, REST API (FastAPI), and Web UI (Streamlit)
- **Extensible**: Easy to add custom actions, safety rules, and LLM providers

## Quick Start

### Prerequisites

- Python 3.10+
- An OpenAI API key

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/browser-agent.git
cd browser-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Install Playwright browsers
playwright install chromium

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### Run Your First Agent

```bash
# Using the CLI
python -m cli.main run "Find the population of Tokyo on Wikipedia" --url https://en.wikipedia.org

# Or in Python
python -c "
import asyncio
from src.agent import BrowserAgent

async def main():
    agent = BrowserAgent(model='gpt-4o', headless=True, max_steps=20)
    result = await agent.run(
        goal='Go to Wikipedia and find the population of Tokyo',
        starting_url='https://en.wikipedia.org'
    )
    print(f'Success: {result.success}')
    print(f'Result: {result.result}')
    print(f'Report: {result.report_path}')

asyncio.run(main())
"
```

## Usage

### CLI

```bash
# Basic usage
python -m cli.main run "Search for Python tutorials on Google" --url https://www.google.com

# Headed mode (see the browser)
python -m cli.main run "Find the weather in NYC" --headed --max-steps 30

# With domain restrictions
python -m cli.main run "Find the latest Python release" --url https://python.org

# Show configuration
python -m cli.main info

# Start API server
python -m cli.main serve --port 8000
```

### Python API

```python
import asyncio
from src.agent import BrowserAgent

async def main():
    agent = BrowserAgent(
        model="gpt-4o",
        headless=False,       # Watch the browser
        max_steps=50,
        action_delay=1.0,     # Seconds between actions
        blocked_domains=["ads.example.com"],
    )

    result = await agent.run(
        goal="Find the cheapest flight from NYC to London on January 15",
        starting_url="https://www.google.com/flights",
    )

    print(f"Success: {result.success}")
    print(f"Result: {result.result}")
    print(f"Extracted: {result.extracted_data}")
    print(f"Steps: {result.steps_taken}")
    print(f"Duration: {result.duration_seconds:.1f}s")
    print(f"Report: {result.report_path}")

asyncio.run(main())
```

### REST API

```bash
# Start the server
python -m cli.main serve

# Send a request
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Find the population of Tokyo on Wikipedia",
    "starting_url": "https://en.wikipedia.org",
    "max_steps": 20
  }'

# View a session report
open http://localhost:8000/report/{session_id}
```

### Streamlit UI

```bash
streamlit run ui/app.py
```

The web UI provides:
- Goal input with quick examples
- Live screenshot display during execution
- Step-by-step action log with reasoning
- Progress indicator
- Configuration sidebar (model, max steps, safety settings)
- Final result and extracted data display

## Examples

| Example | Description | File |
|---------|-------------|------|
| Wikipedia Search | Search Wikipedia and extract information | `examples/search_wikipedia.py` |
| Product Finder | Find a product on a shopping site | `examples/find_product.py` |
| Form Filler | Fill out a multi-field form | `examples/fill_form.py` |
| Data Extraction | Extract structured data from Hacker News | `examples/extract_data.py` |

Run any example:
```bash
python -m examples.search_wikipedia
```

## How It Works

### 1. DOM Simplification

The agent converts complex HTML into a numbered list of interactive elements:

```
[1] <a href="/wiki/Main_Page"> Main page </a>
[2] <input type="search" name="search" placeholder="Search Wikipedia">
[3] <button type="submit"> Go </button>
[4] <a href="/wiki/Special:Random"> Random article </a>
```

The LLM references elements by number: "Click element [2]", "Type 'Tokyo' into element [2]".

### 2. LLM Decision Loop

At each step, the LLM receives:
- The goal and sub-goals
- Current page URL and title
- Simplified DOM (interactive elements)
- Page content summary
- Recent action history
- Progress estimate

It responds with structured JSON containing reasoning and the next action.

### 3. Safety Validation

Every action passes through safety checks before execution:
- URL allow/blocklist filtering
- Sensitive field detection (passwords, credit cards)
- Action parameter validation
- Rate limiting between actions

## Safety

See [docs/safety.md](docs/safety.md) for full documentation.

Key safety features:
- **URL Filtering**: Block or restrict to specific domains
- **Sensitive Fields**: Refuses to type into password, credit card, or SSN fields
- **Loop Detection**: Breaks out of repeated actions and page revisit loops
- **Step Limits**: Hard cap on total actions (default: 50)
- **Rate Limiting**: Configurable delay between actions
- **Confirmation Mode**: Optional manual approval before each action

## Extending

See [docs/extending.md](docs/extending.md) for how to:
- Add custom browser actions
- Implement custom safety rules
- Use different LLM providers
- Create custom report templates

## Project Structure

```
browser-agent/
├── src/
│   ├── agent.py                 # Main BrowserAgent orchestrator
│   ├── config.py                # Configuration management
│   ├── browser/                 # Browser automation layer
│   │   ├── controller.py        # Playwright browser control
│   │   ├── dom_parser.py        # DOM extraction & simplification
│   │   ├── accessibility.py     # Accessibility tree extraction
│   │   ├── screenshot.py        # Screenshot capture
│   │   └── actions.py           # Action definitions
│   ├── llm/                     # LLM decision engine
│   │   ├── decision_engine.py   # Action decision via LLM
│   │   ├── prompts.py           # System & action prompts
│   │   ├── output_parser.py     # JSON response parsing
│   │   └── context_manager.py   # Context window management
│   ├── goal/                    # Goal management
│   │   ├── manager.py           # Goal lifecycle
│   │   ├── detector.py          # Completion/failure detection
│   │   └── progress.py          # Progress tracking
│   ├── safety/                  # Safety guardrails
│   │   ├── guardrails.py        # URL & field filtering
│   │   ├── rate_limiter.py      # Rate limiting
│   │   └── validator.py         # Pre-action validation
│   ├── memory/                  # Memory & context
│   │   ├── history.py           # Action history
│   │   ├── page_cache.py        # Page visit tracking
│   │   └── data_store.py        # Extracted data storage
│   ├── observability/           # Logging & reporting
│   │   ├── logger.py            # Rich structured logging
│   │   ├── trace.py             # Execution trace (JSON)
│   │   ├── timeline.py          # Event timeline
│   │   └── report.py            # HTML report generation
│   └── api/                     # REST API
│       ├── server.py            # FastAPI server
│       └── schemas.py           # Request/response models
├── ui/app.py                    # Streamlit web interface
├── cli/main.py                  # CLI tool
├── tests/                       # Test suite
├── examples/                    # Usage examples
├── docs/                        # Documentation
└── reports/                     # Generated reports & screenshots
```

## Tech Stack

- **Python 3.10+** — Core language
- **Playwright** — Browser automation
- **OpenAI GPT-4o** — LLM decision engine
- **Pydantic** — Data validation and settings
- **FastAPI** — REST API server
- **Streamlit** — Web UI
- **BeautifulSoup4** — HTML parsing
- **Jinja2** — Report templating
- **Rich** — Terminal output
- **Click** — CLI framework

## Running Tests

```bash
pytest tests/ -v
```

## Demo

A typical session looks like this:

1. **Goal**: "Find the population of Tokyo on Wikipedia"
2. **Agent navigates** to Wikipedia's main page
3. **Types** "Tokyo" into the search bar
4. **Clicks** the search button
5. **Reads** the Tokyo article page
6. **Extracts** the population figure
7. **Reports**: "The population of Tokyo is 13.96 million"

Each step is captured with a screenshot, reasoning, and execution trace. A full HTML report with embedded screenshots is generated at the end.

## License

MIT License. See [LICENSE](LICENSE) for details.
