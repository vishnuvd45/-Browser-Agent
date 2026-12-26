# 🌐 Autonomous Browser Agent

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab?logo=python&logoColor=white)](https://python.org)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-2ead33?logo=playwright&logoColor=white)](https://playwright.dev)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Goal-driven web navigation powered by LLM decision-making.**

Give the agent a natural language goal — it opens a real browser and autonomously navigates, clicks, types, scrolls, and reads until the goal is met. Every decision is made by an LLM reasoning over a simplified view of the page, with built-in safety guardrails, loop detection, and full execution tracing.

---

## How It Works

<p align="center">
  <img src="images/architecture.png" alt="Agent Architecture" width="850"/>
</p>

The agent runs a continuous **observe → decide → act → check** loop:

1. **Observe** — Playwright captures the page DOM and simplifies it into numbered interactive elements
2. **Decide** — The LLM receives the goal, page state, and action history, then picks the next action with chain-of-thought reasoning
3. **Execute** — The action (click, type, scroll, navigate, extract) passes through safety validation before execution
4. **Check** — The goal tracker evaluates whether the objective has been met; if not, the loop continues

---

## Screenshots

### Demo Execution — Multi-Page Navigation
<p align="center">
  <img src="images/demo_output.png" alt="Demo execution showing autonomous navigation steps" width="780"/>
</p>

The agent navigates Wikipedia: searches for a topic, reads the article, follows related links, navigates back, extracts headings, and scrolls — all autonomously across 11 steps in ~30 seconds.

### Goal Complete — Final Report
<p align="center">
  <img src="images/demo_result.png" alt="Goal complete summary with metrics" width="780"/>
</p>

---

## Features

- **Natural Language Goals** — Describe what you want in plain English
- **Real Browser Automation** — Full Playwright-based Chromium control (headed or headless)
- **Intelligent DOM Simplification** — Converts complex HTML into numbered interactive elements for LLM consumption
- **LLM Decision Engine** — Chain-of-thought reasoning at every navigation step
- **Multi-Page Navigation** — Follows links across pages, navigates back, explores related content
- **Loop Detection** — Detects and breaks repeated actions and page revisit cycles
- **Goal Progress Tracking** — Estimates completion percentage with stall detection
- **Safety Guardrails** — URL allow/blocklists, sensitive field protection, rate limiting
- **Full Observability** — Screenshots at every step, action trace JSON, HTML session reports
- **Multiple Interfaces** — CLI, REST API (FastAPI), and Web UI (Streamlit)
- **Demo Mode** — Run without an API key to see the agent in action

---

## Quick Start

### Prerequisites

- Python 3.10+
- (Optional) OpenAI API key for full autonomous mode

### Installation

```bash
# Clone the repository
git clone https://github.com/vishnuvd45/-Browser-Agent.git
cd -Browser-Agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Install Playwright browser
playwright install chromium
```

### Run the Demo (No API Key Required)

```bash
# Watch the agent navigate Wikipedia in a real browser
python -m cli.main run --demo --headed "Search for artificial intelligence"
```

The browser opens, navigates to Wikipedia, types the search query character by character, reads the article, clicks a related link, navigates back, extracts section headings, scrolls down — all autonomously across **11 steps in ~30 seconds**.

### Full Autonomous Mode (API Key Required)

```bash
# Set your API key
export OPENAI_API_KEY="sk-..."

# Run with any goal
python -m cli.main run "Find the population of Tokyo on Wikipedia" --headed

# Run headless
python -m cli.main run "Extract the top 5 trending repos on GitHub"
```

---

## Usage

### CLI

```bash
# Basic usage with a goal
python -m cli.main run "Search for Python tutorials on Google"

# Headed mode (see the browser)
python -m cli.main run "Find the weather in NYC" --headed --max-steps 30

# With a starting URL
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
    )

    result = await agent.run(
        goal="Find the cheapest flight from NYC to London",
        starting_url="https://www.google.com/flights",
    )

    print(f"Success: {result.success}")
    print(f"Result: {result.result}")
    print(f"Steps: {result.steps_taken}")
    print(f"Duration: {result.duration_seconds:.1f}s")

asyncio.run(main())
```

### REST API

```bash
# Start the server
python -m cli.main serve

# Send a goal
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"goal": "Find the population of Tokyo on Wikipedia", "max_steps": 20}'
```

### Streamlit Web UI

```bash
streamlit run ui/app.py
```

---

## Architecture

```
                    ┌─────────────────────────────────────────┐
                    │              BrowserAgent               │
                    │            (src/agent.py)                │
                    └──────────────┬──────────────────────────┘
                                   │
            ┌──────────────────────┼──────────────────────┐
            ▼                      ▼                      ▼
   ┌─────────────────┐  ┌──────────────────┐  ┌──────────────────┐
   │  Browser Layer   │  │   LLM Engine     │  │  Goal Manager    │
   │  controller.py   │  │  decision_engine │  │   manager.py     │
   │  dom_parser.py   │  │   prompts.py     │  │   detector.py    │
   │  actions.py      │  │   context_mgr    │  │   progress.py    │
   └─────────────────┘  └──────────────────┘  └──────────────────┘
            │                      │                      │
   ┌─────────────────┐  ┌──────────────────┐  ┌──────────────────┐
   │  Safety Layer    │  │  Memory Layer    │  │  Observability   │
   │  guardrails.py   │  │  history.py      │  │   logger.py      │
   │  rate_limiter.py │  │  page_cache.py   │  │   trace.py       │
   │  validator.py    │  │  data_store.py   │  │   report.py      │
   └─────────────────┘  └──────────────────┘  └──────────────────┘
```

### DOM Simplification

The agent converts complex HTML into a numbered list of interactive elements that the LLM can reason about:

```
[1] <a href="/wiki/Main_Page"> Main page </a>
[2] <input type="search" name="search" placeholder="Search Wikipedia">
[3] <button type="submit"> Go </button>
[4] <a href="/wiki/Special:Random"> Random article </a>
```

The LLM references elements by number: *"Type 'Tokyo' into element [2], then click element [3]"*

---

## Safety

Every action passes through validation before execution:

| Feature | Description |
|---------|-------------|
| **URL Filtering** | Block or restrict navigation to specific domains |
| **Sensitive Fields** | Refuses to type into password, credit card, or SSN fields |
| **Loop Detection** | Breaks out of repeated actions and page revisit loops |
| **Step Limits** | Hard cap on total actions (default: 50) |
| **Rate Limiting** | Configurable delay between actions |
| **Confirmation Mode** | Optional manual approval before each action |

See [docs/safety.md](docs/safety.md) for full documentation.

---

## Examples

| Example | Description | File |
|---------|-------------|------|
| Wikipedia Search | Search and extract information | `examples/search_wikipedia.py` |
| Product Finder | Find a product on a shopping site | `examples/find_product.py` |
| Form Filler | Fill out a multi-field form | `examples/fill_form.py` |
| Data Extraction | Extract structured data from pages | `examples/extract_data.py` |

```bash
python -m examples.search_wikipedia
```

---

## Project Structure

```
browser-agent/
├── cli/main.py                  # Click CLI (run, serve, info)
├── src/
│   ├── agent.py                 # Main BrowserAgent orchestrator
│   ├── config.py                # Settings via pydantic-settings
│   ├── browser/                 # Playwright browser automation
│   │   ├── controller.py        #   Session lifecycle & page management
│   │   ├── dom_parser.py        #   DOM extraction & simplification
│   │   └── actions.py           #   Click, type, scroll, navigate, extract
│   ├── llm/                     # LLM decision engine
│   │   ├── decision_engine.py   #   Action selection via chain-of-thought
│   │   ├── prompts.py           #   System & action prompt templates
│   │   └── context_manager.py   #   Context window management
│   ├── goal/                    # Goal tracking
│   │   ├── manager.py           #   Goal lifecycle & decomposition
│   │   ├── detector.py          #   Completion & failure detection
│   │   └── progress.py          #   Progress estimation & stall detection
│   ├── safety/                  # Safety guardrails
│   │   ├── guardrails.py        #   URL & field filtering
│   │   ├── rate_limiter.py      #   Action rate limiting
│   │   └── validator.py         #   Pre-execution validation
│   ├── memory/                  # State management
│   │   ├── history.py           #   Action history tracking
│   │   ├── page_cache.py        #   Page visit deduplication
│   │   └── data_store.py        #   Extracted data storage
│   ├── observability/           # Logging & reporting
│   │   ├── logger.py            #   Structured logging (structlog)
│   │   ├── trace.py             #   Execution trace (JSON)
│   │   └── report.py            #   HTML report generation
│   └── api/                     # REST API
│       ├── server.py            #   FastAPI server
│       └── schemas.py           #   Request/response models
├── ui/app.py                    # Streamlit web interface
├── tests/                       # Test suite (pytest)
├── examples/                    # Usage examples
├── docs/                        # Architecture & safety docs
├── images/                      # README screenshots & diagrams
└── reports/                     # Generated reports & screenshots
```

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| Browser Automation | Playwright (Chromium) |
| LLM | OpenAI GPT-4o |
| Data Validation | Pydantic v2, pydantic-settings |
| REST API | FastAPI + Uvicorn |
| Web UI | Streamlit |
| HTML Parsing | BeautifulSoup4 |
| Report Templates | Jinja2 |
| Logging | structlog |
| CLI | Click |

---

## Running Tests

```bash
pytest tests/ -v
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.
